# Everything about people: staying signed in, the toolbar at the top, family profiles,
# the sign-in page, account settings and the "My progress" page.

import json
from datetime import date, datetime, timedelta, timezone
from html import escape

import altair as alt
import pandas as pd
import streamlit as st

import accounts as A
import web
from i18n import LANGS, first_lower, from_locale, nice_date, t
from style import GARDEN_PLANTS, THEMES, theme_colours

NEXT_CHECKIN_DAYS = {"keep": 182, "watch": 91, "doctor": 91}


# ---------------------------------------------------------------------------
# SETTINGS AND STAYING SIGNED IN (runs at the top of every page)
# ---------------------------------------------------------------------------
def local_today():
    """Today's date where the visitor is, so the streak changes at their midnight."""
    try:
        from zoneinfo import ZoneInfo
        if st.context.timezone:
            return datetime.now(ZoneInfo(st.context.timezone)).date()
    except Exception:
        pass
    try:
        offset = st.context.timezone_offset          # minutes, like JavaScript's getTimezoneOffset()
        if offset is not None:
            return (datetime.now(timezone.utc) - timedelta(minutes=offset)).date()
    except Exception:
        pass
    return date.today()


def init_settings():
    ss = st.session_state
    ss["_run"] = ss.get("_run", 0) + 1
    if "user" not in ss and not ss.get("_restore_tried") and A.configured():
        ss["_restore_tried"] = True
        token = web.cookie("ds_session")
        if token and A.available():
            try:
                found = A.user_for_session(token)
            except Exception:
                found = None
            if found:
                start_session(found, token)
    if ss.get("lang") not in LANGS:
        saved = web.cookie("ds_lang")
        ss["lang"] = saved if saved in LANGS else from_locale(getattr(st.context, "locale", None))
    if ss.get("theme") not in THEMES:
        saved = web.cookie("ds_theme")
        ss["theme"] = saved if saved in THEMES else "garden"
    ss["today"] = local_today().isoformat()


def start_session(found, token=None):
    ss = st.session_state
    if token is None:
        token = A.new_session(found["id"])
        web.set_cookie("ds_session", token, A.SESSION_DAYS)
    ss["user"], ss["token"] = found, token
    if found.get("lang") in LANGS:
        ss["lang"] = found["lang"]
        web.set_cookie("ds_lang", found["lang"])
    if found.get("theme") in THEMES:
        ss["theme"] = found["theme"]
        web.set_cookie("ds_theme", found["theme"])
    ss.pop("_profiles", None)
    mine = profiles()
    remembered = web.cookie("ds_profile")          # the profile last used on this device
    ids = [p["id"] for p in mine]
    ss["profile_id"] = int(remembered) if remembered and remembered.isdigit() and int(remembered) in ids \
        else (ids[0] if ids else None)


def sign_out():
    ss = st.session_state
    try:
        A.end_session(ss.get("token"))
    except Exception:
        pass
    web.set_cookie("ds_session", "", 0)
    web.set_cookie("ds_profile", "", 0)
    for key in ("user", "token", "profile_id", "_profiles", "result", "recommendations", "celebrate"):
        ss.pop(key, None)
    ss["answers_store"] = {}
    ss["view"], ss["step"] = "form", 0


# ---------------------------------------------------------------------------
# WHO IS USING THE APP
# ---------------------------------------------------------------------------
def user():
    return st.session_state.get("user")


def profiles():
    """The signed-in account's profiles (looked up once per page load)."""
    ss = st.session_state
    if not user():
        return []
    cached = ss.get("_profiles")
    if cached and cached[0] == ss.get("_run"):
        return cached[1]
    try:
        mine = A.list_profiles(user()["id"])
    except Exception:
        mine = []
    ss["_profiles"] = (ss.get("_run"), mine)
    return mine


def refresh_profiles():
    st.session_state.pop("_profiles", None)


def active_profile():
    mine = profiles()
    for p in mine:
        if p["id"] == st.session_state.get("profile_id"):
            return p
    return mine[0] if mine else None


def label(p):
    return p["name"] if p["relation"] == "self" else f'{p["name"]} ({t("rel_" + p["relation"])})'


def profile_days(p):
    try:
        return A.play_days_for(p["id"])
    except Exception:
        return []


