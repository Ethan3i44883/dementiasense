# Brain games for DementiaSense, plus the daily streak (shown as a garden).
# The games are OPTIONAL daily activities. They are not proven treatments.
#
# HOW THE STREAK IS SAVED
# - Guests: the days played are saved in their own browser (localStorage), under GUEST_KEY.
# - Signed-in profiles: the days are saved in the account's database, so they show on any device.
#
# HOW THE GAMES REPORT A RESULT
# Speed Spotter and 2-Back run as small web pages (they need exact timing). When one ends, it sends
# a message to the app. A tiny invisible "listener" component hears it and hands it to Python,
# which saves the score for signed-in profiles. Word Puzzle and Memory Match run in Python already.

import base64
import json
import random
import unicodedata
from datetime import date

import streamlit as st

import web
from i18n import current, rtl, t
from style import GARDEN_PLANTS, potted_svg, theme_colours

GAMES = ["speed", "words", "memory", "nback"]
GUEST_KEY = "dementiasense_garden_v1"


# ---------------------------------------------------------------------------
# SHARED PIECES
# ---------------------------------------------------------------------------
# Saves "played today" in the browser (guests) and tells the app a game finished.
MARK_PLAYED_JS = """
function dsMarkPlayed(game, value, detail) {
  var ok = false;
  try {
    var d = new Date();
    var today = d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
    var key = "__KEY__";
    if (key) {
      var data = JSON.parse(localStorage.getItem(key) || "{}");
      data.days = data.days || [];
      if (data.days.indexOf(today) < 0) { data.days.push(today); data.grewOn = today; }
      data.plays = (data.plays || 0) + 1;
      data.lastGame = game;
      localStorage.setItem(key, JSON.stringify(data));
    }
    ok = true;
    if (window.parent && window.parent !== window) {
      window.parent.postMessage({dsGameResult: {game: game, value: value, detail: detail || {}, day: today}}, "*");
    }
  } catch (e) {}
  return ok;
}
"""

# Streak maths shared by the garden and the home-page badge
STATS_JS = """
function ymd(d) { return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0"); }
function shift(d, n) { const x = new Date(d.getFullYear(), d.getMonth(), d.getDate()); x.setDate(x.getDate() + n); return x; }
// streak = days in a row ending today (or ending yesterday, if today's game isn't done yet)
// best = longest run ever, total = every day played (plants grow from the total, so a missed day never takes one away)
function stats(days) {
  const set = new Set(days);
  const now = new Date(), today = ymd(now), yesterday = ymd(shift(now, -1));
  let streak = 0;
  let cur = set.has(today) ? shift(now, 0) : (set.has(yesterday) ? shift(now, -1) : null);
  while (cur && set.has(ymd(cur))) { streak++; cur = shift(cur, -1); }
  let best = 0, run = 0, prev = null;
  [...set].sort().forEach(s => {
    const [y, m, dd] = s.split("-").map(Number); const d = new Date(y, m - 1, dd);
    run = (prev && ymd(shift(prev, 1)) === s) ? run + 1 : 1; best = Math.max(best, run); prev = d;
  });
  return { streak, best, total: set.size, playedToday: set.has(today), today, set };
}
"""


def _vars_css(theme):
    c = theme_colours(theme)
    names = ["bg", "ink", "muted", "leaf", "leaf_dark", "on_leaf", "mist", "line", "accent", "on_accent", "solid"]
    return ":root { " + " ".join(f"--{n.replace('_', '-')}: {c[n]};" for n in names) + " }"


def _fill(template, **values):
    for name, value in values.items():
        template = template.replace(f"__{name}__", value)
    return template


# The listener: hears "game finished" messages from the game frames and passes them to Python
_LISTENER = st.components.v2.component("ds_game_listener", js="""
export default function (component) {
  const { setTriggerValue } = component;
  const onMessage = (event) => {
    const data = event && event.data;
    if (data && data.dsGameResult) setTriggerValue("result", data.dsGameResult);
  };
  window.addEventListener("message", onMessage);
  return () => window.removeEventListener("message", onMessage);
}
""")


def listen_for_results():
    box = st.session_state.get("_script_box") or st
    with box:
        result = _LISTENER(key="ds_game_listener", on_result_change=lambda: None)
    return result.result if result is not None else None


