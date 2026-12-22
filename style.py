# The look of DementiaSense: colours, fonts, animations and illustrations.
# app.py imports these. You normally don't need to edit this file.
#
# Streamlit removes raw <svg> tags from st.html, so every drawing here is turned into a
# small picture (an <img>) with its animations built in.

import base64
from html import escape

GLOBAL_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Young+Serif&family=Atkinson+Hyperlegible+Next:wght@400;600;700&display=swap');

/* The colours come from the chosen theme (see THEMES further down), as --variables. */
:root { --serif: 'Young Serif', Georgia, serif; --bounce: cubic-bezier(.34, 1.56, .64, 1); }

/* ---------- living background ----------
   Two big layers of soft colour drift, turn and swell slowly so the colours keep blending.
   On top of them, leaves and petals drift down, fireflies wander and glow, and clouds float past
   (the .life layer). A faint grain makes it feel like paper instead of a screen. */
.stApp { background: var(--bg); }
.stApp::before, .stApp::after {
  content: ""; position: fixed; inset: -35%; z-index: 0; pointer-events: none;
}
.stApp::before {
  background:
    radial-gradient(26% 28% at 22% 28%, var(--b1), transparent 70%),
    radial-gradient(24% 26% at 78% 20%, var(--b2), transparent 70%),
    radial-gradient(28% 30% at 72% 78%, var(--b3), transparent 70%),
    radial-gradient(22% 24% at 26% 80%, var(--b4), transparent 70%);
  animation: blendA 30s ease-in-out infinite alternate;
}
.stApp::after {
  background:
    radial-gradient(20% 22% at 58% 42%, var(--b5), transparent 70%),
    radial-gradient(18% 20% at 38% 58%, var(--b6), transparent 70%),
    radial-gradient(16% 18% at 84% 56%, var(--b7), transparent 70%);
  animation: blendB 38s ease-in-out infinite alternate;
}
@keyframes blendA {
  0%   { transform: translate(0, 0) rotate(0deg) scale(1); }
  50%  { transform: translate(7%, -5%) rotate(14deg) scale(1.1); }
  100% { transform: translate(-6%, 6%) rotate(-10deg) scale(1.04); } }
@keyframes blendB {
  0%   { transform: translate(0, 0) rotate(0deg) scale(1.06); }
  50%  { transform: translate(-8%, 5%) rotate(-16deg) scale(1); }
  100% { transform: translate(6%, -7%) rotate(18deg) scale(1.12); } }

[data-testid="stAppViewContainer"], [data-testid="stMain"] { background: transparent; position: relative; z-index: 1; }

/* faint paper grain */
[data-testid="stMain"]::before {
  content: ""; position: fixed; inset: 0; z-index: -1; pointer-events: none; opacity: var(--grain);
  background-image: url("__GRAIN__");
}

/* the drifting leaves, fireflies and clouds sit behind everything on the page */
.st-key-life { position: fixed !important; inset: 0; z-index: -1; pointer-events: none; overflow: hidden; }
.st-key-scripts { display: none !important; }
.life { position: absolute; inset: 0; }
.life i { position: absolute; display: block; will-change: transform; }
.life .lf { top: -7vh; width: 15px; height: 23px; border-radius: 80% 0 80% 0; opacity: 0;
  background: linear-gradient(135deg, var(--lf1), var(--lf2));
  animation: leafFall var(--d) linear infinite; animation-delay: var(--dl); }
.life .lf.p { width: 13px; height: 13px; border-radius: 70% 0 70% 0; background: var(--pt); }
@keyframes leafFall {
  0%   { transform: translate(0, 0) rotate(0deg); opacity: 0; }
  6%   { opacity: .62; }
  25%  { transform: translate(var(--sx), 28vh) rotate(110deg); }
  50%  { transform: translate(calc(var(--sx) * -.7), 56vh) rotate(210deg); }
  75%  { transform: translate(var(--sx), 84vh) rotate(300deg); }
  94%  { opacity: .62; }
  100% { transform: translate(calc(var(--sx) * .2), 114vh) rotate(400deg); opacity: 0; } }
.life .ff { width: 7px; height: 7px; border-radius: 50%; background: var(--ff); opacity: .2;
  box-shadow: 0 0 12px 4px var(--ffg);
  animation: wander var(--d) ease-in-out infinite alternate, twinkle var(--t) ease-in-out infinite;
  animation-delay: var(--dl), var(--dl); }
@keyframes wander {
  0%   { transform: translate(0, 0); }
  35%  { transform: translate(var(--wx), var(--wy)); }
  70%  { transform: translate(calc(var(--wx) * -.6), calc(var(--wy) * 1.4)); }
  100% { transform: translate(calc(var(--wx) * .9), calc(var(--wy) * -.5)); } }
@keyframes twinkle { 0%, 100% { opacity: .12; } 50% { opacity: .95; } }
.life .cl { left: 0; width: 44vw; max-width: 560px; height: 150px; border-radius: 50%;
  background: radial-gradient(closest-side, var(--cl), transparent);
  animation: cloudDrift var(--d) linear infinite; animation-delay: var(--dl); }
@keyframes cloudDrift { from { transform: translateX(-60vw); } to { transform: translateX(160vw); } }
__LIFE_POSITIONS__

[data-testid="stHeader"] {
  background: var(--header); backdrop-filter: blur(14px) saturate(1.2);
  -webkit-backdrop-filter: blur(14px) saturate(1.2);
  border-bottom: 1px solid var(--line);
}
[data-testid="stDecoration"] { display: none; }
.stMainBlockContainer { max-width: 980px; padding-top: 5rem; padding-bottom: 4rem; }

/* ---------- type ---------- */
.stApp h1, .stApp h2, .stApp h3, .stApp h4 { font-family: var(--serif); color: var(--ink); font-weight: 400; letter-spacing: -.005em; }
.stApp p, .stApp li, .stApp label, .stApp td, .stApp th, .stApp summary { color: var(--ink); }
.stApp a { color: var(--leaf); }
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p { color: var(--muted) !important; opacity: 1; }
[data-testid="stMetricValue"], [data-testid="stMetricValue"] * { color: var(--ink); font-family: var(--serif); }
[data-testid="stMetricLabel"] p { color: var(--muted) !important; }

/* ---------- buttons: lift on hover, squish on press ---------- */
.stButton button, .stFormSubmitButton button, .stDownloadButton button, [data-testid="stPopover"] > div > button {
  border-radius: 999px; min-height: 3.1rem; padding: .55rem 1.5rem;
  font-weight: 700; font-size: 1.02rem;
  transition: background .15s, transform .25s var(--bounce), box-shadow .25s, border-color .15s;
}
.stButton button[kind="primary"], .stFormSubmitButton button[kind="primaryFormSubmit"] {
  background: var(--leaf); border-color: var(--leaf); color: var(--on-leaf);
  box-shadow: 0 6px 16px -8px var(--shadow); }
.stButton button[kind="primary"] *, .stFormSubmitButton button[kind="primaryFormSubmit"] * { color: var(--on-leaf) !important; }
.stButton button[kind="primary"]:hover, .stFormSubmitButton button[kind="primaryFormSubmit"]:hover {
  background: var(--leaf-dark); border-color: var(--leaf-dark);
  transform: translateY(-2px); box-shadow: 0 12px 22px -10px var(--shadow); }
.stButton button[kind="secondary"], .stFormSubmitButton button[kind="secondaryFormSubmit"], .stDownloadButton button,
[data-testid="stPopover"] > div > button {
  background: var(--solid); border: 1.5px solid var(--line); color: var(--ink); }
.stButton button[kind="secondary"] *, .stFormSubmitButton button[kind="secondaryFormSubmit"] *, .stDownloadButton button *,
[data-testid="stPopover"] > div > button * { color: var(--ink); }
.stButton button[kind="secondary"]:hover, .stDownloadButton button:hover, [data-testid="stPopover"] > div > button:hover {
  border-color: var(--leaf); transform: translateY(-2px); }
.stButton button:active { transform: scale(.96); transition-duration: .08s; }
.stButton button:focus-visible, .stFormSubmitButton button:focus-visible, [data-testid="stPopover"] button:focus-visible {
  outline: 3px solid var(--accent); outline-offset: 2px; }

/* ---------- Streamlit's own controls, in the theme's colours ---------- */
[data-testid="stSlider"] [role="slider"] { background-color: var(--leaf) !important; }
[data-testid="stSliderThumbValue"], [data-testid="stSliderThumbValue"] * { color: var(--leaf) !important; }
[data-testid="stSlider"] div[style*="gradient"] { filter: var(--track-filter); }
[data-testid="stCheckbox"][data-selected="true"] label > div:first-of-type {
  background-color: var(--leaf) !important; border-color: var(--leaf) !important; }
