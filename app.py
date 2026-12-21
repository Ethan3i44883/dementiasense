# DementiaSense - your brain health companion
# Run it with:   streamlit run app.py

import json
import os
import urllib.parse

import altair as alt
import joblib
import pandas as pd
import sklearn
import streamlit as st

import games
from style import (FAMILY_IMG, GARDEN_IMG, GLOBAL_CSS, LOGO_SVG, OUTCOMES, SHELF_IMG, noticed_html,
                   outcome_html, steps_html)

# The Gemini model we call. Free-tier model names change over time - if you get a
# "model not found" error, check https://ai.google.dev/gemini-api/docs/models
GEMINI_MODEL = "gemini-3.1-flash-lite"

st.set_page_config(page_title="DementiaSense", page_icon="🌱", layout="centered",
                   initial_sidebar_state="collapsed")
st.html(GLOBAL_CSS)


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
# 2. WORDING AND LOOKUP TABLES
# ---------------------------------------------------------------------------
FRIENDLY = {
    "FunctionalAssessment": "Managing everyday tasks",
    "ADL": "Daily self-care",
    "MemoryComplaints": "Memory complaints",
    "BehavioralProblems": "Behaviour changes",
    "MMSE": "MMSE score",
    "SleepQuality": "Sleep quality",
    "DietQuality": "Diet quality",
    "PhysicalActivity": "Exercise (hrs/week)",
    "AlcoholConsumption": "Alcohol (units/week)",
    "BMI": "BMI",
    "Age": "Age",
    "EducationLevel": "Education level",
    "CholesterolTriglycerides": "Triglycerides",
    "CholesterolHDL": "HDL cholesterol",
    "CholesterolLDL": "LDL cholesterol",
    "CholesterolTotal": "Total cholesterol",
    "SystolicBP": "Blood pressure (top)",
    "DiastolicBP": "Blood pressure (bottom)",
}

LOWER_IS_CONCERNING = {"FunctionalAssessment", "ADL", "MMSE", "SleepQuality", "DietQuality", "PhysicalActivity"}
YES_IS_CONCERNING = {"MemoryComplaints", "BehavioralProblems", "Confusion", "Disorientation",
                     "PersonalityChanges", "DifficultyCompletingTasks", "Forgetfulness"}

# Checklist A -> becomes the ADL score (0-10)
CHECKLIST_A = ["Bathing or showering", "Getting dressed", "Eating", "Using the toilet",
               "Getting in and out of bed or a chair", "Walking around the home",
               "Brushing teeth and grooming", "Controlling bladder and bowels",
               "Taking medicines correctly", "Making a simple drink or snack"]

# Checklist B -> becomes the FunctionalAssessment score (0-10)
CHECKLIST_B = ["Managing money and paying bills", "Shopping for groceries", "Cooking a full meal",
               "Using the phone", "Doing housework", "Travelling alone (transport or driving)",
               "Keeping track of appointments", "Following a conversation or TV show",
               "Using household appliances", "Keeping track of the date"]

ANSWER_POINTS = {"On my own": 1.0, "With some help": 0.5, "Can't do it": 0.0}
EDUCATION = ["None", "High school", "Bachelor's degree", "Higher than bachelor's"]

# The model's three bands become a next step instead of a risk label
BAND_TO_STEP = {"Low": "keep", "Moderate": "watch", "High": "doctor"}

# Plain-English lines for "What we noticed"
NOTICE_YES = {
    "MemoryComplaints": "You, or people close to you, have noticed memory problems",
    "Forgetfulness": "Often forgetting recent conversations or events",
    "Confusion": "Getting confused more often than before",
    "Disorientation": "Getting lost in a familiar place",
    "PersonalityChanges": "Noticeable changes in personality or mood",
    "DifficultyCompletingTasks": "Familiar tasks feel harder to finish",
    "BehavioralProblems": "Family have noticed unusual behaviour",
    "FamilyHistoryAlzheimers": "A parent or sibling has had Alzheimer's",
}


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
def store():
    return st.session_state.setdefault("answers_store", {})