# ---------------------------------------------------------------------------
# THE PAGE
# ---------------------------------------------------------------------------
def show_games(theme, profile, days, celebrate, record, best):
    """profile: the signed-in profile (or None for guests). days: its play days.
    record(game, value, detail): saves a finished game for signed-in profiles; returns True if the
    garden should celebrate. best: {game: "Your best..." line} for signed-in profiles."""
    st.html(f'<div class="step-head"><h1>{t("games_title")}</h1><p>{t("games_sub")}</p></div>')

    finished = listen_for_results()
    if finished and profile and isinstance(finished, dict) and finished.get("game") in GAMES:
        value = finished.get("value")
        record(finished["game"], value if isinstance(value, (int, float)) else None, finished.get("detail") or {})
        st.rerun()

    if profile:
        st.markdown(t("playing_as", name=profile["name"]))
    with st.container(key="card_garden"):
        st.iframe(garden_html(theme, days if profile else None, celebrate), height="content")

    choice = st.segmented_control(t("pick_game"), GAMES, format_func=lambda g: t(f"game_{g}"),
                                  default="speed", required=True, key="game_choice",
                                  label_visibility="collapsed")
    with st.container(key="card_game"):
        key = "" if profile else GUEST_KEY
        if choice == "speed":
            speed_spotter(theme, key)
        elif choice == "words":
            word_puzzle(profile, record)
        elif choice == "memory":
            memory_match(profile, record)
        else:
            two_back(theme, key)
        if profile and best.get(choice):
            st.html(f'<p class="best-line">{best[choice]}</p>')
        elif not profile:
            st.caption(t("guest_scores"))


def guest_played(game):
    """Mark today as played in a guest's browser (for the games that run in Python)."""
    web.run_js(_fill(MARK_PLAYED_JS, KEY=GUEST_KEY) + f" dsMarkPlayed('{game}', null, null);")


# ---------------------------------------------------------------------------
# THE STREAK GARDEN
# ---------------------------------------------------------------------------
def _plants_json():
    names = t("plants")
    return json.dumps([{"name": names.get(name, name), "need": need, "svg": potted_svg(drawing)}
                       for name, need, drawing in GARDEN_PLANTS])


def garden_html(theme, account_days, celebrate):
    """account_days is a list of days for a signed-in profile, or None for a guest (browser storage)."""
    return _fill(GARDEN_HTML, VARS=_vars_css(theme), DIR="rtl" if rtl() else "ltr", STATS=STATS_JS,
                 KEY=GUEST_KEY, PLANTS=_plants_json(), T=json.dumps(t("garden_js")),
                 DAYS=json.dumps(account_days) if account_days is not None else "null",
                 CELEBRATE="true" if celebrate else "false")


