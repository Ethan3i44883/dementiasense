# DementiaSense - your brain health companion
# Run it with:   streamlit run app.py
#
# The files that make up the app:
#   app.py            this file: the pages and how they fit together
#   account_pages.py  signing in, family profiles, settings and "My progress"
#   accounts.py       the database (only used when one is connected in Secrets)
#   games.py          the brain games and the daily streak garden
#   style.py          colours, themes, animations and drawings
#   i18n.py + lang_xx.py   every piece of text, in each language
#   web.py            tiny browser helpers (cookies, scrolling)

import json
import os
import urllib.parse

import altair as alt
import joblib
import pandas as pd
import sklearn
import streamlit as st

import account_pages as ap
import accounts as A
import games
import web
from i18n import LANGS, current, first_lower, rtl, t
from style import (FAMILY_IMG, GARDEN_IMG, GLOBAL_CSS, LIFE_HTML, LOGO_SVG, SHELF_IMG, THEMES, img,
                   noticed_html, outcome_html, steps_html, theme_colours, theme_css)

# The Gemini model we call. Free-tier model names change over time - if you get a
# "model not found" error, check https://ai.google.dev/gemini-api/docs/models
GEMINI_MODEL = "gemini-3.1-flash-lite"

st.set_page_config(page_title="DementiaSense", page_icon="🌱", layout="centered",
                   initial_sidebar_state="collapsed")
web.init()
ap.init_settings()          # signs people back in, picks their language and theme
web.flush()
st.html(GLOBAL_CSS)
st.html(theme_css(st.session_state.theme, current(), rtl()))
with st.container(key="life"):
    st.html(LIFE_HTML)      # the drifting leaves, fireflies and clouds behind every page


# ---------------------------------------------------------------------------
# 1. LOAD THE 4 FILES FROM DAY 1
# ---------------------------------------------------------------------------
@st.cache_resource
def load_files():
    everyday_model = joblib.load("everyday_model.pkl")
    advanced_model = joblib.load("advanced_model.pkl")
    with open("model_metadata.json") as f:
        meta = json.load(f)
    with open("feature_ranges.json") as f:
        ranges = json.load(f)
    return everyday_model, advanced_model, meta, ranges


try:
    everyday_model, advanced_model, meta, ranges = load_files()
except FileNotFoundError as e:
    st.error(f"Missing file: {e.filename}. Put all 4 model files in the same folder as app.py.")
    st.stop()

trained_version = meta.get("sklearn_version")
if trained_version and trained_version != sklearn.__version__:
    st.warning(f"Your models were trained with scikit-learn {trained_version}, but this computer has "
               f"{sklearn.__version__}. If predictions fail, put `scikit-learn=={trained_version}` "
               f"in requirements.txt and reinstall.")


def rng(feature):
    """Min, max and median of a feature in the training data (from feature_ranges.json)."""
    r = ranges[feature]
    return r["min"], r["max"], r["median"]


# ---------------------------------------------------------------------------
# 2. LOOKUP TABLES (the words themselves live in the lang files)
# ---------------------------------------------------------------------------
ANSWER_POINTS = {"On my own": 1.0, "With some help": 0.5, "Can't do it": 0.0}
EDUCATION = ["None", "High school", "Bachelor's degree", "Higher than bachelor's"]
BAND_TO_STEP = {"Low": "keep", "Moderate": "watch", "High": "doctor"}   # a next step, not a risk label
NOTICE_KEYS = ["MemoryComplaints", "Forgetfulness", "Confusion", "Disorientation", "PersonalityChanges",
               "DifficultyCompletingTasks", "BehavioralProblems", "FamilyHistoryAlzheimers"]


def risk_band(probability):
    if probability < meta["low_cut"]:
        return "Low"
    if probability < meta["high_cut"]:
        return "Moderate"
    return "High"


