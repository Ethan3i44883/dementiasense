# The look of DementiaSense: colours, fonts, animations and illustrations.
# app.py imports these. You normally don't need to edit this file.
#
# Streamlit removes raw <svg> tags from st.html, so every drawing here is turned into a
# small picture (an <img>) with its animations built in.

import base64

GLOBAL_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Young+Serif&family=Atkinson+Hyperlegible+Next:wght@400;600;700&display=swap');

:root {
  --pine: #1F4A40;      /* headings and text */
  --leaf: #2F7A63;      /* buttons, chosen answers */
  --leaf-dark: #245F4D;
  --sage: #F1F5EC;      /* page background */
  --mist: #E3ECDB;
  --line: #D3E0CA;
  --marigold: #F2B03D;  /* warm accent */
  --blush: #F6D3C3;
  --muted: #52695F;
  --serif: 'Young Serif', Georgia, serif;
  --bounce: cubic-bezier(.34, 1.56, .64, 1);
}

/* ---------- living background ----------
   Two big layers of soft colour (sage, butter, sky, blush, lavender) drift and turn very slowly,
   so the colours blend into each other. Light specks float upward, and a faint grain makes it
   feel like paper instead of a screen. */
.stApp { background: #F3F6EE; }
.stApp::before, .stApp::after {
  content: ""; position: fixed; inset: -35%; z-index: 0; pointer-events: none;
}
.stApp::before {
  background:
    radial-gradient(26% 28% at 22% 28%, rgba(196, 226, 194, .95), transparent 70%),
    radial-gradient(24% 26% at 78% 20%, rgba(250, 221, 162, .85), transparent 70%),
    radial-gradient(28% 30% at 72% 78%, rgba(193, 223, 236, .80), transparent 70%),
    radial-gradient(22% 24% at 26% 80%, rgba(247, 212, 197, .75), transparent 70%);
  animation: blendA 48s ease-in-out infinite alternate;
}
.stApp::after {
  background:
    radial-gradient(20% 22% at 58% 42%, rgba(224, 216, 243, .60), transparent 70%),
    radial-gradient(18% 20% at 38% 58%, rgba(210, 236, 219, .70), transparent 70%),
    radial-gradient(16% 18% at 84% 56%, rgba(252, 231, 186, .55), transparent 70%);
  animation: blendB 64s ease-in-out infinite alternate;
}
@keyframes blendA {
  0%   { transform: translate(0, 0) rotate(0deg) scale(1); }
  50%  { transform: translate(4%, -3%) rotate(9deg) scale(1.06); }
  100% { transform: translate(-3%, 4%) rotate(-7deg) scale(1.02); } }
@keyframes blendB {
  0%   { transform: translate(0, 0) rotate(0deg) scale(1.05); }
  50%  { transform: translate(-5%, 3%) rotate(-11deg) scale(1); }
  100% { transform: translate(3%, -4%) rotate(13deg) scale(1.08); } }

[data-testid="stAppViewContainer"], [data-testid="stMain"] { background: transparent; position: relative; z-index: 1; }

/* floating light specks: one tiny dot whose shadows are the specks; the copy 100vh lower makes the loop seamless */
[data-testid="stAppViewContainer"]::before {
  content: ""; position: fixed; top: 0; left: 0; width: 4px; height: 4px; border-radius: 50%;
  z-index: -1; pointer-events: none;
  box-shadow:
    8vw 14vh 6px 2px rgba(255,255,255,.9), 22vw 62vh 5px 1px rgba(255,236,190,.9), 37vw 30vh 7px 2px rgba(255,255,255,.8),
    51vw 84vh 5px 1px rgba(255,255,255,.9), 64vw 44vh 6px 2px rgba(255,236,190,.85), 79vw 12vh 5px 1px rgba(255,255,255,.9),
    91vw 70vh 7px 2px rgba(255,255,255,.8), 14vw 92vh 5px 1px rgba(255,236,190,.8), 44vw 6vh 6px 1px rgba(255,255,255,.85),
    72vw 96vh 5px 2px rgba(255,255,255,.8),
    8vw 114vh 6px 2px rgba(255,255,255,.9), 22vw 162vh 5px 1px rgba(255,236,190,.9), 37vw 130vh 7px 2px rgba(255,255,255,.8),
    51vw 184vh 5px 1px rgba(255,255,255,.9), 64vw 144vh 6px 2px rgba(255,236,190,.85), 79vw 112vh 5px 1px rgba(255,255,255,.9),
    91vw 170vh 7px 2px rgba(255,255,255,.8), 14vw 192vh 5px 1px rgba(255,236,190,.8), 44vw 106vh 6px 1px rgba(255,255,255,.85),
    72vw 196vh 5px 2px rgba(255,255,255,.8);
  animation: specks 110s linear infinite;
}
@keyframes specks { to { transform: translateY(-100vh); } }

/* faint paper grain */
[data-testid="stMain"]::before {
  content: ""; position: fixed; inset: 0; z-index: -1; pointer-events: none; opacity: .07;
  background-image: url("__GRAIN__");
}

[data-testid="stHeader"] {
  background: rgba(243, 246, 238, .55); backdrop-filter: blur(14px) saturate(1.2);
  -webkit-backdrop-filter: blur(14px) saturate(1.2);
  border-bottom: 1px solid rgba(211, 224, 202, .7);
}
[data-testid="stDecoration"] { display: none; }
.stMainBlockContainer { max-width: 980px; padding-top: 5.5rem; padding-bottom: 4rem; }

/* ---------- type ---------- */
.stApp h1, .stApp h2, .stApp h3, .stApp h4 { font-family: var(--serif); color: var(--pine); font-weight: 400; letter-spacing: -.005em; }
.stApp p, .stApp li, .stApp label { color: var(--pine); }
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p { color: var(--muted) !important; opacity: 1; }

/* ---------- buttons: lift on hover, squish on press ---------- */
.stButton button, .stFormSubmitButton button {
  border-radius: 999px; min-height: 3.1rem; padding: .55rem 1.5rem;
  font-weight: 700; font-size: 1.02rem;
  transition: background .15s, transform .25s var(--bounce), box-shadow .25s, border-color .15s;
}
.stButton button[kind="primary"] { background: var(--leaf); border-color: var(--leaf); color: #fff;
  box-shadow: 0 6px 16px -8px rgba(47, 122, 99, .7); }
.stButton button[kind="primary"] * { color: #fff !important; }
.stButton button[kind="primary"]:hover { background: var(--leaf-dark); border-color: var(--leaf-dark);
  transform: translateY(-2px); box-shadow: 0 12px 22px -10px rgba(47, 122, 99, .75); }
.stButton button[kind="secondary"] { background: #fff; border: 1.5px solid var(--line); color: var(--pine); }
.stButton button[kind="secondary"]:hover { border-color: var(--leaf); color: var(--leaf); transform: translateY(-2px); }
.stButton button:active { transform: scale(.96); transition-duration: .08s; }
.stButton button:focus-visible { outline: 3px solid var(--marigold); outline-offset: 2px; }

/* ---------- cards rise in when a screen opens ---------- */
[class*="st-key-card_"] {
  background: rgba(255, 255, 255, .8); border: 1px solid rgba(255, 255, 255, .9); border-radius: 24px;
  padding: 1.6rem 1.8rem 1.4rem;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, .7), 0 22px 46px -30px rgba(31, 74, 64, .38);
  animation: rise .6s var(--bounce) both;
}
[class*="st-key-card_"] + [class*="st-key-card_"] { animation-delay: .08s; }
@keyframes rise { from { opacity: 0; transform: translateY(18px) scale(.985); } }
@media (max-width: 640px) { [class*="st-key-card_"] { padding: 1.2rem 1.1rem; border-radius: 20px; } }

/* ---------- answers as big tap-friendly pills that pop when chosen ---------- */
[data-testid="stRadioGroup"] { gap: .5rem; flex-wrap: wrap; }
[data-testid="stRadioOption"] {
  background: #fff; border: 1.5px solid var(--line); border-radius: 999px;
  padding: .5rem 1.15rem; margin: 0; min-height: 2.75rem; cursor: pointer;
  transition: background .15s, border-color .15s, transform .2s var(--bounce);
}
[data-testid="stRadioOption"]:hover { border-color: var(--leaf); transform: translateY(-1px); }
[data-testid="stRadioOption"] > div > div:first-child:not([data-testid]) { display: none; }
[data-testid="stRadioOption"][data-selected="true"] { background: var(--leaf); border-color: var(--leaf);
  animation: pop .35s var(--bounce); }
[data-testid="stRadioOption"][data-selected="true"] p { color: #fff !important; }
[data-testid="stRadioOption"]:has(input:focus-visible) { outline: 3px solid var(--marigold); outline-offset: 2px; }
@keyframes pop { 0% { transform: scale(.9); } 100% { transform: scale(1); } }
.stRadio [data-testid="stWidgetLabel"] p, .stSlider [data-testid="stWidgetLabel"] p,
.stSelectbox [data-testid="stWidgetLabel"] p, .stNumberInput [data-testid="stWidgetLabel"] p {
  font-weight: 600; font-size: 1.02rem;
}
.stRadio { margin-bottom: .35rem; }

/* ---------- home ---------- */
.hero h1 { font-size: clamp(2.4rem, 5.2vw, 3.6rem); line-height: 1.06; margin: 0 0 1rem;
  animation: rise .7s var(--bounce) both; }
.hero-lede { font-size: 1.18rem; line-height: 1.6; color: var(--muted) !important; max-width: 32rem; margin: 0 0 .4rem;
  animation: rise .7s .1s var(--bounce) both; }
.hero-note { color: var(--muted) !important; font-size: .95rem; margin: .2rem 0 0; }
.garden { width: 100%; max-width: 420px; display: block; margin: 0 auto; }

.how { margin-top: 2.5rem; }
.how h2 { font-size: 1.9rem; margin: 0 0 1.1rem; }
.how-steps { list-style: none; padding: 0 !important; margin: 0 !important; display: grid; grid-template-columns: repeat(3, 1fr); gap: 1.4rem; }
.how-steps li { margin: 0 !important; padding: 1.1rem 1.1rem 1.2rem !important; display: flex; gap: .9rem; align-items: flex-start;
  background: rgba(255, 255, 255, .7); border: 1px solid rgba(255, 255, 255, .9); border-radius: 20px;
  transition: transform .3s var(--bounce), box-shadow .3s; }
.how-steps li:hover { transform: translateY(-4px) rotate(-.4deg); box-shadow: 0 16px 30px -22px rgba(31, 74, 64, .5); }
.how-num { flex: none; width: 2.4rem; height: 2.4rem; border-radius: 50%; background: var(--marigold);
  color: var(--pine); font-weight: 700; display: grid; place-items: center; font-size: 1.1rem;
  transition: transform .35s var(--bounce); }
.how-steps li:hover .how-num { transform: scale(1.15) rotate(-8deg); }
.how-steps h3 { font-size: 1.2rem; margin: .2rem 0 .35rem; }
.how-steps p { margin: 0; color: var(--muted) !important; line-height: 1.5; }
@media (max-width: 760px) { .how-steps { grid-template-columns: 1fr; } }

.family { display: flex; gap: 1.2rem; align-items: center; margin-top: 2.4rem; padding: 1.4rem 1.6rem;
  background: rgba(246, 211, 195, .78); border: 1px solid rgba(255, 255, 255, .7); border-radius: 24px; }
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
.st-key-card_promo { margin-top: 2.4rem; }
.promo h2 { font-size: clamp(1.7rem, 3.6vw, 2.2rem); line-height: 1.15; margin: 0 0 .6rem; }
.promo p { margin: 0 0 1rem; line-height: 1.6; color: var(--muted) !important; font-size: 1.08rem; max-width: 30rem; }
.shelf-img { width: 100%; max-width: 400px; display: block; margin: 0 auto; }
.st-key-card_promo .stButton { margin-top: .2rem; }
.st-key-card_garden { padding: 1.2rem 1.4rem 1rem; }
@media (max-width: 640px) { .st-key-card_garden { padding: 1rem .9rem .8rem; } }
.ds-badge { display: inline-flex; align-items: center; gap: .6rem; padding: .4rem 1.1rem .4rem .45rem; border-radius: 999px;
  background: rgba(255, 255, 255, .9); border: 1px solid var(--line); font-size: .95rem; line-height: 1.35; color: var(--pine); }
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
.tracker .now .bar i { width: 100%; background: var(--marigold); animation: fill .7s var(--bounce) both; }
.tracker .now { color: var(--pine); font-weight: 700; }
@keyframes fill { from { width: 0; } }
@media (max-width: 640px) { .tracker li span { display: none; } .tracker li.now span { display: inline; } }
.step-head h1 { font-size: clamp(2rem, 4.5vw, 2.7rem); margin: 0 0 .3rem; animation: rise .5s var(--bounce) both; }
.step-head p { color: var(--muted) !important; font-size: 1.1rem; margin: 0 0 1.2rem; }

/* ---------- result: the next-step card ---------- */
.outcome { display: grid; grid-template-columns: 220px 1fr; gap: 1.6rem; align-items: center;
  border-radius: 28px; padding: 1.8rem 2rem; border: 1px solid rgba(255, 255, 255, .85);
  box-shadow: 0 18px 40px -28px rgba(31, 74, 64, .35); animation: rise .7s var(--bounce) both; }
.outcome img { width: 100%; display: block; }
.outcome .eyebrow { margin: 0 0 .25rem; color: var(--muted) !important; font-size: 1rem; }
.outcome h1 { font-size: clamp(2rem, 4.6vw, 2.6rem); line-height: 1.1; margin: 0 0 .7rem; }
.outcome p { line-height: 1.55; margin: 0 0 .9rem; font-size: 1.08rem; }
.outcome .when { display: inline-flex; align-items: center; gap: .5rem; background: rgba(255,255,255,.8);
  border: 1px solid var(--line); border-radius: 999px; padding: .55rem 1rem; font-weight: 700; font-size: 1rem; }
.outcome .when b { width: .7rem; height: .7rem; border-radius: 50%; background: currentColor; display: inline-block;
  animation: pulse 2.4s ease-in-out infinite; }
@keyframes pulse { 0%, 100% { opacity: 1; transform: scale(1); } 50% { opacity: .45; transform: scale(.7); } }
.outcome.keep  { background: linear-gradient(135deg, rgba(255,255,255,.82) 40%, rgba(226,241,230,.82)); }
.outcome.watch { background: linear-gradient(135deg, rgba(255,255,255,.82) 40%, rgba(252,239,210,.82)); }
.outcome.doctor{ background: linear-gradient(135deg, rgba(255,255,255,.82) 40%, rgba(225,238,244,.82)); }
@media (max-width: 700px) { .outcome { grid-template-columns: 1fr; padding: 1.4rem; text-align: center; }
  .outcome img { max-width: 200px; margin: 0 auto; } }

.noticed { list-style: none; padding: 0 !important; margin: .2rem 0 0 !important; display: flex; flex-direction: column; gap: .6rem; }
.noticed li { margin: 0 !important; display: flex; gap: .75rem; align-items: flex-start; padding: .75rem .9rem;
  background: var(--sage); border-radius: 14px; line-height: 1.45;
  animation: rise .45s var(--bounce) both; }
.noticed li:nth-child(2) { animation-delay: .06s; } .noticed li:nth-child(3) { animation-delay: .12s; }
.noticed li:nth-child(4) { animation-delay: .18s; } .noticed li:nth-child(5) { animation-delay: .24s; }
.noticed li:nth-child(n+6) { animation-delay: .3s; }
.noticed li::before { content: ""; flex: none; width: .65rem; height: .65rem; margin-top: .42rem; border-radius: 50%; background: var(--marigold); }
.noticed-none { background: var(--sage); border-radius: 14px; padding: .9rem 1rem; margin: .2rem 0 0; }

/* ---------- games ---------- */
.st-key-mm_grid button { min-height: 4.6rem; font-size: 2rem; border-radius: 18px; }
.st-key-mm_grid button:hover { transform: translateY(-3px) rotate(-2deg); }
[data-testid="stButtonGroup"] button { transition: transform .25s var(--bounce); }
[data-testid="stButtonGroup"] button:hover { transform: translateY(-2px); }

/* ---------- people who prefer less movement ---------- */
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation: none !important; transition: none !important; }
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
GARDEN_IMG = _as_img(_GARDEN, "garden", "A potted plant growing and flowering, with a butterfly flying past")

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
FAMILY_IMG = _as_img(_FAMILY, "", "A grandmother and grandson waving")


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


def steps_html(titles, current):
    """The progress tracker above each check-in step, with a plant that grows each step."""
    items = []
    for i, title in enumerate(titles):
        state = "done" if i < current else "now" if i == current else "todo"
        label = f"Step {i + 1} of {len(titles)}: {title}" if i == current else title
        items.append(f'<li class="{state}"><div class="bar"><i></i></div><span>{label}</span></li>')
    plant = _as_img(_sprout(current + 1, len(titles)), "", f"Your plant, stage {current + 1} of {len(titles)}")
    return f'<div class="growbar">{plant}<ol class="tracker" aria-label="Check-in progress">{"".join(items)}</ol></div>'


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


OUTCOMES = {
    "keep": {
        "title": "Keep it up",
        "colour": "#2F7A63",
        "message": "Your answers don't show the early signs we look for. Keep your habits going.",
        "when": "Check in again in 6 months",
        "alt": "A flowering plant with sparkles",
    },
    "watch": {
        "title": "Worth keeping an eye on",
        "colour": "#9A6510",
        "message": "A few answers are worth watching. Try the ideas below, and mention memory at your next check-up.",
        "when": "Check in again in 3 months",
        "alt": "A plant being watered",
    },
    "doctor": {
        "title": "Worth a chat with a doctor",
        "colour": "#2C6680",
        "message": "Some answers match early signs doctors like to check. That isn't a diagnosis, and many causes can be treated.",
        "when": "Book a visit in the next few weeks",
        "alt": "A plant next to a gently beating heart",
    },
}


def outcome_html(kind):
    o = OUTCOMES[kind]
    art = _as_img(_outcome_svg(kind), "", o["alt"])
    return f"""
<div class="outcome {kind}">
  {art}
  <div>
    <p class="eyebrow">Your next step</p>
    <h1 style="color:{o['colour']}">{o['title']}</h1>
    <p>{o['message']}</p>
    <span class="when" style="color:{o['colour']}"><b></b>{o['when']}</span>
  </div>
</div>"""


def noticed_html(items):
    if not items:
        return '<p class="noticed-none">Nothing in your answers stood out.</p>'
    return '<ul class="noticed">' + "".join(f"<li>{t}</li>" for t in items) + "</ul>"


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


SHELF_IMG = _as_img(_shelf_svg(), "shelf-img", "A shelf of potted flowers: a daisy, a tulip, a sunflower and lavender")