def profile_stats(p):
    return A.streak_stats(profile_days(p), date.fromisoformat(st.session_state["today"]))


def record_game(game, value, detail):
    """Save a finished game for the profile in use. Returns True if it was the first game today."""
    p = active_profile()
    if not p:
        return False
    today = st.session_state["today"]
    try:
        new_day = A.add_play_day(p["id"], today)
        if value is not None:
            A.add_score(p["id"], game, value, detail, today)
    except Exception:
        st.toast(t("err_save"))
        return False
    if new_day:
        st.session_state["celebrate"] = p["id"]
    return new_day


def best_lines(p):
    try:
        scores = A.scores_for(p["id"])
    except Exception:
        return {}
    by_game = {}
    for s in scores:
        by_game.setdefault(s["game"], []).append(s)
    out = {}
    if by_game.get("speed"):
        out["speed"] = t("best_speed", v=int(min(s["value"] for s in by_game["speed"])))
    if by_game.get("nback"):
        out["nback"] = t("best_nback", v=f"{int(max(s['value'] for s in by_game['nback']))}%")
    if by_game.get("memory"):
        out["memory"] = t("best_memory", v=int(min(s["value"] for s in by_game["memory"])))
    if by_game.get("words"):
        out["words"] = t("best_words", v=len({s["day"] for s in by_game["words"]}))
    return out


# ---------------------------------------------------------------------------
# THE TOOLBAR (top of every page): language, theme, and who's signed in
# ---------------------------------------------------------------------------
def _change_lang():
    code = st.session_state["tb_lang"]
    st.session_state["lang"] = code
    web.set_cookie("ds_lang", code)
    if user():
        try:
            A.update_user(user()["id"], lang=code)
            st.session_state["user"]["lang"] = code
        except Exception:
            pass


def _change_theme():
    name = st.session_state["tb_theme"]
    st.session_state["theme"] = name
    web.set_cookie("ds_theme", name)
    if user():
        try:
            A.update_user(user()["id"], theme=name)
            st.session_state["user"]["theme"] = name
        except Exception:
            pass


def use_profile(profile_id):
    st.session_state["profile_id"] = profile_id
    web.set_cookie("ds_profile", str(profile_id), A.SESSION_DAYS)


def _change_profile():
    use_profile(st.session_state["tb_profile"])


def toolbar(pages, themes):
    ss = st.session_state
    ss["tb_lang"], ss["tb_theme"] = ss["lang"], ss["theme"]
    with st.container(key="toolbar", horizontal=True, horizontal_alignment="right"):
        with st.popover(f":material/translate: {LANGS[ss['lang']]['name']}"):
            st.radio(t("tb_language"), list(LANGS), key="tb_lang", format_func=lambda c: LANGS[c]["name"],
                     on_change=_change_lang)
        with st.popover(f":material/palette: {t('theme_' + ss['theme'])}"):
            st.radio(t("tb_theme"), list(themes), key="tb_theme", format_func=lambda n: t("theme_" + n),
                     on_change=_change_theme)
        if user():
            mine, current = profiles(), active_profile()
            with st.popover(f":material/account_circle: {current['name'] if current else user()['name']}"):
                if len(mine) > 1:
                    ss["tb_profile"] = current["id"]
                    st.radio(t("tb_who"), [p["id"] for p in mine], key="tb_profile",
                             format_func=lambda i: label(next(p for p in mine if p["id"] == i)),
                             on_change=_change_profile)
                st.page_link(pages["progress"], label=t("tb_progress"), icon=":material/monitoring:")
                st.page_link(pages["account"], label=t("tb_account"), icon=":material/settings:")
                if st.button(t("tb_signout"), key="tb_signout", width="stretch"):
                    sign_out()
                    st.rerun()


def who_is_this_for():
    """At the start of a check-in: pick the family member it's for."""
    mine = profiles()
    if len(mine) < 2:
        return
    ss = st.session_state
    ss["checkin_for"] = active_profile()["id"]
    st.selectbox(t("who_for"), [p["id"] for p in mine], key="checkin_for",
                 format_func=lambda i: label(next(p for p in mine if p["id"] == i)),
                 on_change=lambda: use_profile(ss["checkin_for"]))


