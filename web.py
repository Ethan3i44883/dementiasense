# Small helpers that run a little JavaScript in the visitor's browser:
# saving cookies (to stay signed in and remember settings) and scrolling to the top.
#
# Note: Streamlit throws away any script that contains "<" followed by a letter,
# so the scripts here never build HTML tags.

import streamlit as st


def init():
    """Call once at the top of every run. Makes an invisible box that holds the scripts."""
    st.session_state["_script_box"] = st.container(key="scripts")


def run_js(js):
    # The counter makes every script different, so the browser runs it each time
    n = st.session_state["_js_count"] = st.session_state.get("_js_count", 0) + 1
    box = st.session_state.get("_script_box") or st
    box.html(f"<script>/* {n} */ {js}</script>", unsafe_allow_javascript=True)


def set_cookie(name, value, days=365):
    """Queue a cookie. It's written by flush(), which the app calls at the start and end of each run
    (so this also works inside button callbacks)."""
    st.session_state.setdefault("_cookie_queue", {})[name] = (value, days)


def flush():
    queue = st.session_state.pop("_cookie_queue", None) or {}
    for name, (value, days) in queue.items():
        run_js("(function () { var s = location.protocol === 'https:' ? '; Secure' : ''; "
               f"document.cookie = '{name}={value}; Max-Age={int(days * 86400)}; Path=/; SameSite=Lax' + s; }})();")


def delete_cookie(name):
    set_cookie(name, "", 0)


def cookie(name):
    try:
        return st.context.cookies.get(name)
    except Exception:
        return None


def scroll_to_top():
    run_js("[0, 150, 450].forEach(t => setTimeout(() => { "
           "document.querySelector('[data-testid=\"stMain\"]')?.scrollTo({top: 0}); window.scrollTo(0, 0); }, t));")