GARDEN_HTML = """
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Young+Serif&family=Atkinson+Hyperlegible+Next:wght@400;700&display=swap">
<style>
  __VARS__
  html, body { margin: 0; background: transparent; }
  body { font-family: 'Atkinson Hyperlegible Next', system-ui, sans-serif; color: var(--ink); }
  .g { position: relative; overflow: hidden; padding: 2px 2px 6px; }
  .head { display: flex; flex-wrap: wrap; gap: 14px 24px; align-items: center; justify-content: space-between; }
  h2 { font-family: 'Young Serif', Georgia, serif; font-weight: 400; font-size: 28px; margin: 0 0 4px; }
  .sub { margin: 0; color: var(--muted); font-size: 16px; }
  .streak { display: flex; align-items: center; gap: 14px; }
  .drop { width: 66px; height: 66px; border-radius: 50%; flex: none; display: grid; place-items: center;
          background: radial-gradient(circle at 35% 30%, #FFFFFF, #E3F1F7 60%, #C3DEEA);
          box-shadow: 0 10px 22px -14px rgba(44, 102, 128, .8); }
  .drop svg { width: 28px; height: 34px; }
  .drop.dry { background: radial-gradient(circle at 35% 30%, #FFFFFF, #EEF1EA 60%, #DDE4D6); box-shadow: none; }
  .num { font-family: 'Young Serif', Georgia, serif; font-size: 46px; line-height: 1; }
  .lab { font-size: 15px; color: var(--muted); }
  .week { display: flex; gap: 6px; margin-top: 18px; flex-wrap: wrap; }
  .day { display: flex; flex-direction: column; align-items: center; gap: 6px; font-size: 13px; color: var(--muted); min-width: 40px; }
  .dot { width: 32px; height: 32px; border-radius: 50%; background: var(--mist); display: grid; place-items: center; transition: background .4s; }
  .dot svg { width: 16px; height: 16px; opacity: 0; }
  .day.on .dot { background: var(--leaf); }
  .day.on .dot svg { opacity: 1; }
  .day.today { color: var(--ink); font-weight: 700; }
  .day.today .dot { box-shadow: 0 0 0 3px var(--accent); }
  .sr { position: absolute; left: -9999px; }
  .status { margin: 16px 0 0; padding: 12px 14px; border-radius: 14px; background: var(--mist); font-size: 16px; line-height: 1.45; }
  .chips { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 10px; }
  .chip { font-size: 14px; padding: 6px 12px; border-radius: 999px; background: var(--solid); border: 1px solid var(--line); }
  .shelf { display: grid; grid-template-columns: repeat(auto-fit, minmax(98px, 1fr)); gap: 10px; margin-top: 16px; }
  .pl { display: flex; flex-direction: column; align-items: center; gap: 2px; padding: 10px 6px; border-radius: 18px;
        background: var(--solid); border: 1px solid var(--line); text-align: center; }
  .pl svg { width: 76px; height: 91px; }
  .pl .nm { font-weight: 700; font-size: 14px; }
  .pl .rq { font-size: 13px; color: var(--muted); }
  .pl.locked svg { filter: grayscale(1) opacity(.3); }
  .pl.locked .nm { color: var(--muted); font-weight: 400; }
  .pl .plant { transform-box: view-box; transform-origin: 50px 88px; animation: sway 6s ease-in-out infinite; }
  .pl:nth-child(2) .plant { animation-delay: -1.2s; } .pl:nth-child(3) .plant { animation-delay: -2.4s; }
  .pl:nth-child(4) .plant { animation-delay: -3.6s; } .pl:nth-child(5) .plant { animation-delay: -4.8s; }
  .pl:nth-child(6) .plant { animation-delay: -.6s; }
  .pl.locked .plant { animation: none; }
  .pl.new { animation: bloom 1.2s cubic-bezier(.34, 1.56, .64, 1) both;
            box-shadow: 0 0 0 3px var(--accent), 0 16px 30px -16px var(--accent); }
  .next { margin-top: 16px; }
  .nt { font-size: 15px; margin: 0 0 8px; }
  .bar { height: 10px; border-radius: 999px; background: var(--mist); overflow: hidden; }
  .bar i { display: block; height: 100%; width: 0; border-radius: 999px;
           background: linear-gradient(90deg, var(--leaf), var(--leaf-dark)); transition: width 1.4s cubic-bezier(.34, 1.56, .64, 1); }
  [dir="rtl"] .bar i { margin-left: auto; }
  .kind { font-size: 14px; color: var(--muted); margin: 14px 0 0; line-height: 1.45; }
  .toast { position: absolute; left: 50%; top: 8px; transform: translate(-50%, -160%); z-index: 6;
           background: var(--ink); color: var(--bg); padding: 12px 20px; border-radius: 16px; font-weight: 700; font-size: 17px;
           text-align: center; max-width: 88%; box-shadow: 0 18px 34px -18px rgba(0, 0, 0, .6);
           transition: transform .7s cubic-bezier(.34, 1.56, .64, 1); }
  .toast small { display: block; font-weight: 400; font-size: 14px; opacity: .9; margin-top: 2px; }
  .toast.show { transform: translate(-50%, 0); }
  .petal { position: absolute; top: -24px; width: 12px; height: 16px; border-radius: 60% 0 60% 0; z-index: 5;
           pointer-events: none; animation: fall 3.4s ease-in forwards; }
  @keyframes fall { to { transform: translate(var(--dx), 560px) rotate(var(--rot)); opacity: 0; } }
  @keyframes sway { 0%, 100% { transform: rotate(-2.5deg); } 50% { transform: rotate(2.5deg); } }
  @keyframes bloom { 0% { transform: scale(.6); } 60% { transform: scale(1.08); } 100% { transform: scale(1); } }
  @media (max-width: 520px) { .num { font-size: 40px; } h2 { font-size: 24px; } .day { min-width: 34px; } .dot { width: 28px; height: 28px; }
    .shelf { grid-template-columns: repeat(3, 1fr); gap: 8px; } .pl { padding: 8px 4px; border-radius: 16px; }
    .pl svg { width: 58px; height: 70px; } .pl .nm { font-size: 13px; } .pl .rq { font-size: 12px; } }
  @media (prefers-reduced-motion: reduce) { * { animation: none !important; transition: none !important; } .petal { display: none; } }
</style>
<div class="g" id="g" dir="__DIR__">
  <div class="toast" id="toast" role="status" aria-live="polite"></div>
  <div class="head">
    <div><h2 id="title"></h2><p class="sub" id="sub"></p></div>
    <div class="streak">
      <div class="drop" id="drop"><svg viewBox="0 0 28 34" aria-hidden="true"><path d="M14 2 C 9 10 3 16 3 22 a11 11 0 0 0 22 0 C 25 16 19 10 14 2 Z" fill="#5E9BB2"/><path d="M8.5 22.5 a5.5 5.5 0 0 0 5 5.4" stroke="#FFFFFF" stroke-width="2.2" fill="none" stroke-linecap="round" opacity=".8"/></svg></div>
      <div><div class="num" id="num">0</div><div class="lab" id="lab"></div></div>
    </div>
  </div>
  <div class="week" id="week"></div>
  <div class="status" id="status"></div>
  <div class="chips" id="chips"></div>
  <div class="shelf" id="shelf"></div>
  <div class="next" id="next"></div>
  <p class="kind" id="kind"></p>
</div>
<script>
const KEY = "__KEY__";
const PLANTS = __PLANTS__;
const T = __T__;
const ACCOUNT_DAYS = __DAYS__;          // null for guests
const CELEBRATE_NOW = __CELEBRATE__;    // signed-in profiles: a new day was just saved
const CHECK = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3.5 8.5 L6.8 11.5 L12.5 4.5" stroke="#FFFFFF" stroke-width="2.4" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>';
__STATS__
const fmt = (s, v) => s.replace(/\\{(\\w+)\\}/g, (m, k) => (k in v ? v[k] : m));
document.getElementById("title").textContent = T.title;
document.getElementById("sub").textContent = T.sub;
document.getElementById("lab").textContent = T.streak;
document.getElementById("kind").textContent = T.kind;
document.getElementById("week").setAttribute("aria-label", T.week);

let storageWorks = true;
function load() {
  if (ACCOUNT_DAYS) return { days: ACCOUNT_DAYS };
  try { localStorage.setItem(KEY + "_test", "1"); localStorage.removeItem(KEY + "_test");
        return JSON.parse(localStorage.getItem(KEY) || "{}"); }
  catch (e) { storageWorks = false; return {}; }
}
function save(data) { if (!ACCOUNT_DAYS) { try { localStorage.setItem(KEY, JSON.stringify(data)); } catch (e) {} } }

function render(newPlant) {
  const data = load(), s = stats(data.days || []);
  document.getElementById("num").textContent = s.streak;
  document.getElementById("drop").classList.toggle("dry", !s.playedToday);
  const now = new Date();
  let week = "";
  for (let i = 6; i >= 0; i--) {
    const d = shift(now, -i), on = s.set.has(ymd(d));
    week += '<div class="day' + (on ? " on" : "") + (i === 0 ? " today" : "") + '"><div class="dot">' + CHECK +
            '</div><span>' + (i === 0 ? T.today : T.days[d.getDay()]) + '</span><span class="sr">' + (on ? T.played : T.notPlayed) + '</span></div>';
  }
  document.getElementById("week").innerHTML = week;

  let status;
  if (!storageWorks) status = T.noStorage;
  else if (s.total === 0) status = T.first;
  else if (s.playedToday) status = T.today_done;
  else if (s.streak > 0) status = fmt(T.keep, {n: s.streak});
  else status = T.back;
  document.getElementById("status").textContent = status;
  document.getElementById("chips").innerHTML = s.total === 0 ? "" :
    '<span class="chip">' + fmt(T.best, {n: s.best}) + '</span><span class="chip">' + fmt(T.total, {n: s.total}) + '</span>';

  let shelf = "";
  PLANTS.forEach(p => {
    const grown = s.total >= p.need;
    shelf += '<div class="pl' + (grown ? "" : " locked") + (newPlant === p.name ? " new" : "") + '">' + p.svg +
             '<div class="nm">' + p.name + '</div><div class="rq">' + (grown ? T.grown : fmt(T.dayN, {n: p.need})) + '</div></div>';
  });
  document.getElementById("shelf").innerHTML = shelf;

  const upcoming = PLANTS.find(p => p.need > s.total);
  const prevNeed = PLANTS.filter(p => p.need <= s.total).reduce((m, p) => Math.max(m, p.need), 0);
  if (upcoming) {
    const pct = Math.round(100 * (s.total - prevNeed) / (upcoming.need - prevNeed));
    document.getElementById("next").innerHTML = '<p class="nt"></p><div class="bar"><i id="bar"></i></div>';
    document.querySelector(".nt").textContent = fmt(T.next, {plant: upcoming.name, d: upcoming.need, t: s.total});
    requestAnimationFrame(() => requestAnimationFrame(() => { document.getElementById("bar").style.width = Math.max(pct, 3) + "%"; }));
  } else {
    document.getElementById("next").innerHTML = '<p class="nt"></p><div class="bar"><i style="width:100%"></i></div>';
    document.querySelector(".nt").textContent = T.all;
  }
}

function petals() {
  const g = document.getElementById("g"), colours = ["#F6C7B3", "#F2B03D", "#9FCDB3", "#C9B8E8", "#FFFFFF", "#EC8A9C"];
  for (let i = 0; i < 26; i++) {
    const el = document.createElement("i");
    el.className = "petal";
    el.style.left = (Math.random() * 100) + "%";
    el.style.background = colours[i % colours.length];
    el.style.animationDelay = (Math.random() * .7) + "s";
    el.style.setProperty("--dx", (Math.random() * 120 - 60) + "px");
    el.style.setProperty("--rot", (Math.random() * 540 - 270) + "deg");
    g.appendChild(el);
    setTimeout(() => el.remove(), 4500);
  }
}

function celebrate() {
  const s = stats(load().days || []);
  const grownNow = PLANTS.find(p => p.need === s.total);
  render(grownNow ? grownNow.name : null);
  const toast = document.getElementById("toast");
  const title = s.total === 1 ? T.toastFirst : grownNow ? fmt(T.toastPlant, {plant: grownNow.name}) : T.toastWater;
  const sub = s.total === 1 ? T.toastFirstSub : fmt(T.toastSub, {n: s.streak});
  toast.innerHTML = "<span></span><small></small>";
  toast.firstChild.textContent = title; toast.lastChild.textContent = sub;
  toast.classList.add("show");
  setTimeout(() => toast.classList.remove("show"), 4200);
  petals();
}

function maybeCelebrate() {
  if (ACCOUNT_DAYS) { if (CELEBRATE_NOW) { celebrate(); return true; } return false; }
  const data = load(), s = stats(data.days || []);
  if (!data.grewOn || data.grewOn !== s.today || data.celebrated === s.today) return false;
  celebrate();
  data.celebrated = s.today;
  save(data);
  return true;
}

render(null);
maybeCelebrate();
if (!ACCOUNT_DAYS) window.addEventListener("storage", e => { if (e.key === KEY) { if (!maybeCelebrate()) render(null); } });
document.addEventListener("visibilitychange", () => { if (!document.hidden) render(null); });
</script>
"""