def sync_widgets():
    """Copy every question's current value (keys start with w_) into the store."""
    s = store()
    for key, value in st.session_state.items():
        if isinstance(key, str) and key.startswith("w_"):
            s[key[2:]] = value


def ask_choice(label, key, options, default, help=None):
    s = store()
    value = st.radio(label, options, index=options.index(s.get(key, default)),
                     key=f"w_{key}", horizontal=True, help=help)
    s[key] = value
    return value


def ask_yes_no(label, key, help=None):
    return ask_choice(label, key, ["No", "Yes"], "No", help)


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


# ---------------------------------------------------------------------------
# 4. THE LLM STEP: ask Gemini for educational recommendations
# ---------------------------------------------------------------------------
# The API key lives in Streamlit Cloud's "Secrets" box (or an environment variable).
# It is NEVER written in this file.
def ask_gemini(result, language):
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        try:
            api_key = st.secrets["GEMINI_API_KEY"]
        except Exception:
            return False, ("No Gemini API key found. Add a secret called GEMINI_API_KEY "
                           "in the app's settings.")

    a = result["answers"]
    yes = lambda k: "yes" if a.get(k) == 1 else "no"
    prompt = f"""You are writing for an educational brain-health app used by older adults and their families.
Write in {language}, in plain, warm, simple language. Keep it under 300 words.

The user's screening result:
- Suggested next step from our model: "{OUTCOMES[result.get('step', 'keep')]['title']}"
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

Write exactly these four sections, using these headings:
### Your risk factors
A short explanation of which of the user's answers relate to known dementia risk factors.
### Three things to try
Three general, evidence-based suggestions for the factors they can change. Base them on widely accepted
research (for example the Lancet Commission on dementia prevention). Do not invent statistics.
### When to talk to a doctor
A short explanation of when someone should discuss memory or thinking concerns with a healthcare professional.
Mention that treatable conditions (like thyroid problems, low vitamin B12 or depression) can also cause memory problems.
### Please note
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
            return False, ("Lots of people are using the app right now, so the free AI quota is busy. "
                           "Wait a minute and try again.")
        if "API key" in message or "401" in message or "403" in message:
            return False, "The app's AI key isn't working. Tell the app's owner."
        return False, f"Gemini didn't respond: {message}"


# ---------------------------------------------------------------------------
# 5. SMALL HELPERS FOR THE LOOK
# ---------------------------------------------------------------------------
def scroll_to_top():
    """After moving to a new step, jump back to the top of the page."""
    # The counter makes each script different, so the browser runs it every time
    n = st.session_state["scroll_count"] = st.session_state.get("scroll_count", 0) + 1
    st.html(f"<script>/* {n} */ [0, 150, 450].forEach(t => setTimeout(() => {{"
            "document.querySelector('[data-testid=\"stMain\"]')?.scrollTo({top: 0}); window.scrollTo(0, 0);"
            "}, t));</script>", unsafe_allow_javascript=True)


def card(key):
    """A white rounded card. Anything written inside `with card(...)` goes in it."""
    return st.container(key=f"card_{key}")


# ---------------------------------------------------------------------------
# 6. PAGE: HOME
# ---------------------------------------------------------------------------
def home_page():
    hero = st.container(key="hero")
    left, right = hero.columns([1.15, 1], vertical_alignment="center", gap="large")
    with left:
        st.html("""
<div class="hero">
  <h1>Tend your mind like a garden.</h1>
  <p class="hero-lede">A five-minute check-in on memory, daily life and habits. See how your answers
  compare with a research dataset, then get a clear next step and simple ideas to try at home.</p>
</div>""")
        b1, b2 = st.container(key="hero_btns").columns(2)
        if b1.button("Start my check-in", type="primary", width="stretch"):
            st.switch_page(PAGES["checkin"])
        if b2.button("Play a brain game", width="stretch"):
            st.switch_page(PAGES["games"])
        st.html('<p class="hero-note">Free, no sign-up, and your answers aren\'t saved.</p>')
    with right:
        st.html(GARDEN_IMG)

    st.html(f"""