[data-testid="stButtonGroup"] button { background: var(--solid); border-color: var(--line); }
[data-testid="stButtonGroup"] button * { color: var(--ink); }
[data-testid="stButtonGroup"] button[data-selected="true"] {
  background: color-mix(in srgb, var(--leaf) 14%, var(--solid)) !important; border-color: var(--leaf) !important; }
[data-testid="stButtonGroup"] button[data-selected="true"] * { color: var(--leaf) !important; }
[data-testid="stTab"] p { color: var(--muted); }
[data-testid="stTab"][data-selected="true"] p { color: var(--leaf) !important; font-weight: 700; }
[data-testid="stTab"][data-selected="true"] div[data-rac]:not([data-testid]):empty { background-color: var(--leaf) !important; }
[data-testid="stExpander"] details { border-color: var(--line); background: transparent; }
[data-testid="stExpander"] summary:hover * { color: var(--leaf); }

/* ---------- cards rise in when a screen opens ---------- */
[class*="st-key-card_"] {
  background: var(--card); border: 1px solid var(--card-border); border-radius: 24px;
  padding: 1.6rem 1.8rem 1.4rem;
  box-shadow: inset 0 1px 0 var(--card-border), 0 22px 46px -30px var(--shadow);
  animation: rise .6s var(--bounce) both;
}
[class*="st-key-card_"] + [class*="st-key-card_"] { animation-delay: .08s; }
@keyframes rise { from { opacity: 0; transform: translateY(18px) scale(.985); } }
@media (max-width: 640px) { [class*="st-key-card_"] { padding: 1.2rem 1.1rem; border-radius: 20px; } }

/* ---------- answers as big tap-friendly pills that pop when chosen ---------- */
[data-testid="stRadioGroup"] { gap: .5rem; flex-wrap: wrap; }
[data-testid="stRadioOption"] {
  background: var(--solid); border: 1.5px solid var(--line); border-radius: 999px;
  padding: .5rem 1.15rem; margin: 0; min-height: 2.75rem; cursor: pointer;
  transition: background .15s, border-color .15s, transform .2s var(--bounce);
}
[data-testid="stRadioOption"]:hover { border-color: var(--leaf); transform: translateY(-1px); }
[data-testid="stRadioOption"] > div > div:first-child:not([data-testid]) { display: none; }
[data-testid="stRadioOption"][data-selected="true"] { background: var(--leaf); border-color: var(--leaf);
  animation: pop .35s var(--bounce); }
[data-testid="stRadioOption"][data-selected="true"] p { color: var(--on-leaf) !important; }
[data-testid="stRadioOption"]:has(input:focus-visible) { outline: 3px solid var(--accent); outline-offset: 2px; }
@keyframes pop { 0% { transform: scale(.9); } 100% { transform: scale(1); } }
.stRadio [data-testid="stWidgetLabel"] p, .stSlider [data-testid="stWidgetLabel"] p,
.stSelectbox [data-testid="stWidgetLabel"] p, .stNumberInput [data-testid="stWidgetLabel"] p {
  font-weight: 600; font-size: 1.02rem;
}
.stRadio { margin-bottom: .35rem; }

/* ---------- the toolbar (language, theme, account) ---------- */
.st-key-toolbar { margin: -.8rem 0 .6rem; gap: .5rem; }
.st-key-toolbar [data-testid="stPopover"] > div > button, .st-key-toolbar .stButton button {
  min-height: 2.5rem; padding: .3rem 1rem; font-size: .95rem; font-weight: 600; box-shadow: none; }
[data-testid="stPopoverBody"] { background: var(--solid); border: 1px solid var(--line); }
[data-testid="stPopoverBody"] [data-testid="stRadioGroup"] { flex-direction: column; flex-wrap: nowrap; }
[data-testid="stPopoverBody"] .stButton button { min-height: 2.6rem; }

/* ---------- home ---------- */
.hero h1 { font-size: clamp(2.2rem, 4.8vw, 3.3rem); line-height: 1.08; margin: 0 0 .7rem;
  animation: rise .7s var(--bounce) both; }
.hero-tagline { font-family: var(--serif); font-size: 1.3rem; line-height: 1.4; color: var(--leaf) !important;
  margin: 0 0 .8rem; animation: rise .7s .06s var(--bounce) both; }
.hero-lede { font-size: 1.12rem; line-height: 1.6; color: var(--muted) !important; max-width: 32rem; margin: 0 0 .4rem;
  animation: rise .7s .12s var(--bounce) both; }
.hero-note { color: var(--muted) !important; font-size: .95rem; margin: .2rem 0 0; }
.garden { width: 100%; max-width: 420px; display: block; margin: 0 auto; }

.how { margin-top: 2.5rem; }
.how h2 { font-size: 1.9rem; margin: 0 0 1.1rem; }
.how-steps { list-style: none; padding: 0 !important; margin: 0 !important; display: grid; grid-template-columns: repeat(3, 1fr); gap: 1.4rem; }
.how-steps li { margin: 0 !important; padding: 1.1rem 1.1rem 1.2rem !important; display: flex; gap: .9rem; align-items: flex-start;
  background: var(--card); border: 1px solid var(--card-border); border-radius: 20px;
  transition: transform .3s var(--bounce), box-shadow .3s; }
.how-steps li:hover { transform: translateY(-4px) rotate(-.4deg); box-shadow: 0 16px 30px -22px var(--shadow); }
.how-num { flex: none; width: 2.4rem; height: 2.4rem; border-radius: 50%; background: var(--accent);
  color: var(--on-accent); font-weight: 700; display: grid; place-items: center; font-size: 1.1rem;
  transition: transform .35s var(--bounce); }
.how-steps li:hover .how-num { transform: scale(1.15) rotate(-8deg); }
.how-steps h3 { font-size: 1.2rem; margin: .2rem 0 .35rem; }
.how-steps p { margin: 0; color: var(--muted) !important; line-height: 1.5; }
@media (max-width: 760px) { .how-steps { grid-template-columns: 1fr; } }

.family { display: flex; gap: 1.2rem; align-items: center; margin-top: 2.4rem; padding: 1.4rem 1.6rem;
  background: var(--family-bg); border: 1px solid var(--card-border); border-radius: 24px; }
.family img { width: 104px; flex: none; }
.family h3 { font-size: 1.25rem; margin: 0 0 .3rem; }
.family p { margin: 0; line-height: 1.5; }
@media (max-width: 640px) {
  .family { flex-direction: column; align-items: flex-start; gap: .6rem; padding: 1.2rem 1.3rem; }
  .family h3 { line-height: 1.3; }
  .garden { max-width: 230px; }
  .st-key-hero [data-testid="stHorizontalBlock"] { flex-direction: column-reverse; gap: 0; }
  .st-key-hero .st-key-hero_btns [data-testid="stHorizontalBlock"] { flex-direction: row; gap: .6rem; }
}
[class*="st-key-card_promo"] { margin-top: 2.4rem; }
.promo h2 { font-size: clamp(1.7rem, 3.6vw, 2.2rem); line-height: 1.15; margin: 0 0 .6rem; }
.promo p { margin: 0 0 1rem; line-height: 1.6; color: var(--muted) !important; font-size: 1.06rem; max-width: 32rem; }
.shelf-img { width: 100%; max-width: 400px; display: block; margin: 0 auto; }
.st-key-card_garden { padding: 1.2rem 1.4rem 1rem; }
@media (max-width: 640px) { .st-key-card_garden { padding: 1rem .9rem .8rem; } }
.ds-badge { display: inline-flex; align-items: center; gap: .6rem; padding: .4rem 1.1rem .4rem .45rem; border-radius: 999px;
  background: var(--solid); border: 1px solid var(--line); font-size: .95rem; line-height: 1.35; color: var(--ink); }
