"""One-off helper: list available models for Groq, Gemini, DeepSeek.

Run from the project folder:  python tools/list_models.py
Claude (Anthropic) is intentionally NOT queried, to save its credits.
Keys are read from .streamlit/secrets.toml and are never printed.
"""
import tomllib
from pathlib import Path

from openai import OpenAI
from google import genai

SECRETS = Path(__file__).resolve().parent.parent / ".streamlit" / "secrets.toml"
keys = tomllib.loads(SECRETS.read_text(encoding="utf-8"))["keys"]


def list_openai_compatible(name, base_url, key_list):
    """Groq and DeepSeek speak the OpenAI API, so one function covers both."""
    for i, key in enumerate(key_list):
        try:
            client = OpenAI(api_key=key, base_url=base_url, timeout=20)
            ids = sorted(m.id for m in client.models.list().data)
            print(f"[{name} key #{i}] OK, {len(ids)} models:")
            for m in ids:
                print("   ", m)
        except Exception as e:  # show only the error type/message, never the key
            print(f"[{name} key #{i}] ERROR: {type(e).__name__}: {str(e)[:200]}")


def check_deepseek_balance(key_list):
    """Listing models works even with zero balance, so also ask for the balance."""
    import json
    import urllib.request
    for i, key in enumerate(key_list):
        try:
            req = urllib.request.Request(
                "https://api.deepseek.com/user/balance",
                headers={"Authorization": f"Bearer {key}"},
            )
            data = json.load(urllib.request.urlopen(req, timeout=20))
            print(f"[DeepSeek key #{i}] is_available={data.get('is_available')}, "
                  f"balance={[b.get('total_balance') + ' ' + b.get('currency') for b in data.get('balance_infos', [])]}")
        except Exception as e:
            print(f"[DeepSeek key #{i}] balance ERROR: {type(e).__name__}: {str(e)[:200]}")


def list_gemini(key_list):
    for i, key in enumerate(key_list):
        try:
            client = genai.Client(api_key=key)
            names = sorted(
                m.name for m in client.models.list()
                if "generateContent" in (m.supported_actions or [])
            )
            print(f"[Gemini key #{i}] OK, {len(names)} models:")
            for m in names:
                print("   ", m)
        except Exception as e:
            print(f"[Gemini key #{i}] ERROR: {type(e).__name__}: {str(e)[:200]}")


if __name__ == "__main__":
    list_openai_compatible("Groq", "https://api.groq.com/openai/v1", keys.get("groq", []))
    list_gemini(keys.get("gemini", []))
    list_openai_compatible("DeepSeek", "https://api.deepseek.com", keys.get("deepseek", []))
    check_deepseek_balance(keys.get("deepseek", []))
