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
        self.overload_cooldown = config["app"].get("overload_cooldown_seconds", 600)
        self.max_wait = config["app"].get("max_wait_on_429_seconds", 30)
        self.timeout_small = config["app"].get("timeout_small_seconds", 30)
        self.timeout_big = config["app"].get("timeout_big_seconds", 120)
        self.blocked_until = {}   # (provider, model, key_index) -> unix time
        self.requests = 0         # API calls made in this session (incl. failed ones)
        self.successes = 0
        self.last_used = None     # "groq / openai/gpt-oss-120b" for the UI
        self.used = set()         # every provider/model that answered (for the report)

    def _targets(self):
        """All (provider, model, key_index, key) combinations in try order."""
        for p in self.providers:
            for model in p["models"]:
                for i, key in enumerate(self.keys.get(p["name"], [])):
                    yield p, model, i, key

    def status(self):
        """[(name, is_paused)] for the sidebar. No API calls: only our own cooldown table."""
        now = time.time()
        out = []
        for p in self.providers:
            for model in p["models"]:
                n_keys = len(self.keys.get(p["name"], []))
                paused = n_keys > 0 and all(self.blocked_until.get((p["name"], model, j), 0) > now for j in range(n_keys))
                out.append((f"{p['name']} / {model}", paused))
        return out

    def probe(self):
        """Warm-up before a demo: one tiny request to every enabled model (first key), in parallel.

        Returns [(name, ok, seconds)]. Overloaded models get paused like after a real error,
        so the next real request goes straight to a model that works.
        """
        from concurrent.futures import ThreadPoolExecutor

        def one(p, model):
            key = (self.keys.get(p["name"]) or [None])[0]
            if key is None:
                return f"{p['name']} / {model}", False, 0.0
            start = time.time()
            try:
                ok = parse_json(self._call(p, model, key, "Return JSON only.", 'Reply {"ok": true}')) is not None
            except Exception as err:
                code = providers.status_code(err)
                if code == 429:
                    self.blocked_until[(p["name"], model, 0)] = time.time() + self.cooldown
                elif (code and code >= 500) or "timeout" in type(err).__name__.lower():
                    for j, _ in enumerate(self.keys.get(p["name"], [])):
                        self.blocked_until[(p["name"], model, j)] = time.time() + self.overload_cooldown
                ok = False
            return f"{p['name']} / {model}", ok, time.time() - start

        pairs = [(p, m) for p in self.providers for m in p["models"]]
        with ThreadPoolExecutor(max_workers=len(pairs) or 1) as pool:
            results = list(pool.map(lambda pm: one(*pm), pairs))
        for name, ok, sec in results:
            print(f"[Oyan probe] {name}: {'OK' if ok else 'FAILED'} in {sec:.1f}s", flush=True)
        return results

    def _timeout(self, system, user):
        """Small prompts (grading) must be fast; only the full-work prompt may take long.
        A short timeout lets us leave an overloaded model quickly."""
        size = len(system) + len(user)
        return self.timeout_big if size > 12000 else self.timeout_small

    def _call(self, p, model, key, system, user):
        self.requests += 1
        timeout = self._timeout(system, user)
        if p["kind"] == "openai":
            return providers.call_openai_compatible(p["base_url"], key, model, system, user, timeout)
        if p["kind"] == "gemini":
            return providers.call_gemini(key, model, system, user, timeout)
        if p["kind"] == "anthropic":
            return providers.call_anthropic(key, model, system, user, timeout)
        raise ValueError(f"Unknown provider kind: {p['kind']}")

    def ask_json(self, system, user, purpose="request"):
        """Send one prompt, return the parsed JSON dict.

        purpose is only for the console log, e.g. "questions".
        """
        errors = []
        paused = lambda t: self.blocked_until.get((t[0]["name"], t[1], t[2]), 0) > time.time()
        targets = list(self._targets())
        forced = all(paused(t) for t in targets)
        if forced:
            # Everything is paused (recent limits/overload). Instead of failing without even
            # trying, give one chance to the target whose pause ends first.
            targets = sorted(targets, key=lambda t: self.blocked_until.get((t[0]["name"], t[1], t[2]), 0))[:1]
        for target in targets:
            p, model, i, key = target
            tag = (p["name"], model, i)
            if not forced and paused(target):
                continue  # paused recently (also by an error earlier in this same loop)
            try:
                raw = self._call_waiting(p, model, i, key, system, user, purpose)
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
                self.used.add(self.last_used)
                self._log(purpose, p, model, i, "OK")
                return data
            except LLMError:
                raise
            except Exception as err:  # rate limit, too large, network, 5xx...
                code = providers.status_code(err)
                if code == 429:
                    # rate limit is per key: block only this key+model for a while
                    self.blocked_until[tag] = time.time() + self.cooldown
                # 413 (too large): nothing to block. Keys can have different limits
                # (seen on Groq), so the next key is still worth one quick try.
                if (code and code >= 500) or "timeout" in type(err).__name__.lower():
                    # server overloaded or hanging: the model is down for every key
                    for j, _ in enumerate(self.keys.get(p["name"], [])):
                        self.blocked_until[(p["name"], model, j)] = time.time() + self.overload_cooldown
                # Log type and code only. Never log the key.
                msg = f"{type(err).__name__} (HTTP {code})" if code else type(err).__name__
                errors.append(f"{p['name']}/{model}/key{i}: {msg}")
                self._log(purpose, p, model, i, f"FAILED {msg} -> next")
        raise LLMError(
            "All AI providers are unavailable right now (limits or errors). "
            "Wait a minute and try again.\nDetails: " + "; ".join(errors[-6:])
        )

    def _call_waiting(self, p, model, i, key, system, user, purpose):
        """Call once; on 429 with a short Retry-After, wait and try the same key again.

        Waiting ~5-15 s for fast Groq is better than falling to a slow, overloaded model.
        """
        try:
            return self._call(p, model, key, system, user)
        except Exception as err:
            wait = retry_after(err)
            if providers.status_code(err) != 429 or wait is None or wait > self.max_wait:
                raise
            self._log(purpose, p, model, i, f"429, waiting {wait:.0f}s and retrying")
            time.sleep(wait + 0.5)
            return self._call(p, model, key, system, user)

    def _log(self, purpose, p, model, i, status):
        print(f"[Oyan LLM] #{self.requests} {purpose}: {p['name']}/{model}/key{i} {status} "
              f"| session total: {self.requests} requests, {self.successes} OK", flush=True)


def retry_after(err):
    """Seconds from the Retry-After header of a 429, or None if unknown."""
    resp = getattr(err, "response", None)
    headers = getattr(resp, "headers", None) or {}
    try:
        return float(headers.get("retry-after"))
    except (TypeError, ValueError):
        return None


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