# ---------------------------------------------------------------------------
# SAVING A CHECK-IN AND COMPARING WITH LAST TIME (on the result page)
# ---------------------------------------------------------------------------
def _sign_texts(signs):
    out = {f"y:{k}": t(f"sign_{k}") for k in signs.get("yes", [])}
    for part in ("a", "b"):
        for i in signs.get(part, []):
            out[f"{part}:{i}"] = t("help_one", task=first_lower(t(f"checklist_{part}")[i]))
    return out


def compare_html(now_signs, now_a, now_b, before):
    """What changed between a check-in and an earlier saved one."""
    new, old = _sign_texts(now_signs), _sign_texts(before["signs"])
    lines = [f'<p><b>{escape(t("compare_title", date=nice_date(date.fromtimestamp(before["created_at"]))))}</b></p>']
    added = [new[k] for k in new if k not in old]
    gone = [old[k] for k in old if k not in new]
    if added:
        lines.append(f'<p>{escape(t("compare_new", items="; ".join(added)))}</p>')
    if gone:
        lines.append(f'<p>{escape(t("compare_gone", items="; ".join(gone)))}</p>')
    if not added and not gone:
        lines.append(f'<p>{escape(t("compare_same"))}</p>')
    lines.append("<p>" + escape(t("compare_scores", a1=f"{before['self_care']:g}", a2=f"{now_a:g}",
                                  b1=f"{before['everyday']:g}", b2=f"{now_b:g}")) + "</p>")
    return '<div class="compare">' + "".join(lines) + "</div>"


def save_and_compare_card(result, pages):
    if not A.configured():
        return
    p = next((x for x in profiles() if x["id"] == result.get("profile_id")), None) if user() else None
    with st.container(key="card_save"):
        st.markdown(f"### {t('save_title')}")
        if not user() or not p:
            st.markdown(t("save_guest"))
            if st.button(t("acct_promo_btn"), key="save_create"):
                st.session_state["account_tab"] = "create"
                st.switch_page(pages["account"])
            return
        try:
            history = A.checkins_for(p["id"])
        except Exception:
            st.warning(t("err_db"))
            return
        if result.get("saved"):
            st.success(t("saved_msg", name=p["name"]))
            earlier = [c for c in history if c["id"] != result["saved"]]
        else:
            st.markdown(t("save_body", name=p["name"]))
            if st.button(t("save_btn", name=p["name"]), type="primary", key="save_checkin"):
                try:
                    result["saved"] = A.save_checkin(p["id"], result["mode"], result["step"], result["self_care"],
                                                     result["everyday"], result["signs"])
                    st.rerun()
                except Exception:
                    st.error(t("err_save"))
            earlier = history
        if earlier:
            st.html(compare_html(result["signs"], result["self_care"], result["everyday"], earlier[0]))


# ---------------------------------------------------------------------------
# PAGE: SIGN IN / CREATE ACCOUNT, or ACCOUNT SETTINGS when signed in
# ---------------------------------------------------------------------------
def account_page(pages):
    if not A.configured():
        st.html(f'<div class="step-head"><h1>{t("acct_off_title")}</h1><p>{t("acct_off_body")}</p></div>')
        return
    if not A.available():
        st.html(f'<div class="step-head"><h1>{t("acct_title_guest")}</h1></div>')
        st.warning(t("err_db"))
        return
    if user():
        settings_view(pages)
    else:
        sign_in_view(pages)


def _guest_days_bridge():
    """Reads a guest's garden from this browser, so it can move into a new account."""
    box = st.session_state.get("_script_box") or st
    with box:
        result = _BRIDGE(key="ds_guest_days", default={"days": []}, on_days_change=lambda: None)
    days = result.get("days") if result is not None else None
    return days if isinstance(days, list) else []


_BRIDGE = st.components.v2.component("ds_guest_bridge", js="""
export default function (component) {
  const { setStateValue } = component;
  let days = [];
  try { days = (JSON.parse(localStorage.getItem("dementiasense_garden_v1") || "{}").days) || []; } catch (e) {}
  setStateValue("days", days);
}
""")