.ds-badge b { font-weight: 700; }
.ds-drop-wrap { width: 2rem; height: 2rem; border-radius: 50%; flex: none; display: grid; place-items: center;
  background: radial-gradient(circle at 35% 30%, #FFFFFF, #E3F1F7 60%, #C3DEEA); }
.ds-drop { width: .85rem; height: 1.05rem; display: block; }
.footnote { margin-top: 2rem; color: var(--muted) !important; font-size: .95rem; line-height: 1.5; max-width: 42rem; }

/* ---------- check-in: a plant grows as you answer ---------- */
.growbar { display: flex; align-items: center; gap: 1rem; margin: 0 0 1.4rem; }
.growbar img { width: 84px; height: 84px; flex: none; }
.tracker { list-style: none; display: flex; gap: .4rem; padding: 0 !important; margin: 0 !important; flex: 1; }
.tracker li { flex: 1; display: flex; flex-direction: column; gap: .45rem; font-size: .88rem; color: var(--muted); margin: 0 !important; }
.tracker .bar { height: 8px; border-radius: 999px; background: var(--mist); overflow: hidden; }
.tracker .bar i { display: block; height: 100%; width: 0; border-radius: 999px; }
.tracker .done .bar i { width: 100%; background: var(--leaf); }
.tracker .now .bar i { width: 100%; background: var(--accent); animation: fill .7s var(--bounce) both; }
.tracker .now { color: var(--ink); font-weight: 700; }
@keyframes fill { from { width: 0; } }
@media (max-width: 640px) { .tracker li span { display: none; } .tracker li.now span { display: inline; } }
.step-head h1 { font-size: clamp(2rem, 4.5vw, 2.7rem); margin: 0 0 .3rem; animation: rise .5s var(--bounce) both; }
.step-head p { color: var(--muted) !important; font-size: 1.1rem; margin: 0 0 1.2rem; }

/* ---------- result: the next-step card ---------- */
.outcome { display: grid; grid-template-columns: 220px 1fr; gap: 1.6rem; align-items: center;
  border-radius: 28px; padding: 1.8rem 2rem; border: 1px solid var(--card-border);
  box-shadow: 0 18px 40px -28px var(--shadow); animation: rise .7s var(--bounce) both; }
.outcome img { width: 100%; display: block; }
.outcome .eyebrow { margin: 0 0 .25rem; color: var(--muted) !important; font-size: 1rem; }
.outcome h1 { font-size: clamp(2rem, 4.6vw, 2.6rem); line-height: 1.1; margin: 0 0 .7rem; }
.outcome p { line-height: 1.55; margin: 0 0 .9rem; font-size: 1.08rem; }
.outcome .when { display: inline-flex; align-items: center; gap: .5rem; background: var(--solid);
  border: 1px solid var(--line); border-radius: 999px; padding: .55rem 1rem; font-weight: 700; font-size: 1rem; }
.outcome .when b { width: .7rem; height: .7rem; border-radius: 50%; background: currentColor; display: inline-block;
  animation: pulse 2.4s ease-in-out infinite; }
@keyframes pulse { 0%, 100% { opacity: 1; transform: scale(1); } 50% { opacity: .45; transform: scale(.7); } }
.outcome.keep   { background: linear-gradient(135deg, var(--card) 40%, var(--keep-bg)); }
.outcome.watch  { background: linear-gradient(135deg, var(--card) 40%, var(--watch-bg)); }
.outcome.doctor { background: linear-gradient(135deg, var(--card) 40%, var(--doctor-bg)); }
.outcome.keep h1, .outcome.keep .when { color: var(--keep); }
.outcome.watch h1, .outcome.watch .when { color: var(--watch); }
.outcome.doctor h1, .outcome.doctor .when { color: var(--doctor); }
@media (max-width: 700px) { .outcome { grid-template-columns: 1fr; padding: 1.4rem; text-align: center; }
  .outcome img { max-width: 200px; margin: 0 auto; } }

.noticed { list-style: none; padding: 0 !important; margin: .2rem 0 0 !important; display: flex; flex-direction: column; gap: .6rem; }
.noticed li { margin: 0 !important; display: flex; gap: .75rem; align-items: flex-start; padding: .75rem .9rem;
  background: var(--mist); border-radius: 14px; line-height: 1.45;
  animation: rise .45s var(--bounce) both; }
.noticed li:nth-child(2) { animation-delay: .06s; } .noticed li:nth-child(3) { animation-delay: .12s; }
.noticed li:nth-child(4) { animation-delay: .18s; } .noticed li:nth-child(5) { animation-delay: .24s; }
.noticed li:nth-child(n+6) { animation-delay: .3s; }
.noticed li::before { content: ""; flex: none; width: .65rem; height: .65rem; margin-top: .42rem; border-radius: 50%; background: var(--accent); }
.noticed-none { background: var(--mist); border-radius: 14px; padding: .9rem 1rem; margin: .2rem 0 0; }
.compare { background: var(--mist); border-radius: 14px; padding: .9rem 1rem; margin: .6rem 0 0; line-height: 1.5; }
.compare p { margin: .2rem 0; }

/* ---------- games ---------- */
.st-key-mm_grid button { min-height: 4.6rem; font-size: 2rem; border-radius: 18px; }
.st-key-mm_grid button:hover { transform: translateY(-3px) rotate(-2deg); }
[data-testid="stButtonGroup"] button { transition: transform .25s var(--bounce); }
[data-testid="stButtonGroup"] button:hover { transform: translateY(-2px); }
.best-line { color: var(--muted) !important; margin: .2rem 0 0; }
.stButton button[kind="tertiary"] { min-height: 2rem; padding: .15rem .6rem; font-size: .92rem; font-weight: 600;
  color: var(--muted); background: transparent; border: 0; box-shadow: none; }
.stButton button[kind="tertiary"]:hover { color: var(--leaf); transform: none; }

/* ---------- account and progress ---------- */
.profile-row { display: flex; align-items: center; gap: .8rem; }
.avatar { width: 2.6rem; height: 2.6rem; border-radius: 50%; flex: none; display: grid; place-items: center;
  background: var(--accent); color: var(--on-accent); font-weight: 700; font-size: 1.1rem; }
.profile-row h4 { margin: 0; font-size: 1.15rem; }
.profile-row p { margin: 0; color: var(--muted) !important; font-size: .95rem; }
.pill-note { display: inline-block; padding: .2rem .7rem; border-radius: 999px; background: var(--mist);
  color: var(--ink); font-size: .85rem; font-weight: 700; }
.history-row { display: flex; gap: 1rem; align-items: baseline; justify-content: space-between; flex-wrap: wrap; }
.history-row h4 { margin: 0; font-size: 1.15rem; }
.history-row .when-tag { color: var(--muted); font-size: .95rem; }

/* ---------- people who prefer less movement ---------- */
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation: none !important; transition: none !important; }
  .st-key-life { display: none !important; }
}
</style>
"""


# The paper grain is encoded, because Streamlit removes any <style> block that contains a raw "<"
_GRAIN_SVG = ("<svg xmlns='http://www.w3.org/2000/svg' width='180' height='180'><filter id='n'>"
              "<feTurbulence type='fractalNoise' baseFrequency='.85' numOctaves='2' stitchTiles='stitch'/>"
              "<feColorMatrix values='0 0 0 0 .12  0 0 0 0 .29  0 0 0 0 .25  0 0 0 .6 0'/></filter>"
              "<rect width='100%' height='100%' filter='url(#n)'/></svg>")
GLOBAL_CSS = GLOBAL_CSS.replace(
    "__GRAIN__", "data:image/svg+xml;base64," + base64.b64encode(_GRAIN_SVG.encode()).decode())


def _as_img(svg, css_class, alt):
    data = base64.b64encode(svg.encode()).decode()
    return f'<img class="{css_class}" src="data:image/svg+xml;base64,{data}" alt="{alt}">'


# Shared shapes ------------------------------------------------------------------
LEAF = "M0 0 C 16 -24 52 -30 78 -10 C 54 10 22 14 0 0 Z"
VEIN = "M4 -1 C 26 -10 48 -13 70 -10"

_DEFS = """
  <defs>
    <linearGradient id="leafA" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#7CC59B"/><stop offset="1" stop-color="#3E8E6C"/></linearGradient>
    <linearGradient id="leafB" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#5DAA82"/><stop offset="1" stop-color="#2A6E55"/></linearGradient>
    <linearGradient id="pot" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#E08F1F"/><stop offset=".55" stop-color="#F6BE55"/><stop offset="1" stop-color="#E8A132"/></linearGradient>
    <linearGradient id="rim" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F3B54A"/><stop offset="1" stop-color="#D88A1C"/></linearGradient>
    <radialGradient id="sun" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#FFE7A8"/><stop offset=".6" stop-color="#FCD98A" stop-opacity=".7"/><stop offset="1" stop-color="#FCD98A" stop-opacity="0"/></radialGradient>
    <radialGradient id="petal" cx=".5" cy=".35" r=".7"><stop offset="0" stop-color="#FBDCCF"/><stop offset="1" stop-color="#F0A98F"/></radialGradient>
  </defs>"""


def _leaf(x, y, rotate, scale, mirror, fill, delay, cls="leaf"):
    flip = "-" if mirror else ""
    return (f'<g transform="translate({x} {y}) scale({flip}{scale} {scale}) rotate({rotate})">'
            f'<g class="{cls}" style="animation-delay:{delay}s">'
            f'<path d="{LEAF}" fill="url(#{fill})"/>'
            f'<path d="{VEIN}" stroke="#ffffff" stroke-opacity=".35" stroke-width="2" fill="none" stroke-linecap="round"/>'
            f'</g></g>')


def _pot(cx, top, w=150):
    half = w / 2
    return f"""
  <ellipse cx="{cx}" cy="{top + 92}" rx="{half * 1.05:.0f}" ry="12" fill="#1F4A40" opacity=".10"/>
  <path d="M{cx - half + 10} {top + 20} L{cx + half - 10} {top + 20} L{cx + half - 24} {top + 82} Q{cx + half - 26} {top + 90} {cx + half - 34} {top + 90} L{cx - half + 34} {top + 90} Q{cx - half + 26} {top + 90} {cx - half + 24} {top + 82} Z" fill="url(#pot)"/>
  <rect x="{cx - half}" y="{top}" width="{w}" height="24" rx="11" fill="url(#rim)"/>
  <ellipse cx="{cx}" cy="{top + 3}" rx="{half - 10}" ry="5" fill="#6B4A2F"/>
  <path d="M{cx - half + 24} {top + 44} Q{cx} {top + 56} {cx + half - 24} {top + 44}" stroke="#FFFFFF" stroke-opacity=".35" stroke-width="5" fill="none" stroke-linecap="round"/>"""


def _flower(cx, cy, r=14, cls="bloom", delay=0):
    petals = "".join(
        f'<circle cx="{cx + dx}" cy="{cy + dy}" r="{r}" fill="url(#petal)"/>'
        for dx, dy in [(0, -r), (r * .95, -r * .3), (r * .6, r * .8), (-r * .6, r * .8), (-r * .95, -r * .3)])
    return (f'<g class="{cls}" style="animation-delay:{delay}s">{petals}'
            f'<circle cx="{cx}" cy="{cy}" r="{r * .72:.1f}" fill="#F2B03D"/>'
            f'<circle cx="{cx - r * .2:.1f}" cy="{cy - r * .2:.1f}" r="{r * .25:.1f}" fill="#FFE2A0"/></g>')


# 1. HOME: an animated garden ------------------------------------------------------
import math as _math


def _ray(i, n=12, r=205, cx=210, cy=205, half=3.6):
    a = _math.radians(i * 360 / n)
    a1, a2 = a - _math.radians(half), a + _math.radians(half)
    return (f'<path d="M{cx} {cy} L{cx + r * _math.cos(a1):.1f} {cy + r * _math.sin(a1):.1f} '
            f'L{cx + r * _math.cos(a2):.1f} {cy + r * _math.sin(a2):.1f} Z"/>')


_RAYS = "".join(_ray(i) for i in range(12))

_CLOUD = ('<ellipse cx="40" cy="14" rx="36" ry="12" fill="#FFFFFF"/><circle cx="26" cy="8" r="13" fill="#FFFFFF"/>'
          '<circle cx="48" cy="3" r="17" fill="#FFFFFF"/><circle cx="64" cy="10" r="11" fill="#FFFFFF"/>')
_CLOUDS = (f'<g class="cloud" style="animation-delay:-14s" opacity=".9"><g transform="translate(0 64)">{_CLOUD}</g></g>'
           f'<g class="cloud" style="animation-delay:-38s;animation-duration:70s" opacity=".75">'
           f'<g transform="translate(0 128) scale(.7)">{_CLOUD}</g></g>')
# On load the stem draws itself, leaves unfurl one by one and the flower opens.
# After that the plant sways, a butterfly drifts by and pollen floats up.
_GARDEN = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 420 420">
  <style>
    .sunglow {{ transform-box: fill-box; transform-origin: center; animation: glow 6s ease-in-out infinite; }}
    .stem {{ stroke-dasharray: 220; animation: draw 1.2s .2s ease-out both; }}
    .leaf {{ transform-box: fill-box; transform-origin: 0% 50%; animation: unfurl .7s cubic-bezier(.34,1.56,.64,1) both; }}
    .bloom {{ transform-box: fill-box; transform-origin: center; animation: open .8s cubic-bezier(.34,1.56,.64,1) both; }}
    .sway {{ transform-box: view-box; transform-origin: 210px 300px; animation: sway 7s 2.4s ease-in-out infinite; }}
    .fly {{ animation: path 16s 2.6s linear infinite both; }}
    .wing {{ transform-box: fill-box; transform-origin: 100% 50%; animation: flap .28s ease-in-out infinite alternate; }}
    .wing.r {{ transform-origin: 0% 50%; }}
    .pollen {{ animation: rise 7s ease-in infinite; opacity: 0; }}
    .rays {{ transform-box: view-box; transform-origin: 210px 205px; animation: spin 160s linear infinite; }}
    .cloud {{ animation: cloud 52s linear infinite; }}
    @keyframes spin {{ to {{ transform: rotate(360deg); }} }}
    @keyframes cloud {{ from {{ transform: translateX(-170px); }} to {{ transform: translateX(560px); }} }}
    @keyframes glow {{ 0%,100% {{ transform: scale(1); opacity: .9; }} 50% {{ transform: scale(1.08); opacity: 1; }} }}
    @keyframes draw {{ from {{ stroke-dashoffset: 220; }} to {{ stroke-dashoffset: 0; }} }}
    @keyframes unfurl {{ from {{ transform: scale(0) rotate(-25deg); }} }}
    @keyframes open {{ from {{ transform: scale(0) rotate(-90deg); }} }}
    @keyframes sway {{ 0%,100% {{ transform: rotate(-2.2deg); }} 50% {{ transform: rotate(2.2deg); }} }}
    @keyframes flap {{ to {{ transform: scaleX(.25); }} }}
    @keyframes path {{
      0% {{ transform: translate(-60px, 160px); }} 20% {{ transform: translate(80px, 70px); }}
      35% {{ transform: translate(150px, 110px); }} 50% {{ transform: translate(250px, 40px); }}
      70% {{ transform: translate(330px, 120px); }} 100% {{ transform: translate(480px, 30px); }} }}
    @keyframes rise {{ 0% {{ transform: translateY(0); opacity: 0; }} 20% {{ opacity: .9; }} 100% {{ transform: translateY(-150px); opacity: 0; }} }}
    @media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; }} .pollen, .fly {{ display: none; }} }}
  </style>
  {_DEFS}
  <radialGradient id="rayfade" gradientUnits="userSpaceOnUse" cx="210" cy="205" r="205">
    <stop offset=".3" stop-color="#FFF3D2" stop-opacity=".95"/><stop offset="1" stop-color="#FFF3D2" stop-opacity="0"/></radialGradient>
  <circle cx="210" cy="205" r="190" fill="url(#sun)" class="sunglow"/>
  <g class="rays" fill="url(#rayfade)">{_RAYS}</g>
  {_CLOUDS}
  <circle cx="210" cy="205" r="132" fill="#FFFFFF" opacity=".45"/>
  <g class="sway">
    <path class="stem" d="M210 300 C 202 252 222 206 210 128" stroke="#2F7A63" stroke-width="7" fill="none" stroke-linecap="round"/>
    {_leaf(210, 268, -18, 1.0, False, "leafA", 0.7)}
    {_leaf(210, 256, -14, 1.0, True, "leafB", 0.85)}
    {_leaf(213, 220, -38, .9, False, "leafB", 1.0)}
    {_leaf(208, 206, -34, .9, True, "leafA", 1.15)}
    {_leaf(211, 172, -58, .7, False, "leafA", 1.3)}
    {_leaf(209, 164, -56, .68, True, "leafB", 1.45)}
    {_flower(210, 116, 15, "bloom", 1.6)}
  </g>
  {_pot(210, 292, 160)}
  <circle class="pollen" cx="150" cy="260" r="3" fill="#F2B03D" style="animation-delay:3s"/>
  <circle class="pollen" cx="270" cy="250" r="2.5" fill="#F2B03D" style="animation-delay:4.5s"/>
  <circle class="pollen" cx="238" cy="230" r="2" fill="#FFFFFF" style="animation-delay:6s"/>
  <circle class="pollen" cx="176" cy="220" r="2.5" fill="#FFFFFF" style="animation-delay:7.5s"/>
  <g class="fly"><g transform="scale(.9)">
    <ellipse class="wing" cx="-9" cy="0" rx="10" ry="13" fill="#F6C7B3"/>
    <ellipse class="wing r" cx="9" cy="0" rx="10" ry="13" fill="#F2B03D"/>
    <rect x="-2" y="-9" width="4" height="18" rx="2" fill="#1F4A40"/>
  </g></g>
</svg>"""
GARDEN_IMG = _as_img(_GARDEN, "garden", "__ALT__")

