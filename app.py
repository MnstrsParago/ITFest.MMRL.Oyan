"""Oyan: Streamlit interface.

Run:  streamlit run app.py

Everything about the student's work lives only in st.session_state
(memory of this browser session). Nothing is written to disk.
"""
import tomllib
from pathlib import Path

import streamlit as st

from oyan import loader, privacy
from oyan.i18n import LANG_NAMES, t
from oyan.llm import LLMRouter

ROOT = Path(__file__).parent
CONFIG = tomllib.loads((ROOT / "config.toml").read_text(encoding="utf-8"))

st.set_page_config(page_title="Oyan", page_icon="🎓", layout="centered")
ss = st.session_state

# One router per browser session: it keeps the request counter and rate-limit cooldowns.
if "router" not in ss:
    ss.router = LLMRouter(CONFIG, dict(st.secrets))

# ---------- Sidebar: language + reset ----------
with st.sidebar:
    langs = CONFIG["app"]["languages"]
    lang = st.selectbox("Language / Язык", langs, format_func=lambda c: LANG_NAMES.get(c, c))
    if st.button(t(lang, "reset")):
        for k in list(ss.keys()):
            if k != "router":
                del ss[k]
        st.rerun()
    if ss.router.last_used:
        st.caption(t(lang, "model_line", who=ss.router.last_used))
    st.caption(f"API requests: {ss.router.requests}")

st.title("Oyan")
st.write(t(lang, "tagline"))
st.info(t(lang, "privacy_note"), icon="🔒")

# ---------- Step 1: upload the work ----------
st.header(t(lang, "step1"))
up = st.file_uploader(t(lang, "upload"), type=loader.SUPPORTED)
pasted = st.text_area(t(lang, "paste"), height=120)
extra = st.text_input(t(lang, "extra"), help=t(lang, "extra_help"))

if st.button(t(lang, "prepare"), type="primary"):
    try:
        parts = loader.load_work(up.name if up else None, up.getvalue() if up else None, pasted)
        clean, removed = privacy.redact_parts(parts, extra)
        text = loader.render(clean)
        loader.check_length(text, CONFIG["app"]["max_input_chars"])
        # Keep only the CLEAN version; the original is not stored.
        ss.parts, ss.removed, ss.work_text = clean, removed, text
    except loader.LoadError as e:
        st.error(str(e))

if "work_text" in ss:
    st.success(t(lang, "loaded", n=len(ss.parts), chars=len(ss.work_text)))
    st.subheader(t(lang, "removed_title"))
    if ss.removed:
        st.table([{t(lang, "type"): r["type"], t(lang, "value"): r["value"], t(lang, "where"): r["where"]}
                  for r in ss.removed])
    else:
        st.warning(t(lang, "removed_none"))
    with st.expander(t(lang, "preview")):
        st.code(ss.work_text, language=None)