<section class="how">
  <h2>How it works</h2>
  <ol class="how-steps">
    <li><span class="how-num">1</span><div><h3>Answer a few questions</h3>
      <p>About you, your habits and how everyday tasks are going. It takes about five minutes.</p></div></li>
    <li><span class="how-num">2</span><div><h3>See your next step</h3>
      <p>Keep it up, keep an eye on it, or have a chat with a doctor.</p></div></li>
    <li><span class="how-num">3</span><div><h3>Get ideas to try</h3>
      <p>Tips based on well-known research, plus daily brain games that grow your garden.</p></div></li>
  </ol>
</section>
""")

    # The streak garden: a reason to come back every day
    with st.container(key="card_promo"):
        art, words = st.columns([1, 1.15], vertical_alignment="center", gap="large")
        with art:
            st.html(SHELF_IMG)
        with words:
            st.html('<div class="promo"><h2>Grow a garden, one day at a time</h2>'
                    '<p>Play any brain game once a day to water your garden. Keep it up and new plants grow, '
                    'from a little seedling to a lemon tree. Miss a day and nothing wilts.</p></div>')
            games.garden_badge()
            if st.button("Start growing", type="primary"):
                st.switch_page(PAGES["games"])

    st.html(f"""
<section class="family">
  {FAMILY_IMG}
  <div>
    <h3>Filling this in for a parent or grandparent?</h3>
    <p>Answer for them. Changes in memory and daily life are often easier for someone close to notice.</p>
  </div>