# A small waving family illustration for the "filling this in for someone" box
_FAMILY = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 100">
  <style>.wave{transform-box:fill-box;transform-origin:10% 90%;animation:wave 1.6s ease-in-out infinite}
  @keyframes wave{0%,100%{transform:rotate(0)}50%{transform:rotate(-22deg)}}
  @media (prefers-reduced-motion: reduce){.wave{animation:none}}</style>
  <circle cx="60" cy="54" r="50" fill="#FFFFFF" opacity=".75"/>
  <circle cx="38" cy="30" r="15" fill="#E7B896"/><path d="M22 28 Q22 8 38 8 Q54 8 54 28 Q50 16 38 16 Q26 16 22 28Z" fill="#B9B2A8"/>
  <path d="M14 96 Q16 54 38 52 Q60 54 62 96Z" fill="#2F7A63"/>
  <circle cx="84" cy="42" r="12" fill="#E9B896"/><path d="M72 38 Q84 22 96 38 Q90 30 84 30 Q78 30 72 38Z" fill="#3B2A22"/>
  <path d="M66 96 Q68 62 84 60 Q100 62 102 96Z" fill="#F2B03D"/>
  <rect class="wave" x="96" y="56" width="7" height="24" rx="3.5" fill="#E9B896"/>
  <circle cx="33" cy="30" r="1.8" fill="#1F4A40"/><circle cx="43" cy="30" r="1.8" fill="#1F4A40"/>
  <circle cx="80" cy="42" r="1.6" fill="#1F4A40"/><circle cx="88" cy="42" r="1.6" fill="#1F4A40"/>
  <path d="M34 36 Q38 39 42 36" stroke="#1F4A40" stroke-width="1.6" fill="none" stroke-linecap="round"/>
  <path d="M81 47 Q84 50 87 47" stroke="#1F4A40" stroke-width="1.5" fill="none" stroke-linecap="round"/>