# ---------------------------------------------------------------------------
# 3. REMEMBERING ANSWERS BETWEEN STEPS
# ---------------------------------------------------------------------------
# Streamlit forgets a question's answer when that question isn't on screen.
# So every answer is also copied into one dictionary that survives page changes.
# Answers are stored in English ("Yes", "On my own"...) whatever language is on screen.
def store():
    return st.session_state.setdefault("answers_store", {})


def sync_widgets():
    """Copy every question's current value (keys start with w_) into the store."""
    s = store()
    for key, value in st.session_state.items():
        if isinstance(key, str) and key.startswith("w_"):
            s[key[2:]] = value


def ask_choice(label, key, options, default, prefix, help=None):
    s = store()
    value = st.radio(label, options, index=options.index(s.get(key, default)), key=f"w_{key}",
                     horizontal=True, help=help, format_func=lambda o: t(f"{prefix}{o}"))
    s[key] = value
    return value


def ask_yes_no(key):
    return ask_choice(t(f"q_{key}"), key, ["No", "Yes"], "No", "opt_")


def ask_slider(label, key, lo, hi, default, help=None):
    s = store()
    value = st.slider(label, lo, hi, s.get(key, default), key=f"w_{key}", help=help)
    s[key] = value
    return value


def ask_number(container, label, key, lo, hi, default):
    s = store()
    value = container.number_input(label, lo, hi, s.get(key, default), key=f"w_{key}")
    s[key] = value
    return value


def build_answers():
    """Turn the stored answers into the numbers the model expects."""
    s = store()
    yn = lambda k: 1 if s.get(k, "No") == "Yes" else 0
    lo, hi, _ = rng("BMI")
    bmi = s.get("weight", 65) / (s.get("height", 165) / 100) ** 2
    bmi = min(max(bmi, lo), hi)                    # keep inside the training range
    answers = {
        "Age": s.get("age", 75),
        "Gender": 1 if s.get("sex", "Male") == "Female" else 0,
        "EducationLevel": EDUCATION.index(s.get("education", "High school")),
        "BMI": round(bmi, 1),
        "Smoking": yn("smoking"),
        "AlcoholConsumption": s.get("alcohol", 2),
        "PhysicalActivity": s.get("activity", 3),
        "DietQuality": s.get("diet", 5),
        "SleepQuality": s.get("sleep", 7),
        "FamilyHistoryAlzheimers": yn("family"),
        "CardiovascularDisease": yn("cardio"),
        "Diabetes": yn("diabetes"),
        "Depression": yn("depression"),
        "HeadInjury": yn("head"),
        "Hypertension": yn("hypertension"),
        "FunctionalAssessment": sum(ANSWER_POINTS[s.get(f"b{i}", "On my own")] for i in range(10)),
        "MemoryComplaints": yn("memory"),
        "BehavioralProblems": yn("behaviour"),
        "ADL": sum(ANSWER_POINTS[s.get(f"a{i}", "On my own")] for i in range(10)),
        "Confusion": yn("confusion"),
        "Disorientation": yn("disoriented"),
        "PersonalityChanges": yn("personality"),
        "DifficultyCompletingTasks": yn("tasks"),
        "Forgetfulness": yn("forgetful"),
    }
    if s.get("advanced", False):
        for feat, default in [("MMSE", 28), ("SystolicBP", 125), ("DiastolicBP", 80),
                              ("CholesterolTotal", 200), ("CholesterolLDL", 110),
                              ("CholesterolHDL", 55), ("CholesterolTriglycerides", 150)]:
            answers[feat] = s.get(feat, default)
    return answers


def noticed_lines(signs):
    """Plain sentences for what stood out, in the language on screen."""
    lines = [t(f"sign_{k}") for k in signs.get("yes", [])]
    for prefix, area in (("a", "area_a"), ("b", "area_b")):
        items = [t(f"checklist_{prefix}")[i] for i in signs.get(prefix, [])]
        if len(items) > 3:              # many items: one summary line instead of a long list
            examples = t("list_sep").join(first_lower(x) for x in items[:3])
            lines.append(t("help_many", n=len(items), area=t(area), examples=examples))
        else:
            lines += [t("help_one", task=first_lower(x)) for x in items]
    return lines