def sign_in_view(pages):
    ss = st.session_state
    st.html(f'<div class="step-head"><h1>{t("acct_title_guest")}</h1><p>{t("acct_sub_guest")}</p></div>')
    guest_days = _guest_days_bridge()
    tabs = ["signin", "create"]
    choice = st.segmented_control(t("tab_signin"), tabs, format_func=lambda k: t("tab_" + k),
                                  default=ss.pop("account_tab", "signin"), required=True,
                                  key="account_tab_choice", label_visibility="collapsed")
    with st.container(key="card_signin"):
        if choice == "signin":
            with st.form("signin_form", border=False):
                email = st.text_input(t("f_email"), autocomplete="email")
                password = st.text_input(t("f_password"), type="password", autocomplete="current-password")
                go = st.form_submit_button(t("btn_signin"), type="primary", width="stretch")
            st.caption(t("forgot"))
            if go:
                try:
                    found, error = A.sign_in(email, password)
                except Exception:
                    found, error = None, "err_db"
                if error:
                    st.error(t(error))
                else:
                    start_session(found)
                    st.toast(t("welcome_back", name=found["name"]))
                    st.switch_page(pages["home"])
        else:
            with st.form("create_form", border=False):
                name = st.text_input(t("f_name"), max_chars=60, autocomplete="name")
                email = st.text_input(t("f_email"), autocomplete="email")
                password = st.text_input(t("f_password"), type="password", help=t("f_password_help"),
                                         autocomplete="new-password")
                password2 = st.text_input(t("f_password2"), type="password", autocomplete="new-password")
                agree = st.checkbox(t("consent"))
                go = st.form_submit_button(t("btn_create"), type="primary", width="stretch")
            if go:
                if not agree:
                    st.error(t("err_consent"))
                elif password != password2:
                    st.error(t("err_pw_match"))
                else:
                    try:
                        found, error = A.sign_up(email, name, password, ss["lang"], ss["theme"])
                    except Exception:
                        found, error = None, "err_db"
                    if error:
                        st.error(t(error))
                    else:
                        start_session(found)
                        moved = 0
                        if guest_days and active_profile():
                            try:
                                moved = A.merge_play_days(active_profile()["id"], guest_days)
                            except Exception:
                                moved = 0
                        st.toast(t("welcome_new", name=found["name"]))
                        if moved:
                            st.toast(t("merged_days", n=moved))
                        st.switch_page(pages["home"])