</section>
<p class="footnote">DementiaSense is for learning, not diagnosis. If memory problems are new or getting
worse, talk to a doctor.</p>
""")


# ---------------------------------------------------------------------------
# 7. PAGE: CHECK-IN (one section per screen, then the result)
# ---------------------------------------------------------------------------
STEP_TITLES = {
    "about": "About you",
    "habits": "Your habits",
    "health": "Health history",
    "memory": "Memory and thinking",
    "daily": "Daily activities",
    "report": "Check-up report",
}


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
    noticed = [text for key, text in NOTICE_YES.items() if answers.get(key) == 1]
    for prefix, items, area in (("a", CHECKLIST_A, "looking after yourself"),
                                ("b", CHECKLIST_B, "managing everyday tasks")):
        needs_help = [item for i, item in enumerate(items) if s.get(f"{prefix}{i}", "On my own") != "On my own"]
        if len(needs_help) > 3:
            # Many items: one summary line instead of a long list
            examples = ", ".join(x.lower() for x in needs_help[:3])
            noticed.append(f"Needs help with {len(needs_help)} of 10 tasks for {area}, like {examples}")
        else:
            noticed += [f"Needs help with {x.lower()}" for x in needs_help]
    band = risk_band(probability)
    st.session_state.result = {"mode": mode, "probability": probability, "band": band,
                               "step": BAND_TO_STEP[band], "answers": answers, "noticed": noticed}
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
        with card("mode"):
            s = store()
            advanced = st.toggle("I have a recent check-up or doctor's report",
                                 value=s.get("advanced", False), key="w_advanced",
                                 help="Adds your MMSE score, blood pressure and cholesterol for a more "
                                      "accurate result. Leave it off if you don't have them.")
            s["advanced"] = advanced
            st.caption("Optional. Turn this on to add a few numbers from your report at the end.")
        with card("about"):
            lo, hi, med = rng("Age")
            ask_slider("Age", "age", int(lo), int(hi), int(med),
                       help=f"This tool was built from data on people aged {int(lo)} to {int(hi)}.")
            ask_choice("Sex", "sex", ["Male", "Female"], "Male")
            s = store()
            education = st.selectbox("Highest education", EDUCATION,
                                     index=EDUCATION.index(s.get("education", "High school")),
                                     key="w_education")
            s["education"] = education
            c1, c2 = st.columns(2)
            ask_number(c1, "Height (cm)", "height", 120, 220, 165)
            ask_number(c2, "Weight (kg)", "weight", 30, 200, 65)

    elif step == "habits":
        with card("habits"):
            ask_yes_no("Do you smoke?", "smoking")
            lo, hi, _ = rng("AlcoholConsumption")
            ask_slider("Alcohol per week (units)", "alcohol", int(lo), int(hi), 2,
                       help="One unit is roughly a small glass of wine or half a bottle of beer.")
            lo, hi, _ = rng("PhysicalActivity")
            ask_slider("Exercise per week (hours)", "activity", int(lo), int(hi), 3)
            lo, hi, _ = rng("DietQuality")
            ask_slider("How healthy is your diet? (0 = very unhealthy, 10 = very healthy)",
                       "diet", int(lo), int(hi), 5)
            lo, hi, _ = rng("SleepQuality")
            ask_slider("How well do you sleep? (4 = very poorly, 10 = very well)",
                       "sleep", int(lo), int(hi), 7)

    elif step == "health":
        with card("health"):
            ask_yes_no("Has a parent or sibling had Alzheimer's?", "family")
            ask_yes_no("Have you had heart disease?", "cardio")
            ask_yes_no("Do you have diabetes?", "diabetes")
            ask_yes_no("Have you been diagnosed with depression?", "depression")
            ask_yes_no("Have you ever had a serious head injury?", "head")
            ask_yes_no("Have you been told you have high blood pressure?", "hypertension")

    elif step == "memory":
        with card("memory"):
            ask_yes_no("Have you, or people close to you, noticed memory problems?", "memory")
            ask_yes_no("Do you often forget recent conversations or events?", "forgetful")
            ask_yes_no("Do you get confused more often than you used to?", "confusion")
            ask_yes_no("Have you got lost in a familiar place?", "disoriented")
            ask_yes_no("Has your personality or mood changed noticeably?", "personality")
            ask_yes_no("Do familiar tasks feel harder to finish than before?", "tasks")
            ask_yes_no("Has a family member noticed unusual behaviour, like agitation or wandering?",
                       "behaviour")

    elif step == "daily":
        with card("daily_a"):
            st.markdown("#### Looking after yourself")
            for i, item in enumerate(CHECKLIST_A):
                ask_choice(item, f"a{i}", list(ANSWER_POINTS), "On my own")
        with card("daily_b"):
            st.markdown("#### Managing everyday tasks")
            for i, item in enumerate(CHECKLIST_B):
                ask_choice(item, f"b{i}", list(ANSWER_POINTS), "On my own")

    elif step == "report":
        with card("report"):
            lo, hi, _ = rng("MMSE")
            ask_slider("MMSE score (from your doctor)", "MMSE", int(lo), int(hi), 28,
                       help="The Mini-Mental State Examination, scored 0 to 30. Only a clinician can give this test.")
            c1, c2 = st.columns(2)
            for col, feat, label, default in [
                (c1, "SystolicBP", "Blood pressure: top number", 125),
                (c2, "DiastolicBP", "Blood pressure: bottom number", 80),
                (c1, "CholesterolTotal", "Total cholesterol (mg/dL)", 200),
                (c2, "CholesterolLDL", "LDL cholesterol (mg/dL)", 110),
                (c1, "CholesterolHDL", "HDL cholesterol (mg/dL)", 55),
                (c2, "CholesterolTriglycerides", "Triglycerides (mg/dL)", 150),
            ]:
                lo, hi, _ = rng(feat)
                ask_number(col, label, feat, int(lo), int(hi), default)


STEP_INTROS = {
    "about": "Let's start with the basics.",
    "habits": "Everyday habits that matter for brain health.",
    "health": "Conditions linked with brain health. Answer as best you can.",
    "memory": "Answering for a family member? Answer the way they are now.",
    "daily": "Can you do each of these on your own?",
    "report": "Copy these from your latest check-up report.",
}


def checkin_page():
    st.session_state.setdefault("step", 0)
    st.session_state.setdefault("view", "form")
    if st.session_state.pop("scroll", False):
        scroll_to_top()

    if st.session_state.view == "result" and "result" in st.session_state:
        result_view()
        return

    steps = step_list()
    st.session_state.step = min(st.session_state.step, len(steps) - 1)
    idx = st.session_state.step
    step = steps[idx]

    st.html(steps_html([STEP_TITLES[s] for s in steps], idx))
    st.html(f'<div class="step-head"><h1>{STEP_TITLES[step]}</h1>'
            f'<p>{STEP_INTROS[step]}</p></div>')

    show_step(step)

    back, _, nxt = st.columns([1, 0.6, 1.4])
    if idx > 0:
        back.button("Back", on_click=go_to_step, args=(-1,), width="stretch")
    if idx < len(steps) - 1:
        nxt.button("Next", type="primary", on_click=go_to_step, args=(1,), width="stretch")
    else:
        nxt.button("See my result", type="primary", on_click=finish_checkin, width="stretch")


def result_view():
    result = st.session_state.result
    band, probability, res_mode = result["band"], result["probability"], result["mode"]
    step = result.get("step", BAND_TO_STEP[band])
    mode_meta = meta[res_mode]

    # (a) The next step, with its own animated picture
    st.html(outcome_html(step))

    # (b) What stood out in their answers, in plain words
    with card("noticed"):
        st.markdown("### What we noticed")
        noticed = result.get("noticed", [])
        st.html(noticed_html(noticed[:8]))
        if len(noticed) > 8:
            st.caption(f"And {len(noticed) - 8} more from the daily-activities checklists.")
        st.markdown(
            "**Other things can affect memory too.** Thyroid problems, low vitamin B12, depression, "
            "poor sleep and medication side effects can all play a part, and many of them can be treated.\n\n"
            "**See a doctor** if memory or thinking problems are new, getting worse, or affecting daily "
            "life, whatever your next step says here."
        )

    # (c) Gemini tips
    with card("tips"):
        st.markdown("### Ideas to try")
        st.caption("This sends your answers (not your name) to Google's Gemini AI, which writes "
                   "general tips based on well-known research.")
        language = st.radio("Language", ["English", "Bahasa Indonesia"], horizontal=True, key="tips_lang")
        if st.button("Write my tips", type="primary", width="stretch"):
            with st.spinner("Writing your tips..."):
                st.session_state.recommendations = ask_gemini(result, language)
        if "recommendations" in st.session_state:
            ok, text = st.session_state.recommendations
            if ok:
                st.markdown(text)
            else:
                st.error(text)

    # (d) The science, tucked away so nobody panics at a number
    with card("how"):
        with st.expander("How this works"):
            rate = meta.get("band_rates", {}).get(res_mode, {}).get(band)
            rate_text = (f" In our test data, {rate:.0%} of people in this group had an Alzheimer's diagnosis."
                         if rate is not None else "")
            st.markdown(
                f"Your answers went through a machine-learning model trained on {meta['n_training_rows']:,} "
                "records from a public research dataset. It compares your answers with people who did and "
                "didn't already have Alzheimer's. **It isn't a diagnosis and it can't predict the future.**\n\n"
                f"The model gave your answers a score of **{probability:.2f}** out of 1. Scores are grouped "
                f"into three next steps, and yours fell in the group for "
                f"**{OUTCOMES[step]['title']}**.{rate_text}"
            )
            top = pd.Series(mode_meta["top_factors"]).head(8)
            chart = pd.DataFrame({"Factor": [FRIENDLY.get(f, f) for f in top.index], "Weight": top.values})
            bars = alt.Chart(chart).mark_bar(color="#2F7A63", cornerRadiusEnd=6, height=18).encode(
                x=alt.X("Weight", scale=alt.Scale(domain=[0, float(top.max()) * 1.1]), title=None,
                        axis=alt.Axis(labels=False, ticks=False, grid=False, domain=False)),
                y=alt.Y("Factor", sort="-x", title=None,
                        axis=alt.Axis(labelLimit=260, labelFontSize=14, labelColor="#1F4A40",
                                      ticks=False, domain=False)),
                tooltip=["Factor", alt.Tooltip("Weight", format=".3f")],
            ).properties(height=300, background="#FFFFFF").configure_view(stroke=None)
            st.markdown("**What the model looked at most**")
            st.altair_chart(bars, width="stretch", theme=None)
            st.caption("These are the factors the model relied on most across everyone in the data. "
                       "They show patterns, not causes.")

    c1, c2 = st.columns(2)
    c1.button("Start a new check-in", on_click=restart_checkin, width="stretch")
    if c2.button("Play a brain game", type="primary", width="stretch"):
        st.switch_page(PAGES["games"])
    st.html('<p class="footnote">An educational tool, not a medical device. See About for the full '
            'limitations.</p>')


# ---------------------------------------------------------------------------
# 8. PAGE: BRAIN GAMES
# ---------------------------------------------------------------------------
def games_page():
    games.show_games()


# ---------------------------------------------------------------------------
# 9. PAGE: ABOUT
# ---------------------------------------------------------------------------
def about_page():
    st.html('<div class="step-head"><h1>About DementiaSense</h1>'
            '<p>How it works, how accurate it is, and what it can\'t do.</p></div>')
    with card("about_data"):
        st.markdown(f"""