# ---------------------------------------------------------------------------
# 4. THE LLM STEP: ask Gemini for educational recommendations
# ---------------------------------------------------------------------------
# The API key lives in Streamlit Cloud's "Secrets" box (or an environment variable).
# It is NEVER written in this file.
def ask_gemini(result):
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        try:
            api_key = st.secrets["GEMINI_API_KEY"]
        except Exception:
            return False, t("err_ai_key")

    a = result["answers"]
    yes = lambda k: "yes" if a.get(k) == 1 else "no"
    language = LANGS[current()]["ai"]
    prompt = f"""You are writing for an educational brain-health app used by older adults and their families.
Write in {language}, in plain, warm, simple language. Keep it under 300 words.

The user's screening result:
- Suggested next step from our model: "{t('out_' + result.get('step', 'keep') + '_title')}"
- The model compares answers to a public Kaggle dataset of people who already had or did not have
  Alzheimer's. It is NOT clinically validated, it does NOT diagnose, and it does NOT predict the future.

The user's answers on factors that can be changed:
- Exercise: {a['PhysicalActivity']} hours per week
- Diet quality: {a['DietQuality']}/10
- Sleep quality: {a['SleepQuality']}/10 (scale 4-10)
- Smoking: {yes('Smoking')}
- Alcohol: {a['AlcoholConsumption']} units per week
- BMI: {a['BMI']}
- High blood pressure: {yes('Hypertension')}; diabetes: {yes('Diabetes')}; depression: {yes('Depression')}
Symptoms reported: memory complaints {yes('MemoryComplaints')}, forgetfulness {yes('Forgetfulness')},
confusion {yes('Confusion')}, getting lost {yes('Disorientation')}.

Write exactly these four sections, using these headings, written exactly like this:
### {t('tips_h1')}
A short explanation of which of the user's answers relate to known dementia risk factors.
### {t('tips_h2')}
Three general, evidence-based suggestions for the factors they can change. Base them on widely accepted
research (for example the Lancet Commission on dementia prevention). Do not invent statistics.
### {t('tips_h3')}
A short explanation of when someone should discuss memory or thinking concerns with a healthcare professional.
Mention that treatable conditions (like thyroid problems, low vitamin B12 or depression) can also cause memory problems.
### {t('tips_h4')}
One sentence saying this is educational information, not a diagnosis or a personal medical prescription.

Do not recommend specific medicines or doses. Do not say the user has or will get dementia.
Do not use the words "high risk" or give the user a score. Keep the tone calm and encouraging."""

    try:
        from google import genai
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(model=GEMINI_MODEL, contents=prompt)
        return True, response.text
    except Exception as e:
        message = str(e)
        if "429" in message or "RESOURCE_EXHAUSTED" in message:
            return False, t("err_ai_busy")
        if "API key" in message or "401" in message or "403" in message:
            return False, t("err_ai_bad_key")
        return False, t("err_ai_other", msg=message)


def card(key):
    """A white rounded card. Anything written inside `with card(...)` goes in it."""
    return st.container(key=f"card_{key}")