</svg>"""
FAMILY_IMG = _as_img(_FAMILY, "", "__ALT__")


# 2. CHECK-IN: a plant that grows one stage per step -------------------------------
def _sprout(stage, total):
    """stage 1..total. Each step adds leaves; the last step adds the flower. The newest part grows in."""
    stem_top = 92 - 46 * stage / total
    parts = []
    leaf_spots = [(60, 84, -20, .42, False), (60, 80, -16, .42, True), (61, 68, -36, .38, False),
                  (59, 64, -32, .38, True), (60, 54, -56, .32, False), (60, 50, -52, .32, True)]
    n_leaves = min(len(leaf_spots), round((stage - 1) * len(leaf_spots) / max(total - 1, 1)))
    if stage == 1:
        n_leaves = 0
    for i, (x, y, r, s, m) in enumerate(leaf_spots[:n_leaves]):
        newest = i >= n_leaves - 2
        parts.append(_leaf(x, y, r, s, m, "leafA" if i % 2 == 0 else "leafB", .15 if newest else 0,
                           "leaf grow" if newest else "leaf"))
    bud = ""
    if stage == total:
        bud = _flower(60, stem_top - 4, 7, "bloom grow", .3)
    elif stage == 1:
        bud = '<path class="seed grow" d="M60 96 C 58 88 62 84 66 82 C 66 88 63 92 60 96 Z M60 96 C 60 90 56 86 52 86 C 53 91 56 94 60 96 Z" fill="#5DAA82"/>'
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 130">
  <style>
    .leaf {{ transform-box: fill-box; transform-origin: 0% 50%; }}
    .grow {{ animation: pop .7s cubic-bezier(.34,1.56,.64,1) both; transform-box: fill-box; }}
    .bloom.grow, .seed.grow {{ transform-origin: center; }}
    .stem {{ stroke-dasharray: 80; animation: draw .6s ease-out both; }}
    @keyframes pop {{ from {{ transform: scale(0); }} }}
    @keyframes draw {{ from {{ stroke-dashoffset: 30; }} }}
    @media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; }} }}
  </style>
  {_DEFS}
  <circle cx="60" cy="66" r="56" fill="#FFFFFF" opacity=".7"/>
  {'' if stage == 1 else f'<path class="stem" d="M60 96 C 57 {(96 + stem_top) / 2 + 6:.0f} 64 {(96 + stem_top) / 2 - 6:.0f} 60 {stem_top:.0f}" stroke="#2F7A63" stroke-width="3.5" fill="none" stroke-linecap="round"/>'}
  {''.join(parts)}
  {_pot(60, 94, 64).replace('rx="11"', 'rx="6"').replace('stroke-width="5"', 'stroke-width="3"')}
  {bud}
</svg>"""


def steps_html(titles, current, label_fmt, aria, plant_alt):
    """The progress tracker above each check-in step, with a plant that grows each step."""
    items = []
    for i, title in enumerate(titles):
        state = "done" if i < current else "now" if i == current else "todo"
        label = label_fmt.format(i=i + 1, n=len(titles), title=title) if i == current else title
        items.append(f'<li class="{state}"><div class="bar"><i></i></div><span>{escape(label)}</span></li>')
    plant = _as_img(_sprout(current + 1, len(titles)), "", escape(plant_alt))
    return (f'<div class="growbar">{plant}<ol class="tracker" aria-label="{escape(aria)}">'
            f'{"".join(items)}</ol></div>')


# 3. RESULT: one illustration per next step ---------------------------------------
def _outcome_svg(kind):
    plant = f"""
    <path d="M100 150 C 96 124 106 104 100 74" stroke="#2F7A63" stroke-width="5" fill="none" stroke-linecap="round"/>
    {_leaf(100, 132, -18, .6, False, "leafA", .2)}
    {_leaf(100, 124, -14, .6, True, "leafB", .3)}
    {_leaf(101, 102, -38, .52, False, "leafB", .4)}
    {_leaf(99, 96, -34, .52, True, "leafA", .5)}"""
    extra, css = "", ""
    if kind == "keep":
        plant += _flower(100, 66, 11, "bloom", .7)
        sparkle = "M0 -9 C 1 -2 2 -1 9 0 C 2 1 1 2 0 9 C -1 2 -2 1 -9 0 C -2 -1 -1 -2 0 -9 Z"
        extra = "".join(f'<path class="spark" d="{sparkle}" transform="translate({x} {y}) scale({s})" fill="#F2B03D" style="animation-delay:{d}s"/>'
                        for x, y, s, d in [(46, 54, 1, 1.0), (152, 44, .8, 1.6), (160, 108, 1.1, 2.2), (40, 116, .7, 2.8)])
        css = """.spark{transform-box:fill-box;transform-origin:center;animation:twinkle 2.4s ease-in-out infinite both}
        @keyframes twinkle{0%,100%{opacity:0;transform:scale(.3) rotate(0)}50%{opacity:1;transform:scale(1) rotate(45deg)}}"""
    elif kind == "watch":
        plant += '<ellipse cx="100" cy="68" rx="8" ry="11" fill="#7CC59B" class="bud"/>'
        extra = """
        <g class="can"><path d="M128 50 h34 a6 6 0 0 1 6 6 v20 a6 6 0 0 1 -6 6 h-34 a6 6 0 0 1 -6 -6 v-20 a6 6 0 0 1 6 -6z" fill="#7FB5C9"/>
        <path d="M122 60 L100 46" stroke="#7FB5C9" stroke-width="7" stroke-linecap="round"/>
        <path d="M168 58 q14 0 12 14" stroke="#5E9BB2" stroke-width="5" fill="none" stroke-linecap="round"/></g>
        <circle class="drop" cx="98" cy="54" r="3" fill="#7FB5C9" style="animation-delay:0s"/>
        <circle class="drop" cx="92" cy="54" r="2.5" fill="#7FB5C9" style="animation-delay:.5s"/>
        <circle class="drop" cx="104" cy="54" r="2.5" fill="#7FB5C9" style="animation-delay:1s"/>"""
        css = """.can{transform-box:view-box;transform-origin:150px 66px;animation:tilt 3s ease-in-out infinite}
        .drop{animation:fall 1.5s ease-in infinite both}.bud{transform-box:fill-box;transform-origin:bottom;animation:bob 3s ease-in-out infinite}
        @keyframes tilt{0%,100%{transform:rotate(0)}40%,60%{transform:rotate(-12deg)}}
        @keyframes fall{0%{transform:translateY(0);opacity:0}20%{opacity:1}100%{transform:translateY(34px);opacity:0}}
        @keyframes bob{0%,100%{transform:scaleY(1)}50%{transform:scaleY(1.08)}}"""
    else:  # doctor
        plant += '<ellipse cx="100" cy="68" rx="8" ry="11" fill="#7CC59B"/>'
        heart = "M0 6 C -10 -2 -14 -10 -7 -14 C -3 -16 0 -13 0 -10 C 0 -13 3 -16 7 -14 C 14 -10 10 -2 0 6 Z"
        extra = f"""
        <circle class="ring" cx="150" cy="58" r="22" fill="none" stroke="#7FB5C9" stroke-width="3"/>
        <g transform="translate(150 58)"><path class="heart" d="{heart}" transform="scale(1.6)" fill="#E89A8A"/></g>
        <path class="beat" d="M126 96 h10 l5 -9 l7 18 l5 -9 h10" stroke="#7FB5C9" stroke-width="3" fill="none" stroke-linecap="round" stroke-linejoin="round"/>"""
        css = """.heart{transform-box:fill-box;transform-origin:center;animation:beat 1.6s ease-in-out infinite}
        .ring{transform-box:fill-box;transform-origin:center;animation:ring 1.6s ease-out infinite}
        .beat{stroke-dasharray:90;animation:line 2.4s linear infinite}
        @keyframes beat{0%,100%{transform:scale(1.6)}15%{transform:scale(1.85)}30%{transform:scale(1.6)}}
        @keyframes ring{0%{transform:scale(.7);opacity:.9}100%{transform:scale(1.4);opacity:0}}
        @keyframes line{from{stroke-dashoffset:90}to{stroke-dashoffset:-90}}"""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">
  <style>
    .leaf {{ transform-box: fill-box; transform-origin: 0% 50%; animation: unfurl .6s cubic-bezier(.34,1.56,.64,1) both; }}
    .bloom {{ transform-box: fill-box; transform-origin: center; animation: open .8s cubic-bezier(.34,1.56,.64,1) both; }}
    .all {{ transform-box: view-box; transform-origin: 100px 150px; animation: sway 6s 1.2s ease-in-out infinite; }}
    @keyframes unfurl {{ from {{ transform: scale(0); }} }}
    @keyframes open {{ from {{ transform: scale(0) rotate(-90deg); }} }}
    @keyframes sway {{ 0%,100% {{ transform: rotate(-2deg); }} 50% {{ transform: rotate(2deg); }} }}
    {css}
    @media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; }} }}
  </style>
  {_DEFS}
  <circle cx="100" cy="104" r="92" fill="#FFFFFF" opacity=".75"/>
  <g class="all">{plant}</g>
  {_pot(100, 146, 96).replace('rx="11"', 'rx="8"')}
  {extra}
