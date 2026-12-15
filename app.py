# DementiaSense - Day 2 Streamlit app
# Run it with:   streamlit run app.py

import json
import os

import altair as alt
import joblib
import pandas as pd
import sklearn
import streamlit as st

import games

# The Gemini model we call. Free-tier model names change over time - if you get a
# "model not found" error, check https://ai.google.dev/gemini-api/docs/models
GEMINI_MODEL = "gemini-3.1-flash-lite"

st.set_page_config(page_title="DementiaSense", page_icon="🧠", layout="centered")

# Slightly bigger text - a lot of our users are older adults
st.markdown("""
<style>
.stApp p, .stApp li, .stApp label { font-size: 1.07rem; }
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# 1. LOAD THE 4 FILES FROM DAY 1
# ---------------------------------------------------------------------------
# @st.cache_resource means "load once, then reuse" - so the app doesn't reload
# the models every time someone clicks a button.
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
    st.error(f"Missing file: {e.filename}. Put all 4 files from Colab in the same folder as app.py.")
    st.stop()

# Warn if this computer has a different scikit-learn version than Colab did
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
# 2. FRIENDLY NAMES FOR THE RESULTS SCREEN
# ---------------------------------------------------------------------------
FRIENDLY = {
    "FunctionalAssessment": "Managing everyday tasks (checklist B)",
    "ADL": "Daily self-care (checklist A)",
    "MemoryComplaints": "Memory complaints",
    "BehavioralProblems": "Behaviour changes",
    "MMSE": "MMSE score",
    "SleepQuality": "Sleep quality",
    "DietQuality": "Diet quality",
    "PhysicalActivity": "Physical activity (hrs/week)",
    "AlcoholConsumption": "Alcohol (units/week)",
    "BMI": "BMI",
    "Age": "Age",
    "EducationLevel": "Education level",
    "CholesterolTriglycerides": "Triglycerides",
    "CholesterolHDL": "HDL cholesterol",
    "CholesterolLDL": "LDL cholesterol",
    "CholesterolTotal": "Total cholesterol",
    "SystolicBP": "Systolic blood pressure",
    "DiastolicBP": "Diastolic blood pressure",
}

# For these, a LOWER number is the more concerning direction
LOWER_IS_CONCERNING = {"FunctionalAssessment", "ADL", "MMSE", "SleepQuality", "DietQuality", "PhysicalActivity"}
# For these yes/no questions, "Yes" (1) is the more concerning direction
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

ANSWER_POINTS = {"Without help": 1.0, "With some help": 0.5, "Can't do it": 0.0}


def yes_no(label, key, help=None):
    """A Yes/No question that returns 1 for Yes and 0 for No (same as the dataset)."""
    return 1 if st.radio(label, ["No", "Yes"], horizontal=True, key=key, help=help) == "Yes" else 0


def checklist(items, key_prefix):
    """Shows a checklist and turns the answers into a 0-10 score."""
    score = 0.0
    for i, item in enumerate(items):
        answer = st.radio(item, list(ANSWER_POINTS), horizontal=True, key=f"{key_prefix}{i}")
        score += ANSWER_POINTS[answer]
    return score


def risk_band(probability):
    if probability < meta["low_cut"]:
        return "Low"
    if probability < meta["high_cut"]:
        return "Moderate"
    return "High"


# ---------------------------------------------------------------------------
# THE LLM STEP: ask Gemini for educational recommendations
# ---------------------------------------------------------------------------
# Your API key lives in .streamlit/secrets.toml (on your laptop) or in the
# "Secrets" box on Streamlit Cloud. It is NEVER written in this file.
def ask_gemini(result, language):
    # Hugging Face Spaces gives secrets as environment variables;
    # Streamlit Cloud / Colab / your laptop use .streamlit/secrets.toml
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        try:
            api_key = st.secrets["GEMINI_API_KEY"]
        except Exception:
            return False, ("No Gemini API key found. Add a secret called GEMINI_API_KEY "
                           "(see the setup steps).")

    a = result["answers"]
    yes = lambda k: "yes" if a.get(k) == 1 else "no"
    prompt = f"""You are writing for an educational brain-health app used by older adults and their families.
Write in {language}, in plain, warm, simple language. Keep it under 300 words.

The user's screening result:
- Risk level from our model: {result['band']} (model score {result['probability']:.2f} out of 1)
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

Do not recommend specific medicines or doses. Do not say the user has or will get dementia."""

    try:
        from google import genai
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(model=GEMINI_MODEL, contents=prompt)
        return True, response.text
    except Exception as e:
        message = str(e)
        # Everyone using the public link shares one free Gemini quota
        if "429" in message or "RESOURCE_EXHAUSTED" in message:
            return False, ("Lots of people are using the app right now, so the free AI quota is busy. "
                           "Please wait a minute and try again.")
        if "API key" in message or "401" in message or "403" in message:
            return False, "The app's AI key isn't working. Please tell the app's owner."
        return False, f"Gemini didn't respond: {message}"


# ---------------------------------------------------------------------------
# 3. THE PAGE
# ---------------------------------------------------------------------------
st.title("🧠 DementiaSense")
st.caption("Your brain health companion: an educational check-in, not a diagnosis.")

tab_check, tab_games, tab_about = st.tabs(["📝 Check-in", "🎮 Brain games", "ℹ️ About & limitations"])

with tab_check:
    # The mode switch sits OUTSIDE the form so the extra questions appear straight away
    advanced = st.toggle("Advanced mode: I have a recent check-up or doctor's report",
                         help="Adds MMSE score, blood pressure and cholesterol. Leave this off if you don't have them.")
    mode = "advanced" if advanced else "everyday"

    # A form means the app waits until you press the button, instead of
    # re-running after every single answer
    with st.form("questionnaire"):

        st.subheader("1. About you")
        lo, hi, med = rng("Age")
        age = st.slider("Age", int(lo), int(hi), int(med),
                        help=f"This model was trained on people aged {int(lo)}-{int(hi)}.")
        gender = 1 if st.radio("Sex", ["Male", "Female"], horizontal=True) == "Female" else 0
        education = ["None", "High school", "Bachelor's degree", "Higher than bachelor's"].index(
            st.selectbox("Highest education", ["None", "High school", "Bachelor's degree", "Higher than bachelor's"], index=1))
        c1, c2 = st.columns(2)
        height_cm = c1.number_input("Height (cm)", 120, 220, 165)
        weight_kg = c2.number_input("Weight (kg)", 30, 200, 65)
        lo, hi, _ = rng("BMI")
        bmi = min(max(weight_kg / (height_cm / 100) ** 2, lo), hi)  # keep inside the training range

        st.subheader("2. Lifestyle")
        smoking = yes_no("Do you smoke?", "smoking")
        lo, hi, med = rng("AlcoholConsumption")
        alcohol = st.slider("Alcohol per week (units)", int(lo), int(hi), 2,
                            help="1 unit is roughly a small glass of wine or half a bottle of beer.")
        lo, hi, med = rng("PhysicalActivity")
        activity = st.slider("Exercise per week (hours)", int(lo), int(hi), 3)
        lo, hi, med = rng("DietQuality")
        diet = st.slider("How healthy is your diet? (0 = very unhealthy, 10 = very healthy)", int(lo), int(hi), 5)
        lo, hi, med = rng("SleepQuality")
        sleep = st.slider("How well do you sleep? (4 = very poorly, 10 = very well)", int(lo), int(hi), 7)

        st.subheader("3. Medical history")
        family = yes_no("Has a parent or sibling had Alzheimer's?", "family")
        cardio = yes_no("Have you had heart disease?", "cardio")
        diabetes = yes_no("Do you have diabetes?", "diabetes")
        depression = yes_no("Have you been diagnosed with depression?", "depression")
        head = yes_no("Have you ever had a serious head injury?", "head")
        hypertension = yes_no("Have you been told you have high blood pressure?", "hypertension")

        st.subheader("4. Memory and thinking")
        st.caption("If you're filling this in for a family member, answer for them.")
        memory = yes_no("Have you, or people close to you, noticed memory problems?", "memory")
        forgetful = yes_no("Do you often forget recent conversations or events?", "forgetful")
        confusion = yes_no("Do you get confused more often than you used to?", "confusion")
        disoriented = yes_no("Have you got lost in a familiar place?", "disoriented")
        personality = yes_no("Has your personality or mood changed noticeably?", "personality")
        tasks = yes_no("Do familiar tasks feel harder to finish than before?", "tasks")
        behaviour = yes_no("Has a family member noticed unusual behaviour (e.g. agitation, wandering)?", "behaviour")

        st.subheader("5. Daily activities")
        st.caption("Can you do each of these without help?")
        with st.expander("Checklist A: daily self-care", expanded=True):
            adl = checklist(CHECKLIST_A, "a")
        with st.expander("Checklist B: managing everyday tasks", expanded=True):
            functional = checklist(CHECKLIST_B, "b")

        answers = {
            "Age": age, "Gender": gender, "EducationLevel": education, "BMI": round(bmi, 1),
            "Smoking": smoking, "AlcoholConsumption": alcohol, "PhysicalActivity": activity,
            "DietQuality": diet, "SleepQuality": sleep, "FamilyHistoryAlzheimers": family,
            "CardiovascularDisease": cardio, "Diabetes": diabetes, "Depression": depression,
            "HeadInjury": head, "Hypertension": hypertension, "FunctionalAssessment": functional,
            "MemoryComplaints": memory, "BehavioralProblems": behaviour, "ADL": adl,
            "Confusion": confusion, "Disorientation": disoriented, "PersonalityChanges": personality,
            "DifficultyCompletingTasks": tasks, "Forgetfulness": forgetful,
        }

        if advanced:
            st.subheader("6. From your check-up report")
            lo, hi, _ = rng("MMSE")
            answers["MMSE"] = st.slider("MMSE score (from your doctor)", int(lo), int(hi), 28,
                                        help="The Mini-Mental State Examination, scored 0-30. Only a clinician can give this test.")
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
                answers[feat] = col.number_input(label, int(lo), int(hi), default)

        submitted = st.form_submit_button("Check my result", type="primary", width="stretch")

    # -----------------------------------------------------------------------
    # 4. MAKE THE PREDICTION
    # -----------------------------------------------------------------------
    if submitted:
        features = meta[mode]["features"]          # the exact column order from Colab
        row = pd.DataFrame([answers])[features]    # reorder our answers to match
        model = advanced_model if mode == "advanced" else everyday_model
        probability = float(model.predict_proba(row)[0, 1])
        # Save the result so it stays on screen when other buttons are clicked
        st.session_state["result"] = {"mode": mode, "probability": probability,
                                      "band": risk_band(probability), "answers": answers}
        st.session_state.pop("recommendations", None)

    # -----------------------------------------------------------------------
    # 5. SHOW THE RESULTS
    # -----------------------------------------------------------------------
    result = st.session_state.get("result")
    if result:
        band, probability, res_mode = result["band"], result["probability"], result["mode"]
        mode_meta = meta[res_mode]
        st.divider()
        st.header("Your result")

        # (a) Prediction
        box = {"Low": st.success, "Moderate": st.warning, "High": st.error}[band]
        box(f"### Risk level: {band}\nModel score: **{probability:.2f}** out of 1.00 ({res_mode.title()} mode)")

        rate = meta.get("band_rates", {}).get(res_mode, {}).get(band)
        if rate is not None:
            st.write(f"In our test data, **{rate:.0%}** of people whose answers landed in the "
                     f"**{band}** band had an Alzheimer's diagnosis.")
        st.caption("The model score is not your personal chance of getting dementia. It shows how closely "
                   "your answers match people in the training data who already had a diagnosis.")

        # (b) Plain-English interpretation
        st.subheader("What this means")
        meaning = {
            "Low": "Your answers look most like people in the dataset who did **not** have Alzheimer's. "
                   "That's reassuring, but it **does not rule out** dementia or any other condition.",
            "Moderate": "Your answers share some features with people in the dataset who had Alzheimer's. "
                        "That's worth paying attention to, but it's not a diagnosis.",
            "High": "Your answers look a lot like people in the dataset who had Alzheimer's. "
                    "That's **not a diagnosis**, but it's a good reason to talk to a doctor soon.",
        }
        st.markdown(meaning[band])
        st.markdown(
            "**What it doesn't mean:** this tool can't diagnose dementia or tell you what will happen in the future. "
            "Memory and thinking problems can also come from treatable causes like thyroid problems, low vitamin B12, "
            "depression, poor sleep or medication side effects. Only a doctor can check for these.\n\n"
            "**See a doctor** if memory or thinking problems are new, getting worse, or affecting daily life, "
            "whatever your result says here."
        )

        # (c) Contributing factors
        st.subheader("What the model paid most attention to")
        top = pd.Series(mode_meta["top_factors"]).head(8)
        chart = pd.DataFrame({"Factor": [FRIENDLY.get(f, f) for f in top.index], "Weight": top.values})
        bars = alt.Chart(chart).mark_bar(color="#3b6fd8").encode(
            x=alt.X("Weight", scale=alt.Scale(domain=[0, float(top.max()) * 1.1]), title="Weight"),
            y=alt.Y("Factor", sort="-x", title=None, axis=alt.Axis(labelLimit=300)),
            tooltip=["Factor", alt.Tooltip("Weight", format=".3f")],
        ).properties(height=280)
        st.altair_chart(bars, width="stretch")
        st.caption("These are the factors the model relied on most across everyone in the data. "
                   "They show patterns, not causes, and they aren't a personal medical explanation.")

        rows = []
        for feat in list(top.index)[:5]:
            yours = result["answers"].get(feat)
            if yours is None:
                continue
            typical = ranges[feat]["median"]
            if feat in YES_IS_CONCERNING:
                flag = "⚠️ Worth discussing" if yours == 1 else "✓"
                yours_txt, typical_txt = ("Yes" if yours == 1 else "No"), "-"
            else:
                worse = yours < typical if feat in LOWER_IS_CONCERNING else yours > typical
                flag = "⚠️ Less favourable than typical" if worse else "✓"
                yours_txt, typical_txt = f"{yours:g}", f"{typical:g}"
            rows.append({"Factor": FRIENDLY.get(feat, feat), "Your answer": yours_txt,
                         "Typical in data": typical_txt, "": flag})
        st.write("**Your answers on the top factors**")
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")

        # (d) Gemini educational recommendations
        st.subheader("Educational recommendations")
        st.caption("Clicking the button sends your answers (not your name) to Google's Gemini AI to write general tips.")
        language = st.radio("Language", ["English", "Bahasa Indonesia"], horizontal=True)
        if st.button("Generate Educational Recommendations", width="stretch"):
            with st.spinner("Writing your recommendations..."):
                st.session_state["recommendations"] = ask_gemini(result, language)
        if "recommendations" in st.session_state:
            ok, text = st.session_state["recommendations"]
            if ok:
                st.markdown(text)
            else:
                st.error(text)

        # (e) Short safety note (the full version is in the About tab)
        st.info("This is an educational tool, not a medical device. A Low result does not rule out disease. "
                "See the **About & limitations** tab for details.")

with tab_games:
    games.show_games()

with tab_about:
    st.header("About DementiaSense")
    st.markdown(f"""
**What the model was trained on**
- The [Kaggle Alzheimer's Disease Dataset](https://www.kaggle.com/datasets/rabieelkharoua/alzheimers-disease-dataset):
  {meta['n_training_rows']:,} records of people aged 60-90.
- The target is **Diagnosis**: whether a person **already had** Alzheimer's when the data was recorded.
  So the model compares you to people who were already diagnosed. It doesn't predict the future.
- This dataset doesn't behave like real patient data. For example, age has almost no link to diagnosis
  in it, but in real life age is the biggest risk factor. Treat it as a teaching dataset.

**How accurate is it?** (on test data the model never saw)

| Mode | Accuracy | AUC |
|---|---|---|
| Everyday | {meta['everyday']['accuracy']:.1%} | {meta['everyday']['auc']:.3f} |
| Advanced | {meta['advanced']['accuracy']:.1%} | {meta['advanced']['auc']:.3f} |

A model that always answered "No" would get {meta['baseline_accuracy']:.1%}.

**Limitations**
- **Not clinically validated.** No doctor or hospital has tested this tool.
- **A Low result does not rule out disease.**
- The daily-activities checklists turn your answers into a 0-10 score. That's our own approximation
  of the scores in the dataset, not a validated clinical test.
- Ethnicity was removed on purpose, so the model can't treat people differently because of it.
- Lifestyle factors (exercise, sleep, diet) had almost no effect in this dataset. The lifestyle
  tips come from published research through the AI recommendations, not from the model.

**Your privacy:** your answers aren't saved. They disappear when you close the page. They're only sent
outside this app if you click "Generate Educational Recommendations".
""")
