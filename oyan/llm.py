"""One entry point for all LLM calls: LLMRouter.ask_json().

The rest of the app only calls ask_json() and never knows which provider
answered. The router walks the enabled providers from config.toml in order;
on 429 / any error it moves to the next key, model or provider.
It also counts requests and prints the count to the console.
"""
import json
import re
import time

from . import providers


class LLMError(Exception):
    """A clear, user-facing error (all providers failed, or broken JSON)."""


class LLMRouter:
    def __init__(self, config, secrets):
        self.providers = [p for p in config["providers"] if p.get("enabled")]
        self.keys = secrets.get("keys", {})
        self.cooldown = config["app"].get("cooldown_seconds", 60)
        self.blocked_until = {}   # (provider, model, key_index) -> unix time
        self.requests = 0         # API calls made in this session (incl. failed ones)
        self.successes = 0
        self.last_used = None     # "groq / openai/gpt-oss-120b" for the UI

    def _targets(self):
        """All (provider, model, key_index, key) combinations in try order."""
        for p in self.providers:
            for model in p["models"]:
                for i, key in enumerate(self.keys.get(p["name"], [])):
                    yield p, model, i, key

    def _call(self, p, model, key, system, user):
        self.requests += 1
        if p["kind"] == "openai":
            return providers.call_openai_compatible(p["base_url"], key, model, system, user)
        if p["kind"] == "gemini":
            return providers.call_gemini(key, model, system, user)
        if p["kind"] == "anthropic":
            return providers.call_anthropic(key, model, system, user)
        raise ValueError(f"Unknown provider kind: {p['kind']}")

    def ask_json(self, system, user, purpose="request"):
        """Send one prompt, return the parsed JSON dict.

        purpose is only for the console log, e.g. "questions".
        """
        errors = []
        for p, model, i, key in self._targets():
            tag = (p["name"], model, i)
            if self.blocked_until.get(tag, 0) > time.time():
                continue  # this key+model hit a rate limit recently
            try:
                raw = self._call(p, model, key, system, user)
                data = parse_json(raw)
                if data is None:
                    # Broken JSON: exactly one retry on the same target.
                    self._log(purpose, p, model, i, "broken JSON, retrying once")
                    raw = self._call(p, model, key, system, user)
                    data = parse_json(raw)
                    if data is None:
                        raise LLMError(
                            f"The model ({p['name']} / {model}) returned invalid JSON twice. "
                            "Please press the button again."
                        )
                self.successes += 1
                self.last_used = f"{p['name']} / {model}"
                self._log(purpose, p, model, i, "OK")
                return data
            except LLMError:
                raise
            except Exception as err:  # rate limit, too large, network, 5xx...
                code = providers.status_code(err)
                if code == 429:
                    # rate limit is per key: block only this key+model for a while
                    self.blocked_until[tag] = time.time() + self.cooldown
                elif code and code >= 500:
                    # server overloaded: the model is down for every key, skip all its keys
                    for j, _ in enumerate(self.keys.get(p["name"], [])):
                        self.blocked_until[(p["name"], model, j)] = time.time() + self.cooldown
                # Log type and code only. Never log the key.
                msg = f"{type(err).__name__} (HTTP {code})" if code else type(err).__name__
                errors.append(f"{p['name']}/{model}/key{i}: {msg}")
                self._log(purpose, p, model, i, f"FAILED {msg} -> next")
        raise LLMError(
            "All AI providers are unavailable right now (limits or errors). "
            "Wait a minute and try again.\nDetails: " + "; ".join(errors[-6:])
        )

    def _log(self, purpose, p, model, i, status):
        print(f"[Oyan LLM] #{self.requests} {purpose}: {p['name']}/{model}/key{i} {status} "
              f"| session total: {self.requests} requests, {self.successes} OK", flush=True)


def parse_json(raw):
    """Turn model text into a dict. Returns None if it is not valid JSON."""
    if not raw:
        return None
    text = raw.strip()
    # Some models wrap JSON in ```json ... ``` even in JSON mode.
    m = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if m:
        text = m.group(1).strip()
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None