# ---------------------------------------------------------------------------
# THE HOME-PAGE STREAK BADGE
# ---------------------------------------------------------------------------
_DROP = base64.b64encode(
    b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 28 34"><path d="M14 2 C 9 10 3 16 3 22 '
    b'a11 11 0 0 0 22 0 C 25 16 19 10 14 2 Z" fill="#5E9BB2"/></svg>').decode()


def _badge_box(text_html):
    return (f'<div class="ds-badge"><span class="ds-drop-wrap"><img class="ds-drop" alt="" '
            f'src="data:image/svg+xml;base64,{_DROP}"></span><span id="ds-badge-text">{text_html}</span></div>')


def garden_badge(stats=None):
    """stats: streak numbers for a signed-in profile, or None for a guest (read from the browser)."""
    if stats is not None:
        if stats["total"] == 0:
            text = t("badge_first")
        elif stats["played_today"]:
            text = t("badge_today", n=stats["streak"])
        elif stats["streak"] > 0:
            text = t("badge_keep", n=stats["streak"])
        else:
            text = t("badge_wait")
        st.html(_badge_box(text))
        return
    strings = {k: t(k) for k in ("badge_first", "badge_today", "badge_keep", "badge_wait")}
    st.html(_badge_box(strings["badge_first"]) + "<script>" + _fill("""
(function () {
__STATS__
  const T = __T__;
  function show() {
    const el = document.getElementById("ds-badge-text");
    if (!el || document.hidden) return;
    let days = [];
    try { days = (JSON.parse(localStorage.getItem("__KEY__") || "{}").days) || []; } catch (e) {}
    const s = stats(days);
    // Built with textContent: Streamlit's HTML cleaner deletes scripts that contain tags in strings
    if (s.total === 0) el.textContent = T.badge_first;
    else if (s.playedToday) el.textContent = T.badge_today.replace("{n}", s.streak);
    else if (s.streak > 0) el.textContent = T.badge_keep.replace("{n}", s.streak);
    else el.textContent = T.badge_wait;
  }
  if (window.__dsBadge) {
    window.removeEventListener("storage", window.__dsBadge);
    document.removeEventListener("visibilitychange", window.__dsBadge);
  }
  window.__dsBadge = show;
  window.addEventListener("storage", show);
  document.addEventListener("visibilitychange", show);
  show(); setTimeout(show, 300);
})();
""", STATS=STATS_JS, KEY=GUEST_KEY, T=json.dumps(strings)) + "</script>", unsafe_allow_javascript=True)