# ---------------------------------------------------------------------------
# 5. PAGE: HOME
# ---------------------------------------------------------------------------
def home_page():
    user, profile = ap.user(), ap.active_profile()
    hero = st.container(key="hero")
    left, right = hero.columns([1.15, 1], vertical_alignment="center", gap="large")
    with left:
        st.html(f'<div class="hero"><h1>{t("hero_title")}</h1>'
                f'<p class="hero-tagline">{t("hero_tagline")}</p>'
                f'<p class="hero-lede">{t("hero_lede")}</p></div>')
        b1, b2 = st.container(key="hero_btns").columns(2)
        if b1.button(t("btn_start_checkin"), type="primary", width="stretch"):
            st.switch_page(PAGES["checkin"])
        if b2.button(t("btn_play"), width="stretch"):
            st.switch_page(PAGES["games"])
        note = t("hero_note_user", name=user["name"]) if user else t("hero_note_guest")
        st.html(f'<p class="hero-note">{note}</p>')
    with right:
        st.html(img(GARDEN_IMG, t("garden_alt")))

    st.html(f"""
<section class="how">
  <h2>{t("how_title")}</h2>
  <ol class="how-steps">
    <li><span class="how-num">1</span><div><h3>{t("how1_t")}</h3><p>{t("how1_p")}</p></div></li>
    <li><span class="how-num">2</span><div><h3>{t("how2_t")}</h3><p>{t("how2_p")}</p></div></li>
    <li><span class="how-num">3</span><div><h3>{t("how3_t")}</h3><p>{t("how3_p")}</p></div></li>
  </ol>
</section>""")

    # The daily streak: what it is first, then the garden that shows it
    with st.container(key="card_promo"):
        art, words = st.columns([1, 1.15], vertical_alignment="center", gap="large")
        with art:
            st.html(img(SHELF_IMG, t("shelf_alt")))
        with words:
            st.html(f'<div class="promo"><h2>{t("promo_title")}</h2><p>{t("promo_body")}</p></div>')
            games.garden_badge(ap.profile_stats(profile) if profile else None)
            if st.button(t("promo_btn"), type="primary"):
                st.switch_page(PAGES["games"])

    if not user and A.configured():
        with st.container(key="card_promo_account"):
            st.html(f'<div class="promo"><h2>{t("acct_promo_title")}</h2><p>{t("acct_promo_body")}</p></div>')
            if st.button(t("acct_promo_btn")):
                st.session_state["account_tab"] = "create"
                st.switch_page(PAGES["account"])

    st.html(f"""
<section class="family">
  {img(FAMILY_IMG, t("family_alt"))}
  <div><h3>{t("family_title")}</h3><p>{t("family_body")}</p></div>
</section>
<p class="footnote">{t("footnote")}</p>""")


# ---------------------------------------------------------------------------
# 6. PAGE: CHECK-IN (one section per screen, then the result)
# ---------------------------------------------------------------------------
def step_list():
    steps = ["about", "habits", "health", "memory", "daily"]
    if store().get("advanced", False):
        steps.append("report")
    return steps


def go_to_step(delta):
    sync_widgets()
    st.session_state.step = max(0, min(st.session_state.step + delta, len(step_list()) - 1))
    st.session_state.scroll = True


def finish_checkin():
    sync_widgets()
    s = store()
    mode = "advanced" if s.get("advanced", False) else "everyday"
    answers = build_answers()
    features = meta[mode]["features"]               # the exact column order from Colab
    row = pd.DataFrame([answers])[features]
    model = advanced_model if mode == "advanced" else everyday_model
    probability = float(model.predict_proba(row)[0, 1])
    signs = {"yes": [k for k in NOTICE_KEYS if answers.get(k) == 1],
             "a": [i for i in range(10) if s.get(f"a{i}", "On my own") != "On my own"],
             "b": [i for i in range(10) if s.get(f"b{i}", "On my own") != "On my own"]}
    band = risk_band(probability)
    profile = ap.active_profile()
    st.session_state.result = {"mode": mode, "probability": probability, "band": band,
                               "step": BAND_TO_STEP[band], "answers": answers, "signs": signs,
                               "self_care": answers["ADL"], "everyday": answers["FunctionalAssessment"],
                               "profile_id": profile["id"] if profile else None, "saved": None}
    st.session_state.pop("recommendations", None)
    st.session_state.view = "result"
    st.session_state.scroll = True