def settings_view(pages):
    ss, me = st.session_state, user()
    st.html(f'<div class="step-head"><h1>{t("acct_title")}</h1><p>{escape(t("acct_signed_in", email=me["email"]))}</p></div>')

    # Family profiles
    with st.container(key="card_profiles"):
        st.markdown(f"### {t('sec_profiles')}")
        st.caption(t("profiles_help"))
        current = active_profile()
        for p in profiles():
            row, actions = st.columns([3, 2], vertical_alignment="center")
            tag = f' <span class="pill-note">{t("profile_active")}</span>' if current and p["id"] == current["id"] else ""
            row.html(f'<div class="profile-row"><span class="avatar">{escape(p["name"][:1].upper())}</span>'
                     f'<div><h4>{escape(p["name"])}{tag}</h4><p>{t("rel_" + p["relation"])}</p></div></div>')
            with actions.container(horizontal=True, horizontal_alignment="right"):
                if not (current and p["id"] == current["id"]):
                    if st.button(t("btn_use"), key=f"use_{p['id']}"):
                        use_profile(p["id"])
                        st.rerun()
                if p["relation"] != "self":
                    if st.button(t("btn_remove"), key=f"rm_{p['id']}"):
                        ss["confirm_remove"] = p["id"]
            if ss.get("confirm_remove") == p["id"]:
                st.warning(t("remove_confirm", name=p["name"]))
                c1, c2 = st.columns(2)
                if c1.button(t("btn_yes_remove"), key=f"rm_yes_{p['id']}", type="primary", width="stretch"):
                    A.remove_profile(me["id"], p["id"])
                    ss.pop("confirm_remove", None)
                    if ss.get("profile_id") == p["id"]:
                        ss["profile_id"] = None
                    refresh_profiles()
                    st.rerun()
                if c2.button(t("btn_cancel"), key=f"rm_no_{p['id']}", width="stretch"):
                    ss.pop("confirm_remove", None)
                    st.rerun()
        st.markdown(f"#### {t('add_profile_title')}")
        with st.form("add_profile", border=False, clear_on_submit=True):
            c1, c2 = st.columns([3, 2])
            name = c1.text_input(t("f_profile_name"), max_chars=60)
            relation = c2.selectbox(t("f_relation"), [r for r in A.RELATIONS if r != "self"],
                                    format_func=lambda r: t("rel_" + r))
            added = st.form_submit_button(t("btn_add"))
        if added:
            new_id, error = A.add_profile(me["id"], name, relation)
            if error:
                st.error(t(error))
            else:
                refresh_profiles()
                st.toast(t("added_msg", name=name.strip()))
                st.rerun()

    # Name, password, data
    with st.container(key="card_settings"):
        st.markdown(f"### {t('sec_settings')}")
        with st.form("rename", border=False):
            new_name = st.text_input(t("f_display_name"), value=me["name"], max_chars=60)
            if st.form_submit_button(t("btn_save")) and new_name.strip():
                A.update_user(me["id"], name=new_name.strip())
                mine = next((p for p in profiles() if p["relation"] == "self"), None)
                if mine:
                    A.rename_profile(me["id"], mine["id"], new_name.strip())
                me["name"] = new_name.strip()
                refresh_profiles()
                st.toast(t("saved_settings"))
                st.rerun()
        st.markdown(f"#### {t('sec_password')}")
        with st.form("password", border=False, clear_on_submit=True):
            old = st.text_input(t("f_old_pw"), type="password", autocomplete="current-password")
            new = st.text_input(t("f_new_pw"), type="password", help=t("f_password_help"), autocomplete="new-password")
            changed = st.form_submit_button(t("btn_change_pw"))
        if changed:
            error = A.change_password(me["id"], old, new)
            if error:
                st.error(t(error))
            else:
                ss["token"] = A.new_session(me["id"])           # keep this device signed in
                web.set_cookie("ds_session", ss["token"], A.SESSION_DAYS)
                st.success(t("pw_changed"))

    with st.container(key="card_data"):
        st.markdown(f"### {t('sec_data')}")
        st.markdown(t("data_body"))
        st.download_button(t("btn_download"), json.dumps(A.export_data(me["id"]), indent=2, ensure_ascii=False),
                           file_name="dementiasense-my-data.json", mime="application/json")
        with st.expander(t("btn_delete")):
            typed = st.text_input(t("delete_confirm"), key="delete_typed")
            if st.button(t("btn_delete_forever"), type="primary", disabled=typed.strip() != t("delete_word")):
                A.delete_account(me["id"])
                sign_out()
                st.toast(t("deleted_msg"))
                st.switch_page(pages["home"])
        if st.button(t("btn_signout"), key="signout_bottom"):
            sign_out()
            st.toast(t("signed_out"))
            st.switch_page(pages["home"])


# ---------------------------------------------------------------------------
# PAGE: MY PROGRESS (signed in)
# ---------------------------------------------------------------------------
def _line_chart(df, x, y, colour_field=None, y_title=None):
    c = theme_colours(st.session_state.theme)
    enc = {"x": alt.X(f"{x}:T", title=None, axis=alt.Axis(labelColor=c["ink"], format="%d %b", grid=False,
                                                        tickCount=5, labelOverlap=True)),
           "y": alt.Y(f"{y}:Q", title=y_title, axis=alt.Axis(labelColor=c["ink"], titleColor=c["muted"],
                                                              gridColor=c["line"]))}
    base = alt.Chart(df)
    if colour_field:
        enc["color"] = alt.Color(f"{colour_field}:N", title=None,
                                 scale=alt.Scale(range=[c["leaf"], c["accent"]]),
                                 legend=alt.Legend(orient="bottom", labelColor=c["ink"]))
    chart = base.mark_line(point=True, strokeWidth=3).encode(**enc, tooltip=[f"{x}:T", f"{y}:Q"])
    return chart.properties(height=240, background=c["chart_bg"]).configure_view(stroke=None)