# Shared look for the two games that run as small web pages
GAME_CSS = """
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Atkinson+Hyperlegible+Next:wght@400;700&display=swap">
<style>
  __VARS__
  body { margin: 0; font-family: 'Atkinson Hyperlegible Next', system-ui, sans-serif; color: var(--ink); }
  .wrap { text-align: center; padding: 6px 0; }
  button { font: inherit; font-weight: 700; border-radius: 999px; cursor: pointer;
           transition: transform .25s cubic-bezier(.34, 1.56, .64, 1), background .15s; }
  button:active { transform: scale(.95); }
  .main-btn { font-size: 18px; padding: 12px 30px; background: var(--leaf); color: var(--on-leaf); border: 0; }
  .main-btn:hover { background: var(--leaf-dark); transform: translateY(-2px); }
  .soft-btn { background: var(--solid); border: 2px solid var(--line); color: var(--ink); }
  .soft-btn:hover { border-color: var(--leaf); }
  button:focus-visible { outline: 3px solid var(--accent); outline-offset: 2px; }
  .msg { font-size: 18px; min-height: 54px; margin: 14px 0 10px; line-height: 1.4; }
  .water { color: var(--leaf); font-weight: 700; }
  @media (prefers-reduced-motion: reduce) { * { animation: none !important; transition: none !important; } }
</style>
<script>__MARK__
const T = __T__;
const fmt = (s, v) => s.replace(/\\{(\\w+)\\}/g, (m, k) => (k in v ? v[k] : m));
</script>
"""


