# Languages for DementiaSense.
#
# Every piece of text in the app lives in the lang_xx.py files (one per language), and the
# app asks for it with t("key"). To fix a translation, edit the matching lang file.
# To add a language: copy lang_en.py to lang_xx.py, translate the values (never the keys),
# and add the language to LANGS below.

import functools
import importlib

import streamlit as st

LANGS = {
    "en": {"name": "English", "dir": "ltr", "ai": "English"},
    "id": {"name": "Bahasa Indonesia", "dir": "ltr", "ai": "Indonesian (Bahasa Indonesia)"},
    "zh": {"name": "中文（简体）", "dir": "ltr", "ai": "Simplified Chinese"},
    "hi": {"name": "हिन्दी", "dir": "ltr", "ai": "Hindi"},
    "es": {"name": "Español", "dir": "ltr", "ai": "Spanish"},
    "ar": {"name": "العربية", "dir": "rtl", "ai": "Modern Standard Arabic"},
}
DEFAULT = "en"
MISSING = set()   # (language, key) pairs that fell back to English; handy when testing


@functools.cache
def table(code):
    return importlib.import_module(f"lang_{code}").S


def current():
    code = st.session_state.get("lang", DEFAULT)
    return code if code in LANGS else DEFAULT


def t(key, **values):
    """The text for `key` in the current language (English if it's missing)."""
    text = table(current()).get(key)
    if text is None:
        text = table(DEFAULT).get(key)
        MISSING.add((current(), key))
        if text is None:
            text = key
    if values and isinstance(text, str):
        text = text.format(**values)
    return text


def rtl():
    return LANGS[current()]["dir"] == "rtl"


def from_locale(locale):
    """Pick a language from the browser's setting, like 'id-ID' or 'zh-CN'."""
    code = (locale or "").split("-")[0].split("_")[0].lower()
    return code if code in LANGS else DEFAULT


def first_lower(text):
    """'Using the phone' -> 'using the phone' (languages without capitals are unchanged)."""
    return text[:1].lower() + text[1:] if text else text


def nice_date(d):
    return t("date_fmt").format(d=d.day, m=t("months")[d.month - 1], y=d.year)