def restart_checkin():
    # A new check-in starts with fresh answers (the check-up report switch is kept)
    advanced = store().get("advanced", False)
    st.session_state.answers_store = {"advanced": advanced}
    for key in [k for k in st.session_state.keys() if isinstance(k, str) and k.startswith("w_")]:
        del st.session_state[key]
    st.session_state.step = 0
    st.session_state.view = "form"
    st.session_state.scroll = True


def show_step(step):
    if step == "about":
        ap.who_is_this_for()
        with card("mode"):
            s = store()
            advanced = st.toggle(t("adv_toggle"), value=s.get("advanced", False), key="w_advanced",
                                 help=t("adv_help"))
            s["advanced"] = advanced
            st.caption(t("adv_caption"))
        with card("about"):
            lo, hi, med = rng("Age")
            ask_slider(t("q_age"), "age", int(lo), int(hi), int(med), help=t("q_age_help", lo=int(lo), hi=int(hi)))
            ask_choice(t("q_sex"), "sex", ["Male", "Female"], "Male", "opt_")
            s = store()
            education = st.selectbox(t("q_education"), EDUCATION,
                                     index=EDUCATION.index(s.get("education", "High school")),
                                     key="w_education", format_func=lambda e: t(f"edu_{e}"))
            s["education"] = education
            c1, c2 = st.columns(2)
            ask_number(c1, t("q_height"), "height", 120, 220, 165)
            ask_number(c2, t("q_weight"), "weight", 30, 200, 65)

    elif step == "habits":
        with card("habits"):
            ask_yes_no("smoking")
            lo, hi, _ = rng("AlcoholConsumption")
            ask_slider(t("q_alcohol"), "alcohol", int(lo), int(hi), 2, help=t("q_alcohol_help"))
            lo, hi, _ = rng("PhysicalActivity")
            ask_slider(t("q_activity"), "activity", int(lo), int(hi), 3)
            lo, hi, _ = rng("DietQuality")
            ask_slider(t("q_diet"), "diet", int(lo), int(hi), 5)
            lo, hi, _ = rng("SleepQuality")
            ask_slider(t("q_sleep"), "sleep", int(lo), int(hi), 7)

    elif step == "health":
        with card("health"):
            for key in ("family", "cardio", "diabetes", "depression", "head", "hypertension"):
                ask_yes_no(key)

    elif step == "memory":
        with card("memory"):
            for key in ("memory", "forgetful", "confusion", "disoriented", "personality", "tasks", "behaviour"):
                ask_yes_no(key)

    elif step == "daily":
        for prefix in ("a", "b"):
            with card(f"daily_{prefix}"):
                st.markdown(f"#### {t(f'daily_{prefix}_title')}")
                for i, item in enumerate(t(f"checklist_{prefix}")):
                    ask_choice(item, f"{prefix}{i}", list(ANSWER_POINTS), "On my own", "ans_")

    elif step == "report":
        with card("report"):
            lo, hi, _ = rng("MMSE")
            ask_slider(t("q_mmse"), "MMSE", int(lo), int(hi), 28, help=t("q_mmse_help"))
            c1, c2 = st.columns(2)
            for col, feat, default in [(c1, "SystolicBP", 125), (c2, "DiastolicBP", 80),
                                       (c1, "CholesterolTotal", 200), (c2, "CholesterolLDL", 110),
                                       (c1, "CholesterolHDL", 55), (c2, "CholesterolTriglycerides", 150)]:
                lo, hi, _ = rng(feat)
                ask_number(col, t(f"q_{feat}"), feat, int(lo), int(hi), default)