def progress_page(pages):
    p = active_profile()
    if not user() or not p:
        st.switch_page(pages["account"])
        return
    st.html(f'<div class="step-head"><h1>{escape(t("prog_title", name=p["name"]))}</h1><p>{t("prog_sub")}</p></div>')
    tab_names = ["overview", "checkins", "scores"]
    tab = st.segmented_control(t("tab_overview"), tab_names, format_func=lambda k: t("tab_" + k),
                               default="overview", required=True, key="progress_tab",
                               label_visibility="collapsed")
    try:
        history = A.checkins_for(p["id"])
        scores = A.scores_for(p["id"])
        stats = profile_stats(p)
    except Exception:
        st.warning(t("err_db"))
        return

    if tab == "overview":
        with st.container(key="card_overview"):
            grown = sum(1 for _, need, _ in GARDEN_PLANTS if stats["total"] >= need)
            cols = st.columns(4)
            cols[0].metric(t("stat_streak"), stats["streak"])
            cols[1].metric(t("stat_best"), stats["best"])
            cols[2].metric(t("stat_total"), stats["total"])
            cols[3].metric(t("stat_plants"), f"{grown} / {len(GARDEN_PLANTS)}")
            if history:
                last = history[0]
                last_day = date.fromtimestamp(last["created_at"])
                due = last_day + timedelta(days=NEXT_CHECKIN_DAYS.get(last["step"], 182))
                today = date.fromisoformat(st.session_state["today"])
                st.markdown(t("next_due", date=nice_date(last_day)) if due <= today
                            else t("next_checkin", date=nice_date(due)))
                if last["step"] == "doctor":
                    st.caption(t("next_doctor"))
            else:
                st.markdown(t("no_checkins"))
            c1, c2 = st.columns(2)
            if c1.button(t("btn_checkin_now"), type="primary", width="stretch"):
                st.switch_page(pages["checkin"])
            if c2.button(t("btn_play"), width="stretch"):
                st.switch_page(pages["games"])

    elif tab == "checkins":
        with st.container(key="card_history"):
            if not history:
                st.markdown(t("no_checkins"))
                if st.button(t("btn_checkin_now"), type="primary"):
                    st.switch_page(pages["checkin"])
            else:
                if len(history) >= 2:
                    rows = []
                    for c in reversed(history):
                        when = datetime.fromtimestamp(c["created_at"])
                        rows += [{"when": when, "score": c["self_care"], "kind": t("series_self")},
                                 {"when": when, "score": c["everyday"], "kind": t("series_every")}]
                    st.markdown(f"**{t('chart_daily')}**")
                    st.altair_chart(_line_chart(pd.DataFrame(rows), "when", "score", "kind"), width="stretch",
                                    theme=None)
                    st.html(compare_html(history[0]["signs"], history[0]["self_care"], history[0]["everyday"],
                                         history[1]))
                for c in history:
                    texts = list(_sign_texts(c["signs"]).values())
                    st.html(f'<div class="history-row"><h4>{escape(t("out_" + c["step"] + "_title"))}</h4>'
                            f'<span class="when-tag">{nice_date(date.fromtimestamp(c["created_at"]))}</span></div>'
                            f'<p class="best-line">{escape(t("checkin_signs", items="; ".join(texts)) if texts else t("checkin_nothing"))}</p>')
                    if st.button(t("btn_delete_entry"), key=f"del_{c['id']}", type="tertiary", icon=":material/delete:"):
                        A.delete_checkin(p["id"], c["id"])
                        st.rerun()

    else:
        with st.container(key="card_scores"):
            if not scores:
                st.markdown(t("no_scores"))
                if st.button(t("btn_play"), type="primary"):
                    st.switch_page(pages["games"])
            for game, metric in (("speed", "m_speed"), ("nback", "m_nback"), ("memory", "m_memory"),
                                 ("words", "m_words")):
                rows = [s for s in scores if s["game"] == game]
                if not rows:
                    continue
                st.markdown(f"#### {t('game_' + game)}")
                st.caption(t("games_played", n=len(rows)))
                if game == "words":
                    continue
                df = pd.DataFrame([{"when": datetime.fromtimestamp(s["created_at"]), "value": s["value"]} for s in rows])
                st.altair_chart(_line_chart(df, "when", "value", y_title=t(metric)), width="stretch", theme=None)