def _game_page(template, theme, key, strings, **extra):
    head = _fill(GAME_CSS, VARS=_vars_css(theme), MARK=_fill(MARK_PLAYED_JS, KEY=key), T=json.dumps(strings))
    return f'<div dir="{"rtl" if rtl() else "ltr"}">' + head + _fill(template, **extra) + "</div>"


# ---------------------------------------------------------------------------
# GAME 1: SPEED SPOTTER (speed-of-processing training)
# ---------------------------------------------------------------------------
def speed_spotter(theme, key):
    st.markdown(f"### {t('game_speed')}")
    st.markdown(t("speed_intro"))
    st.caption(t("speed_note"))
    st.iframe(_game_page(SPEED_SPOTTER_HTML, theme, key, t("speed_js")), height=560)


SPEED_SPOTTER_HTML = """
<div class="wrap" dir="ltr">
  <div id="board" style="position:relative;width:340px;height:340px;margin:0 auto;border-radius:28px;
       background:radial-gradient(circle at 50% 45%,var(--solid) 0,var(--mist) 70%);border:1px solid var(--line)"></div>
  <p id="msg" class="msg"></p>
  <div id="vehicles" style="display:none">
    <button class="v soft-btn" data-v="🚗">🚗</button> <button class="v soft-btn" data-v="🚚">🚚</button>
  </div>
  <button id="start" class="main-btn"></button>
</div>
<style>
 .v{font-size:40px;padding:6px 22px;margin:4px}
 .spot{position:absolute;width:44px;height:44px;border-radius:50%;background:var(--mist);display:flex;
       align-items:center;justify-content:center;font-size:28px;cursor:default;transition:background .2s,transform .2s}
 .spot.pick{cursor:pointer;background:color-mix(in srgb,var(--accent) 45%,var(--solid))}
 .spot.pick:hover{background:var(--accent);transform:scale(1.1)}
 #center{position:absolute;left:140px;top:140px;width:60px;height:60px;display:flex;align-items:center;
         justify-content:center;font-size:46px}
</style>
<script>
const board=document.getElementById('board'), msg=document.getElementById('msg');
const vehicles=document.getElementById('vehicles'), startBtn=document.getElementById('start');
msg.textContent=T.ready; startBtn.textContent=T.start;
const center=document.createElement('div'); center.id='center'; board.appendChild(center);
const spots=[];
for(let i=0;i<8;i++){
  const a=i*Math.PI/4, s=document.createElement('div'); s.className='spot';
  s.style.left=(148+130*Math.cos(a))+'px'; s.style.top=(148+130*Math.sin(a))+'px';
  s.onclick=()=>pickSpot(i); board.appendChild(s); spots.push(s);
}
let ms=500, round=0, streak=0, best=null, correctCount=0, target, vehicle, chosenV=null, phase='idle';
const ROUNDS=20;
function clearBoard(){ center.textContent=''; spots.forEach(s=>{s.textContent='';s.classList.remove('pick');}); }
function nextRound(){
  if(round>=ROUNDS){ finish(); return; }
  round++; chosenV=null; clearBoard(); phase='show';
  msg.textContent=fmt(T.round,{r:round,n:ROUNDS});
  target=Math.floor(Math.random()*8); vehicle=Math.random()<0.5?'🚗':'🚚';
  setTimeout(()=>{
    center.textContent=vehicle; spots[target].textContent='⭐';
    setTimeout(()=>{
      clearBoard(); center.textContent='▒'; spots.forEach(s=>s.textContent='▒');   // mask
      setTimeout(()=>{ clearBoard(); phase='vehicle'; vehicles.style.display='block'; msg.textContent=T.which; },250);
    }, ms);
  }, 700);
}
document.querySelectorAll('.v').forEach(b=>b.onclick=()=>{
  if(phase!=='vehicle')return; chosenV=b.dataset.v; vehicles.style.display='none'; phase='spot';
  spots.forEach(s=>s.classList.add('pick')); msg.textContent=T.where;
});
function pickSpot(i){
  if(phase!=='spot')return; phase='wait';
  const ok=(chosenV===vehicle)&&(i===target);
  if(ok){ correctCount++; streak++; if(best===null||ms<best)best=ms;
          if(streak>=2){ ms=Math.max(17,Math.round(ms*0.8)); streak=0; } }
  else  { streak=0; ms=Math.min(1000,Math.round(ms*1.25)); }
  msg.textContent=(ok?T.correct:T.wrong)+'  '+fmt(T.next,{ms:ms});
  setTimeout(nextRound,1100);
}
function finish(){
  phase='idle'; clearBoard(); startBtn.style.display='inline-block'; startBtn.textContent=T.again;
  const saved = dsMarkPlayed('speed', best, {correct: correctCount, rounds: ROUNDS});
  msg.innerHTML=''; const a=document.createElement('div'); a.textContent=fmt(T.done,{c:correctCount,n:ROUNDS});
  const b=document.createElement('div'); b.textContent=T.fastest+' '+(best===null?'-':best+' ms'); msg.append(a,b);
  if(saved){ const c=document.createElement('div'); c.className='water'; c.textContent=T.saved; msg.append(c); }
  ms=best?Math.round(best*1.25):500; round=0; correctCount=0;
}
startBtn.onclick=()=>{ startBtn.style.display='none'; best=null; nextRound(); };
</script>
"""