def checkin_page():
    st.session_state.setdefault("step", 0)
    st.session_state.setdefault("view", "form")
    if st.session_state.pop("scroll", False):
        web.scroll_to_top()

    if st.session_state.view == "result" and "result" in st.session_state:
        result_view()
        return

    steps = step_list()
    st.session_state.step = min(st.session_state.step, len(steps) - 1)
    idx = st.session_state.step
    step = steps[idx]

    titles = [t(f"step_{s}") for s in steps]
    st.html(steps_html(titles, idx, t("step_label"), t("tracker_label"), t("plant_alt", i=idx + 1, n=len(steps))))
    st.html(f'<div class="step-head"><h1>{t(f"step_{step}")}</h1><p>{t(f"intro_{step}")}</p></div>')

    show_step(step)

    back, _, nxt = st.columns([1, 0.6, 1.4])
    if idx > 0:
        back.button(t("btn_back"), on_click=go_to_step, args=(-1,), width="stretch")
    if idx < len(steps) - 1:
        nxt.button(t("btn_next"), type="primary", on_click=go_to_step, args=(1,), width="stretch")
    else:
        nxt.button(t("btn_result"), type="primary", on_click=finish_checkin, width="stretch")


def result_view():
    result = st.session_state.result
    band, probability, res_mode = result["band"], result["probability"], result["mode"]
    step = result.get("step", BAND_TO_STEP[band])
    mode_meta = meta[res_mode]

    # (a) The next step, with its own animated picture
    st.html(outcome_html(step, t("out_eyebrow"), t(f"out_{step}_title"), t(f"out_{step}_msg"),
                         t(f"out_{step}_when"), t(f"out_{step}_alt")))

    # (b) Save it to a profile's history, and compare with last time
    ap.save_and_compare_card(result, PAGES)

    # (c) What stood out in their answers, in plain words
    with card("noticed"):
        st.markdown(f"### {t('noticed_title')}")
        noticed = noticed_lines(result.get("signs", {}))
        st.html(noticed_html(noticed[:8], t("noticed_none")))
        if len(noticed) > 8:
            st.caption(t("noticed_more", n=len(noticed) - 8))
        st.markdown(t("other_causes") + "\n\n" + t("see_doctor"))

    # (d) Gemini tips, written in the language on screen
    with card("tips"):
        st.markdown(f"### {t('tips_title')}")
        st.caption(t("tips_caption"))
        tips = st.session_state.get("recommendations")
        if not tips or tips.get("lang") != current():
            if st.button(t("tips_btn"), type="primary", width="stretch"):
                with st.spinner(t("tips_spinner")):
                    ok, text = ask_gemini(result)
                st.session_state.recommendations = {"lang": current(), "ok": ok, "text": text}
                st.rerun()
        else:
            (st.markdown if tips["ok"] else st.error)(tips["text"])

    # (e) The science, tucked away so nobody panics at a number
    with card("how"):
        with st.expander(t("how_expander")):
            rate = meta.get("band_rates", {}).get(res_mode, {}).get(band)
            rate_text = t("how_rate", pct=f"{rate:.0%}") if rate is not None else ""
            st.markdown(t("how_body", n=f"{meta['n_training_rows']:,}", score=f"{probability:.2f}",
                          title=t(f"out_{step}_title"), rate=rate_text))
            top = pd.Series(mode_meta["top_factors"]).head(8)
            colours = theme_colours(st.session_state.theme)
            chart = pd.DataFrame({t("chart_factor"): [t(f"feat_{f}") for f in top.index],
                                  t("chart_weight"): top.values})
            bars = alt.Chart(chart).mark_bar(color=colours["leaf"], cornerRadiusEnd=6, height=18).encode(
                x=alt.X(t("chart_weight"), scale=alt.Scale(domain=[0, float(top.max()) * 1.1]), title=None,
                        axis=alt.Axis(labels=False, ticks=False, grid=False, domain=False)),
                y=alt.Y(t("chart_factor"), sort="-x", title=None,
                        axis=alt.Axis(labelLimit=260, labelFontSize=14, labelColor=colours["ink"],
                                      ticks=False, domain=False)),
                tooltip=[t("chart_factor"), alt.Tooltip(t("chart_weight"), format=".3f")],
            ).properties(height=300, background=colours["chart_bg"]).configure_view(stroke=None)
            st.markdown(t("how_chart_title"))
            st.altair_chart(bars, width="stretch", theme=None)
            st.caption(t("how_chart_caption"))

    c1, c2 = st.columns(2)
    c1.button(t("btn_new_checkin"), on_click=restart_checkin, width="stretch")
    if c2.button(t("btn_play"), type="primary", width="stretch"):
        st.switch_page(PAGES["games"])
    st.html(f'<p class="footnote">{t("result_footnote")}</p>')