</svg>"""


OUTCOMES = ("keep", "watch", "doctor")


def outcome_html(kind, eyebrow, title, message, when, alt):
    art = _as_img(_outcome_svg(kind), "", escape(alt))
    return f"""
<div class="outcome {kind}">
  {art}
  <div>
    <p class="eyebrow">{escape(eyebrow)}</p>
    <h1>{escape(title)}</h1>
    <p>{escape(message)}</p>
    <span class="when"><b></b>{escape(when)}</span>
  </div>
</div>"""


def noticed_html(items, none_text):
    if not items:
        return f'<p class="noticed-none">{escape(none_text)}</p>'
    return '<ul class="noticed">' + "".join(f"<li>{escape(t)}</li>" for t in items) + "</ul>"


def img(tag, alt):
    """Put a description (for screen readers) into one of the pictures above."""
    return tag.replace("__ALT__", escape(alt))


# The name in the top-left corner (a small picture, so it shows on every page)
LOGO_SVG = """<svg xmlns="http://www.w3.org/2000/svg" width="236" height="44" viewBox="0 0 236 44">
<style>
.lr{transform-box:view-box;transform-origin:22px 24px;animation:lr 4.5s ease-in-out infinite}
.ll{transform-box:view-box;transform-origin:22px 20px;animation:ll 4.5s ease-in-out infinite}
@keyframes lr{0%,100%{transform:rotate(0)}50%{transform:rotate(-9deg)}}
@keyframes ll{0%,100%{transform:rotate(0)}50%{transform:rotate(9deg)}}
@media (prefers-reduced-motion: reduce){.lr,.ll{animation:none}}
</style>
<circle cx="22" cy="22" r="20" fill="#F2B03D"/>
<path d="M22 34 C 21 27 23 22 22 14" stroke="#1F4A40" stroke-width="2.6" fill="none" stroke-linecap="round"/>
<path class="lr" d="M22 24 C 26 18 33 17 37 20 C 33 25 27 26 22 24 Z" fill="#2F7A63"/>
<path class="ll" d="M22 20 C 18 14 11 13 7 16 C 11 21 17 22 22 20 Z" fill="#2F7A63"/>
<text x="52" y="30" font-family="Georgia, serif" font-size="22" fill="#1F4A40">DementiaSense</text>
</svg>"""


# 4. THE STREAK GARDEN: one drawing per plant you can grow --------------------------
_SMALL_DEFS = """<defs>
<linearGradient id="gpot" x1="0" x2="1"><stop offset="0" stop-color="#E08F1F"/><stop offset=".55" stop-color="#F6BE55"/><stop offset="1" stop-color="#E8A132"/></linearGradient>
<linearGradient id="grim" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F3B54A"/><stop offset="1" stop-color="#D88A1C"/></linearGradient>
</defs>"""

_SMALL_POT = """<ellipse cx="50" cy="117" rx="30" ry="3.5" fill="#1F4A40" opacity=".10"/>
<path d="M28 94 L72 94 L66 114 Q65 117 61 117 L39 117 Q35 117 34 114 Z" fill="url(#gpot)"/>
<rect x="24" y="87" width="52" height="10" rx="5" fill="url(#grim)"/>
<ellipse cx="50" cy="88.5" rx="21" ry="2.6" fill="#6B4A2F"/>"""

_STEM = '<path d="{d}" stroke="#2F7A63" stroke-width="{w}" fill="none" stroke-linecap="round"/>'

_SEEDLING = (_STEM.format(d="M50 88 C 49 80 51 72 50 64", w=3)
             + '<path d="M50 67 C 56 57 66 55 72 59 C 66 67 57 69 50 67Z" fill="#6DB28A"/>'
             + '<path d="M50 71 C 44 62 34 61 28 65 C 34 72 43 73 50 71Z" fill="#4E9A76"/>')

_DAISY = (_STEM.format(d="M50 88 C 48 72 52 56 50 42", w=3)
          + '<path d="M50 72 C 58 62 68 62 74 66 C 66 74 57 75 50 72Z" fill="#6DB28A"/>'
          + '<path d="M50 64 C 43 56 34 56 29 60 C 35 66 43 67 50 64Z" fill="#4E9A76"/>'
          + "".join(f'<ellipse cx="50" cy="27" rx="4.2" ry="8.5" fill="#FFFFFF" stroke="#E4DED2" stroke-width=".8" '
                    f'transform="rotate({i * 36} 50 36)"/>' for i in range(10))
          + '<circle cx="50" cy="36" r="5.5" fill="#F2B03D"/><circle cx="48.5" cy="34.5" r="1.8" fill="#FFE2A0"/>')

_TULIP = (_STEM.format(d="M50 88 C 49 74 51 60 50 46", w=3)
          + '<path d="M50 87 C 40 76 37 64 39 52 C 46 60 50 72 50 87Z" fill="#4E9A76"/>'
          + '<path d="M50 87 C 60 74 63 64 61 55 C 55 62 50 72 50 87Z" fill="#6DB28A"/>'
          + '<path d="M37 28 C 37 42 43 48 50 48 C 57 48 63 42 63 28 L57 34 L50 23 L43 34 Z" fill="#EC8A9C"/>'
          + '<path d="M43 34 L50 23 L57 34 C 55 42 45 42 43 34Z" fill="#F5AFBB"/>')

_SUNFLOWER = (_STEM.format(d="M50 88 C 47 68 53 48 50 30", w=4)
              + '<path d="M50 70 C 60 58 72 58 78 63 C 70 72 59 73 50 70Z" fill="#4E9A76"/>'
              + '<path d="M50 58 C 40 48 28 48 22 53 C 30 61 41 62 50 58Z" fill="#6DB28A"/>'
              + "".join(f'<ellipse cx="50" cy="12" rx="4.6" ry="9" fill="{"#F2B03D" if i % 2 else "#F7C548"}" '
                        f'transform="rotate({i * 360 / 14:.1f} 50 25)"/>' for i in range(14))
              + '<circle cx="50" cy="25" r="9" fill="#7A4E2D"/>'
              + "".join(f'<circle cx="{50 + dx}" cy="{25 + dy}" r="1.1" fill="#5A361C"/>'
                        for dx, dy in [(-3, -3), (2, -4), (4, 1), (-1, 2), (-4, 3), (2, 4), (0, -1)]))


def _lavender():
    out = ('<path d="M50 86 C 44 80 40 74 39 66 C 44 71 48 78 50 86Z" fill="#8DB59A"/>'
           '<path d="M50 86 C 56 80 60 74 61 66 C 56 71 52 78 50 86Z" fill="#7AA88A"/>')
    stems = [("M50 88 C 50 72 50 52 50 30", 50, 30, 0), ("M50 88 C 46 74 40 60 35 42", 35, 42, 1.2),
             ("M50 88 C 54 74 60 60 65 42", 65, 42, -1.2)]
    for d, x, y, lean in stems:
        out += f'<path d="{d}" stroke="#6A9A7C" stroke-width="2.2" fill="none" stroke-linecap="round"/>'
        for k in range(6):
            bx, by = x + lean * k, y + k * 3.6
            for side in (-2.2, 2.2):
                colour = "#9B86C9" if (k + (side > 0)) % 2 else "#B9A6E0"
                out += f'<ellipse cx="{bx + side:.1f}" cy="{by:.1f}" rx="2.4" ry="3" fill="{colour}"/>'
    return out


_LEMON_TREE = ('<path d="M50 88 C 49 76 51 64 50 52" stroke="#8A5A3B" stroke-width="5" fill="none" stroke-linecap="round"/>'
               '<path d="M50 66 C 44 62 40 58 38 54" stroke="#8A5A3B" stroke-width="3" fill="none" stroke-linecap="round"/>'
               '<circle cx="50" cy="38" r="20" fill="#4E9A76"/><circle cx="35" cy="47" r="13" fill="#5DAA82"/>'
               '<circle cx="65" cy="47" r="13" fill="#3E8E6C"/><circle cx="50" cy="26" r="12" fill="#6DB28A"/>'
               '<circle cx="44" cy="31" r="6" fill="#7CC59B" opacity=".7"/>'
               '<ellipse cx="40" cy="44" rx="4.2" ry="3.4" fill="#F7D046"/><ellipse cx="60" cy="52" rx="4.2" ry="3.4" fill="#F7D046"/>'
               '<ellipse cx="56" cy="32" rx="4.2" ry="3.4" fill="#F7D046"/>')

# (name, total days of play needed, drawing)
GARDEN_PLANTS = [
    ("Seedling", 1, _SEEDLING),
    ("Daisy", 3, _DAISY),
    ("Tulip", 7, _TULIP),
    ("Sunflower", 14, _SUNFLOWER),
    ("Lavender", 21, _lavender()),
    ("Lemon tree", 30, _LEMON_TREE),
]


def potted_svg(drawing):
    """A whole potted plant as an <svg>. The plant sits in a group with class "plant" so it can sway."""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 120" aria-hidden="true">{_SMALL_DEFS}'
            f'<g class="plant">{drawing}</g>{_SMALL_POT}</svg>')


# A shelf of plants for the home page, each swaying at its own pace
def _shelf_svg():
    picks = [(_DAISY, 18, 30, 1.0, 0), (_TULIP, 108, 14, 1.15, -1.5), (_SUNFLOWER, 206, 0, 1.3, -3),
             (_lavender(), 306, 22, 1.05, -4.5)]
    plants = ""
    for drawing, x, y, scale, delay in picks:
        w, h = 100 * scale * .9, 120 * scale * .9
        plants += (f'<svg x="{x}" y="{150 - h * 0.975:.0f}" width="{w:.0f}" height="{h:.0f}" viewBox="0 0 100 120">'
                   f'<g class="plant" style="animation-delay:{delay}s">{drawing}</g>{_SMALL_POT}</svg>')
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 410 170">
  <style>
    .plant {{ transform-box: view-box; transform-origin: 50px 88px; animation: sway 6s ease-in-out infinite; }}
    @keyframes sway {{ 0%,100% {{ transform: rotate(-2.5deg); }} 50% {{ transform: rotate(2.5deg); }} }}
    @media (prefers-reduced-motion: reduce) {{ .plant {{ animation: none; }} }}
  </style>
  {_SMALL_DEFS}
  <rect x="6" y="150" width="398" height="12" rx="6" fill="#D9C3A0"/>
  <rect x="6" y="150" width="398" height="4" rx="2" fill="#E8D6B8"/>
  {plants}
</svg>"""