# ---------------------------------------------------------------------------
# GAME 2: WORD PUZZLE (a new set of 3 scrambled words every day, in the visitor's language)
# ---------------------------------------------------------------------------
def _norm(text):
    """Compare answers kindly: ignore spaces, capitals and accents."""
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    for a, b in (("ة", "ه"), ("ى", "ي"), ("ـ", "")):
        text = text.replace(a, b)
    return "".join(text.split()).casefold()


def _today():
    return st.session_state.get("today") or date.today().isoformat()


def word_puzzle(profile, record):
    st.markdown(f"### {t('game_words')}")
    st.markdown(t("words_intro"))
    st.caption(t("words_note"))

    today = _today()
    rnd = random.Random(date.fromisoformat(today).toordinal() * 7 + len(current()))
    todays = rnd.sample(t("word_list"), 3)
    solved = 0
    for n, item in enumerate(todays):
        units = list(item) if isinstance(item, (list, tuple)) else list(item)
        answer = "".join(units)
        mixed = units[:]
        for _ in range(20):
            rnd.shuffle(mixed)
            if mixed != units:
                break
        st.html(f'<p class="scramble" dir="auto" style="font-family:var(--serif);font-size:2rem;letter-spacing:.3em;'
                f'color:var(--ink);margin:.8rem 0 .2rem">{" ".join(mixed)}</p>')
        guess = st.text_input(t("words_answer", n=n + 1), key=f"word_{current()}_{n}")
        if guess.strip():
            if _norm(guess) == _norm(answer):
                solved += 1
                st.success(t("words_correct"))
            else:
                st.warning(t("words_hint", first=units[0]))

    if solved == 3:
        st.success(t("words_done"))
        done_key = f"words_recorded_{today}"
        if not st.session_state.get(done_key):
            st.session_state[done_key] = True
            if profile:
                record("words", 1, {})
                st.rerun()
            else:
                guest_played("words")


# ---------------------------------------------------------------------------
# GAME 3: MEMORY MATCH (find the 8 pairs)
# ---------------------------------------------------------------------------
EMOJIS = ["🍎", "🌻", "🐢", "🎵", "⚽", "🚲", "☕", "🌙"]


def new_memory_game():
    deck = EMOJIS * 2
    random.shuffle(deck)
    st.session_state.mm = {"deck": deck, "up": [], "matched": set(), "moves": 0, "recorded": False}


def flip(i):
    g = st.session_state.mm
    if len(g["up"]) == 2:          # two non-matching cards are showing - turn them back over
        g["up"] = []
    if i in g["matched"] or i in g["up"]:
        return
    g["up"].append(i)
    if len(g["up"]) == 2:
        g["moves"] += 1
        a, b = g["up"]
        if g["deck"][a] == g["deck"][b]:
            g["matched"].update([a, b])
            g["up"] = []


