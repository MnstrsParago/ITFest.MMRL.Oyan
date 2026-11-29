"""Thin wrappers around each LLM API.

Every function takes (key, model, system, user) and returns the raw text
of the answer, which should be JSON. Errors are raised as-is; llm.py
decides what to do with them. Nothing here knows about the other providers.
"""
from openai import OpenAI
from google import genai
from google.genai import types

TIMEOUT = 90  # seconds per request (Gemini can be slow on a full notebook)
TEMPERATURE = 0.4  # a bit of variety in questions, but stable grading


def call_openai_compatible(base_url, key, model, system, user):
    """Groq and DeepSeek both speak the OpenAI chat API."""
    client = OpenAI(api_key=key, base_url=base_url, timeout=TIMEOUT, max_retries=0)
    resp = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        response_format={"type": "json_object"},  # JSON mode
        temperature=TEMPERATURE,
    )
    return resp.choices[0].message.content


def call_gemini(key, model, system, user):
    # timeout is in milliseconds; attempts=1 turns off the SDK's own retries
    # (our router does the switching instead, so the UI never hangs).
    client = genai.Client(
        api_key=key,
        http_options=types.HttpOptions(
            api_version="v1beta",  # v1 rejects system_instruction on some models
            timeout=TIMEOUT * 1000,
            retry_options=types.HttpRetryOptions(attempts=1),
        ),
    )
    resp = client.models.generate_content(
        model=model,
        contents=user,
        config=types.GenerateContentConfig(
            system_instruction=system,
            response_mime_type="application/json",  # JSON mode
            temperature=TEMPERATURE,
        ),
    )
    return resp.text


def call_anthropic(key, model, system, user):
    """Last-resort provider. Imported lazily so it costs nothing when disabled."""
    import anthropic
    client = anthropic.Anthropic(api_key=key, timeout=TIMEOUT, max_retries=0)
    resp = client.messages.create(
        model=model,
        max_tokens=4096,
        system=system + "\nReply with one JSON object only, no other text.",
        messages=[{"role": "user", "content": user}],
        temperature=TEMPERATURE,
    )
    return "".join(b.text for b in resp.content if b.type == "text")


def status_code(err):
    """Best-effort HTTP status from any SDK's exception (429, 413, 500...)."""
    for attr in ("status_code", "code", "status"):
        val = getattr(err, attr, None)
        if isinstance(val, int):
            return val
    return None