SHELF_IMG = _as_img(_shelf_svg(), "shelf-img", "__ALT__")


# ---------------------------------------------------------------------------
# THE LIVING BACKGROUND: where each leaf, firefly and cloud starts, and how fast it moves
# ---------------------------------------------------------------------------
# (left %, seconds to fall, start offset in seconds, sway in px, is it a petal?)
_LEAVES = [(5, 34, -2, 60, 0), (17, 41, -19, -70, 1), (29, 37, -9, 50, 0), (41, 46, -31, -60, 0),
           (53, 39, -14, 80, 1), (64, 43, -26, -50, 0), (75, 36, -6, 65, 0), (87, 48, -37, -80, 1),
           (95, 52, -45, -40, 0)]
# (left %, top %, wander x px, wander y px, seconds per wander, seconds per twinkle, offset)
_FIREFLIES = [(7, 22, 40, -30, 11, 3.2, -1), (16, 68, -50, 30, 13, 4.1, -5), (27, 40, 30, 40, 9, 2.8, -3),
              (36, 84, 60, -20, 14, 3.6, -8), (47, 16, -40, 35, 12, 4.4, -2), (58, 58, 45, 25, 10, 3.0, -6),
              (66, 30, -35, -40, 15, 3.8, -9), (74, 76, 50, -35, 11, 2.6, -4), (83, 46, -55, 20, 13, 4.0, -7),
              (92, 14, 30, 45, 12, 3.4, -10), (12, 50, 35, -45, 16, 3.9, -12), (88, 88, -30, -30, 10, 3.1, -3)]
# (top %, seconds to cross, start offset, scale)
_CLOUDS = [(8, 120, -20, 1), (30, 150, -95, .75), (62, 135, -60, .9)]


def _life_positions():
    rules = []
    for i, (left, d, dl, sx, _) in enumerate(_LEAVES, 1):
        rules.append(f".life .l{i} {{ left: {left}%; --d: {d}s; --dl: {dl}s; --sx: {sx}px; }}")
    for i, (left, top, wx, wy, d, tw, dl) in enumerate(_FIREFLIES, 1):
        rules.append(f".life .f{i} {{ left: {left}%; top: {top}%; --wx: {wx}px; --wy: {wy}px; "
                     f"--d: {d}s; --t: {tw}s; --dl: {dl}s; }}")
    for i, (top, d, dl, sc) in enumerate(_CLOUDS, 1):
        rules.append(f".life .c{i} {{ top: {top}%; --d: {d}s; --dl: {dl}s; scale: {sc}; }}")
    return "\n".join(rules)


GLOBAL_CSS = GLOBAL_CSS.replace("__LIFE_POSITIONS__", _life_positions())

LIFE_HTML = ('<div class="life" aria-hidden="true">'
             + "".join(f'<i class="lf l{i}{" p" if petal else ""}"></i>' for i, (*_, petal) in enumerate(_LEAVES, 1))
             + "".join(f'<i class="ff f{i}"></i>' for i in range(1, len(_FIREFLIES) + 1))
             + "".join(f'<i class="cl c{i}"></i>' for i in range(1, len(_CLOUDS) + 1))
             + "</div>")


# ---------------------------------------------------------------------------
# THEMES: each one is a set of colours. The CSS above only uses these names.
# ---------------------------------------------------------------------------
_LIGHT_OUTCOMES = dict(keep="#2F7A63", watch="#9A6510", doctor="#2C6680",
                       keep_bg="rgba(226,241,230,.82)", watch_bg="rgba(252,239,210,.82)",
                       doctor_bg="rgba(225,238,244,.82)")