def memory_match(profile, record):
    st.markdown(f"### {t('game_memory')}")
    st.markdown(t("memory_intro"))
    st.caption(t("memory_note"))
    if "mm" not in st.session_state:
        new_memory_game()
    g = st.session_state.mm

    with st.container(key="mm_grid"):
        for r in range(4):
            cols = st.columns(4)
            for c in range(4):
                i = r * 4 + c
                face = g["deck"][i] if (i in g["matched"] or i in g["up"]) else "🌿"
                cols[c].button(face, key=f"card{i}", on_click=flip, args=(i,), width="stretch")

    st.markdown(t("memory_status", moves=g["moves"], pairs=len(g["matched"]) // 2))
    if len(g["matched"]) == 16:
        st.success(t("memory_done", moves=g["moves"]))
        if not g.get("recorded"):
            g["recorded"] = True
            if profile:
                record("memory", g["moves"], {})
                st.rerun()
            else:
                guest_played("memory")
    st.button(t("btn_new_game"), on_click=new_memory_game)


# ---------------------------------------------------------------------------
# GAME 4: 2-BACK (working memory)
# ---------------------------------------------------------------------------
def two_back(theme, key):
    st.markdown(f"### {t('game_nback')}")
    st.markdown(t("nback_intro"))
    st.caption(t("nback_note"))
    st.iframe(_game_page(TWO_BACK_HTML, theme, key, t("nback_js"),
                         SYMBOLS=json.dumps(list(t("nback_symbols")))), height=380)


TWO_BACK_HTML = """
<div class="wrap">
  <div id="letter" style="width:150px;height:150px;margin:0 auto;border-radius:50%;display:grid;place-items:center;
       font-size:84px;font-weight:700;color:#1F2A28;background:radial-gradient(circle at 40% 35%,#FDE7B4,#F8DB9F 70%);
       box-shadow:0 14px 30px -18px rgba(242,176,61,.9)"></div>
  <p id="info" class="msg"></p>
  <button id="match" class="soft-btn" style="font-size:22px;padding:12px 40px" disabled></button>
  <button id="start" class="main-btn"></button>
</div>
<script>
const L=__SYMBOLS__, N=25;
const letterEl=document.getElementById('letter'), info=document.getElementById('info');
const matchBtn=document.getElementById('match'), startBtn=document.getElementById('start');
info.textContent=T.ready; matchBtn.textContent=T.match; startBtn.textContent=T.start;
let seq=[], i=-1, pressed=false, hits=0, misses=0, falseAlarms=0, timer=null;
function makeSeq(){
  const s=[];
  for(let k=0;k<N;k++){
    if(k>=2 && Math.random()<0.3) s.push(s[k-2]);
    else { let c; do{ c=L[Math.floor(Math.random()*L.length)]; }while(k>=2 && c===s[k-2]); s.push(c); }
  }
  return s;
}
function score(){
  if(i<2) return;
  const isTarget=seq[i]===seq[i-2];
  if(isTarget && pressed) hits++;
  else if(isTarget && !pressed) misses++;
  else if(!isTarget && pressed) falseAlarms++;
}
function step(){
  score(); i++; pressed=false; matchBtn.style.background='';
  if(i>=N){ end(); return; }
  letterEl.textContent=seq[i]; info.textContent=fmt(T.count,{i:i+1,n:N});
  setTimeout(()=>{ letterEl.textContent=''; },600);
  timer=setTimeout(step,2400);
}
function press(){
  if(i<0||i>=N||pressed) return;
  pressed=true; matchBtn.style.background='var(--mist)';
}
function end(){
  matchBtn.disabled=true; startBtn.style.display='inline-block'; startBtn.textContent=T.again;
  const targets=hits+misses;
  const saved=dsMarkPlayed('nback', targets ? Math.round(100*hits/targets) : 0, {hits:hits, targets:targets, false_alarms:falseAlarms});
  info.innerHTML=''; const a=document.createElement('div'); a.textContent=fmt(T.done,{h:hits,t:targets,f:falseAlarms}); info.append(a);
  if(saved){ const c=document.createElement('div'); c.className='water'; c.textContent=T.saved; info.append(c); }
  letterEl.textContent='🎉';
}
matchBtn.onclick=press;
document.addEventListener('keydown',e=>{ if(e.code==='Space'){ e.preventDefault(); press(); }});
startBtn.onclick=()=>{
  seq=makeSeq(); i=-1; hits=0; misses=0; falseAlarms=0;
  startBtn.style.display='none'; matchBtn.disabled=false; step();
};
</script>
"""