# ---------------------------------------------------------------------------
# 7. PAGE: BRAIN GAMES
# ---------------------------------------------------------------------------
def games_page():
    profile = ap.active_profile()
    days, celebrate, best = [], False, {}
    if profile:
        days, best = ap.profile_days(profile), ap.best_lines(profile)
        celebrate = st.session_state.pop("celebrate", None) == profile["id"]
    games.show_games(st.session_state.theme, profile, days, celebrate, ap.record_game, best)


# ---------------------------------------------------------------------------
# 8. PAGE: ABOUT
# ---------------------------------------------------------------------------
def about_page():
    st.html(f'<div class="step-head"><h1>{t("about_title")}</h1><p>{t("about_sub")}</p></div>')
    with card("about_data"):
        st.markdown(t("about_data", n=f"{meta['n_training_rows']:,}"))
    with card("about_acc"):
        st.markdown(t("about_acc") + "\n\n"
                    f"| {t('about_mode')} | {t('about_accuracy')} | AUC |\n|---|---|---|\n"
                    f"| {t('about_everyday')} | {meta['everyday']['accuracy']:.1%} | {meta['everyday']['auc']:.3f} |\n"
                    f"| {t('about_advanced')} | {meta['advanced']['accuracy']:.1%} | {meta['advanced']['auc']:.3f} |\n\n"
                    + t("about_baseline", pct=f"{meta['baseline_accuracy']:.1%}"))
    with card("about_limits"):
        st.markdown(t("about_limits") + "\n\n" + t("about_privacy") + "\n\n" + t("about_lang"))


# ---------------------------------------------------------------------------
# 9. NAVIGATION (the menu across the top) AND THE TOOLBAR
# ---------------------------------------------------------------------------
def account_page():
    ap.account_page(PAGES)


def progress_page():
    ap.progress_page(PAGES)


signed_in = ap.user() is not None
PAGES = {
    "home": st.Page(home_page, title=t("nav_home"), icon=":material/potted_plant:", url_path="home", default=True),
    "checkin": st.Page(checkin_page, title=t("nav_checkin"), icon=":material/assignment:", url_path="check-in"),
    "games": st.Page(games_page, title=t("nav_games"), icon=":material/extension:", url_path="games"),
    "progress": st.Page(progress_page, title=t("nav_progress"), icon=":material/monitoring:", url_path="progress"),
    "about": st.Page(about_page, title=t("nav_about"), icon=":material/info:", url_path="about"),
    "account": st.Page(account_page, title=t("nav_account") if signed_in else t("nav_signin"),
                       icon=":material/account_circle:", url_path="account"),
}
shown = ["home", "checkin", "games"] + (["progress"] if signed_in else []) + ["about", "account"]

# The name in the corner takes the theme's text colour (so it shows on the dark Night theme too)
logo = LOGO_SVG.replace('font-size="22" fill="#1F4A40"', f'font-size="22" fill="{theme_colours(st.session_state.theme)["ink"]}"')
st.logo("data:image/svg+xml;utf8," + urllib.parse.quote(logo), size="large")
page = st.navigation([PAGES[k] for k in shown], position="top")
ap.toolbar(PAGES, THEMES)
page.run()
web.flush()