THEMES = {
    "garden": dict(
        bg="#F3F6EE", ink="#1F4A40", muted="#52695F", leaf="#2F7A63", leaf_dark="#245F4D", on_leaf="#FFFFFF",
        mist="#E3ECDB", line="#D3E0CA", accent="#F2B03D", on_accent="#1F4A40", solid="#FFFFFF",
        card="rgba(255,255,255,.8)", card_border="rgba(255,255,255,.9)", header="rgba(243,246,238,.6)",
        shadow="rgba(31,74,64,.38)", family_bg="rgba(246,211,195,.78)", grain=".07", track_filter="none",
        b1="rgba(196,226,194,.95)", b2="rgba(250,221,162,.85)", b3="rgba(193,223,236,.8)",
        b4="rgba(247,212,197,.75)", b5="rgba(224,216,243,.6)", b6="rgba(210,236,219,.7)",
        b7="rgba(252,231,186,.55)",
        lf1="#A7D3AE", lf2="#4E9A78", pt="#F6C6C0", ff="#FFF6C9", ffg="rgba(255,206,110,.6)",
        cl="rgba(255,255,255,.75)", chart_bg="#FFFFFF", **_LIGHT_OUTCOMES),
    "ocean": dict(
        bg="#EEF5F8", ink="#16384A", muted="#4E6877", leaf="#2A6F97", leaf_dark="#215A7B", on_leaf="#FFFFFF",
        mist="#DCEAF2", line="#C8DCE7", accent="#F2B03D", on_accent="#16384A", solid="#FFFFFF",
        card="rgba(255,255,255,.8)", card_border="rgba(255,255,255,.9)", header="rgba(238,245,248,.6)",
        shadow="rgba(22,56,74,.38)", family_bg="rgba(249,220,203,.78)", grain=".06",
        track_filter="hue-rotate(40deg)",
        b1="rgba(178,222,236,.9)", b2="rgba(203,232,245,.9)", b3="rgba(190,230,214,.8)",
        b4="rgba(250,226,200,.7)", b5="rgba(196,214,245,.6)", b6="rgba(170,220,226,.7)",
        b7="rgba(255,236,200,.5)",
        lf1="#B6E0EC", lf2="#4C9DB8", pt="#FFFFFF", ff="#F4FBFF", ffg="rgba(120,190,235,.6)",
        cl="rgba(255,255,255,.8)", chart_bg="#FFFFFF", **_LIGHT_OUTCOMES),
    "blossom": dict(
        bg="#FBF3F5", ink="#4A2338", muted="#7A5568", leaf="#A8436C", leaf_dark="#8B3458", on_leaf="#FFFFFF",
        mist="#F4E2E8", line="#EAD0DA", accent="#E9A23B", on_accent="#4A2338", solid="#FFFFFF",
        card="rgba(255,255,255,.8)", card_border="rgba(255,255,255,.9)", header="rgba(251,243,245,.6)",
        shadow="rgba(74,35,56,.32)", family_bg="rgba(248,213,207,.8)", grain=".06",
        track_filter="hue-rotate(175deg)",
        b1="rgba(246,200,214,.85)", b2="rgba(255,222,200,.8)", b3="rgba(226,206,240,.7)",
        b4="rgba(255,236,214,.7)", b5="rgba(240,190,210,.55)", b6="rgba(250,214,226,.7)",
        b7="rgba(255,228,190,.5)",
        lf1="#F8CAD8", lf2="#E48AAE", pt="#FFFFFF", ff="#FFF7FB", ffg="rgba(240,150,190,.55)",
        cl="rgba(255,255,255,.75)", chart_bg="#FFFFFF", **_LIGHT_OUTCOMES),
    "night": dict(
        bg="#0E1A1B", ink="#E6EFEA", muted="#A7BCB4", leaf="#6CCB9F", leaf_dark="#58B68A", on_leaf="#0E1A1B",
        mist="#1E3130", line="#2F4744", accent="#F2C063", on_accent="#0E1A1B", solid="#172A29",
        card="rgba(20,36,36,.84)", card_border="rgba(120,170,155,.18)", header="rgba(14,26,27,.7)",
        shadow="rgba(0,0,0,.6)", family_bg="rgba(70,45,50,.8)", grain=".04",
        track_filter="brightness(1.6) saturate(.9) hue-rotate(-8deg)",
        b1="rgba(38,92,80,.55)", b2="rgba(60,52,110,.45)", b3="rgba(24,70,90,.5)", b4="rgba(90,50,80,.35)",
        b5="rgba(70,60,140,.35)", b6="rgba(30,100,80,.4)", b7="rgba(120,100,40,.25)",
        lf1="#3E7A62", lf2="#24533F", pt="#7A6AA0", ff="#FFF3B0", ffg="rgba(255,220,110,.8)",
        cl="rgba(150,180,200,.07)", chart_bg="#172A29",
        keep="#7FD6AC", watch="#F2C063", doctor="#8CC8E8", keep_bg="rgba(40,80,64,.6)",
        watch_bg="rgba(90,70,30,.55)", doctor_bg="rgba(30,60,80,.55)"),
    "contrast": dict(
        bg="#FFFFFF", ink="#000000", muted="#262626", leaf="#00513F", leaf_dark="#00362A", on_leaf="#FFFFFF",
        mist="#EFEFEF", line="#000000", accent="#FFC000", on_accent="#000000", solid="#FFFFFF",
        card="#FFFFFF", card_border="#000000", header="#FFFFFF", shadow="rgba(0,0,0,0)", family_bg="#FFFFFF",
        grain="0", track_filter="saturate(1.2) brightness(.6)",
        b1="transparent", b2="transparent", b3="transparent", b4="transparent", b5="transparent",
        b6="transparent", b7="transparent",
        lf1="transparent", lf2="transparent", pt="transparent", ff="transparent", ffg="transparent",
        cl="transparent", chart_bg="#FFFFFF",
        keep="#00513F", watch="#6B4000", doctor="#00406E", keep_bg="#FFFFFF", watch_bg="#FFFFFF",
        doctor_bg="#FFFFFF"),
}
DARK_THEMES = {"night"}

# Extra rules for themes that need more than new colours
_THEME_EXTRA = {
    "night": """
.stApp, .stApp [data-testid="stMarkdownContainer"] { color: var(--ink); }
[data-testid="stTextInputRootElement"], [data-testid="stNumberInputContainer"], [data-testid="stSelectbox"] div[data-rac],
[data-testid="stTextInputRootElement"] input, [data-testid="stNumberInputContainer"] input {
  background-color: var(--solid) !important; color: var(--ink) !important; border-color: var(--line) !important; }
[data-testid="stNumberInputContainer"] button { color: var(--ink) !important; }
.stApp svg { color: inherit; }
[data-testid="stAlertContainer"] { background-color: var(--mist) !important; }
[data-testid="stAlertContainer"] * { color: var(--ink) !important; }
[data-testid="stSelectbox"] *, [data-testid="stSelectbox"] input { color: var(--ink) !important; }
[data-testid="stHeader"] [data-testid="stIconMaterial"], [data-testid="stTooltipIcon"] * { color: var(--ink) !important; }
[role="listbox"], [role="listbox"] li, [role="option"] { background-color: var(--solid) !important; color: var(--ink) !important; }
[role="option"][aria-selected="true"], [role="option"]:hover { background-color: var(--mist) !important; }
[data-testid="stExpander"] summary, [data-testid="stExpander"] summary * { color: var(--ink) !important; }
""",
    "contrast": """
.st-key-life { display: none !important; }
[class*="st-key-card_"], .how-steps li, .family, .outcome { border-width: 2px !important; border-color: #000 !important; box-shadow: none !important; }
[data-testid="stRadioOption"], .stButton button, .stDownloadButton button, [data-testid="stPopover"] > div > button,
[data-testid="stButtonGroup"] button { border-width: 2px !important; border-color: #000 !important; }
.noticed li, .noticed-none, .compare { border: 2px solid #000; }
.stApp a { text-decoration: underline; }
""",
}

# Fonts for scripts that Young Serif and Atkinson don't cover
_SCRIPT_FONTS = {
    "zh": ("Noto+Serif+SC:wght@500", "'Noto Serif SC'"),
    "hi": ("Noto+Serif+Devanagari:wght@500", "'Noto Serif Devanagari'"),
    "ar": ("Noto+Naskh+Arabic:wght@500", "'Noto Naskh Arabic'"),
}

_RTL = """
[data-testid="stMainBlockContainer"], [data-testid="stHeader"], [data-testid="stPopoverBody"] { direction: rtl; }
[data-testid="stMainBlockContainer"] p, [data-testid="stMainBlockContainer"] li,
[data-testid="stMainBlockContainer"] h1, [data-testid="stMainBlockContainer"] h2,
[data-testid="stMainBlockContainer"] h3, [data-testid="stMainBlockContainer"] h4 { text-align: right; }
[data-testid="stSlider"], .stVegaLiteChart, [data-testid="stArrowVegaLiteChart"] { direction: ltr; }
.outcome { text-align: right; }
@media (max-width: 700px) { .outcome, .outcome p, .outcome h1 { text-align: center !important; } }
"""


def theme_css(name, lang="en", rtl=False):
    """The <style> block for a theme (and the language's fonts and reading direction)."""
    colours = THEMES.get(name, THEMES["garden"])
    names = [k for k in colours if k != "chart_bg"]
    variables = "".join(f"--{k.replace('_', '-')}: {colours[k]}; " for k in names)
    css = f":root {{ {variables}}}\n" + _THEME_EXTRA.get(name, "")
    if lang in _SCRIPT_FONTS:
        family, quoted = _SCRIPT_FONTS[lang]
        css = (f"@import url('https://fonts.googleapis.com/css2?family={family}&display=swap');\n" + css +
               f":root {{ --serif: 'Young Serif', {quoted}, Georgia, serif; }}\n")
    if rtl:
        css += _RTL
    return f"<style>{css}</style>"


def theme_colours(name):
    return THEMES.get(name, THEMES["garden"])