### What it was built from
- The [Kaggle Alzheimer's Disease Dataset](https://www.kaggle.com/datasets/rabieelkharoua/alzheimers-disease-dataset):
  {meta['n_training_rows']:,} records of people aged 60 to 90.
- The model learned from **Diagnosis**: whether a person **already had** Alzheimer's when the data was
  recorded. So it compares you with people who were already diagnosed. It doesn't predict the future.
- This dataset doesn't behave like real patient data. For example, age has almost no link to diagnosis
  in it, but in real life age is the biggest risk factor. Treat it as a teaching dataset.
""")
    with card("about_acc"):
        st.markdown(f"""
### How accurate it is
Tested on records the model never saw:

| Mode | Accuracy | AUC |
|---|---|---|
| Everyday | {meta['everyday']['accuracy']:.1%} | {meta['everyday']['auc']:.3f} |
| With check-up report | {meta['advanced']['accuracy']:.1%} | {meta['advanced']['auc']:.3f} |

A model that always answered "No" would get {meta['baseline_accuracy']:.1%}.
""")
    with card("about_limits"):
        st.markdown("""
### Limitations
- **Not clinically validated.** No doctor or hospital has tested this tool.
- **"Keep it up" doesn't rule out disease.** It only means your answers didn't match the early signs in this dataset.
- The daily-activities checklists turn your answers into a 0 to 10 score. That's our own approximation
  of the scores in the dataset, not a validated clinical test.
- Ethnicity was removed on purpose, so the model can't treat people differently because of it.
- Lifestyle factors like exercise, sleep and diet had almost no effect in this dataset. The lifestyle
  tips come from published research through the AI, not from the model.

### Your privacy
Your answers aren't saved. They disappear when you close the page. They're only sent outside this app
if you choose **Write my tips**.
""")


# ---------------------------------------------------------------------------
# 10. NAVIGATION (the menu across the top)
# ---------------------------------------------------------------------------
PAGES = {
    "home": st.Page(home_page, title="Home", icon=":material/potted_plant:", url_path="home", default=True),
    "checkin": st.Page(checkin_page, title="Check-in", icon=":material/assignment:", url_path="check-in"),
    "games": st.Page(games_page, title="Brain games", icon=":material/extension:", url_path="games"),
    "about": st.Page(about_page, title="About", icon=":material/info:", url_path="about"),
}

st.logo("data:image/svg+xml;utf8," + urllib.parse.quote(LOGO_SVG), size="large")
st.navigation(list(PAGES.values()), position="top").run()
