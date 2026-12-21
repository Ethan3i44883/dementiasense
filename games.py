# Brain games for DementiaSense, plus the streak garden.
# The games are OPTIONAL daily activities. They are not proven treatments.
#
# HOW THE STREAK WORKS
# Streamlit forgets everything when the page reloads, so the streak is saved in the
# player's own browser (localStorage), under the key in GARDEN_KEY. Each time someone
# finishes a game, dsMarkPlayed() writes today's date there. The garden reads the list
# of days, works out the streak and which plants have grown, and redraws itself.
# Nothing is sent to a server, so every phone or laptop has its own garden.

import base64
import json
import random
from datetime import date

import streamlit as st

from style import GARDEN_PLANTS, potted_svg

GAMES = {
    "speed": "Speed Spotter",
    "words": "Word Puzzle",
    "memory": "Memory Match",
    "nback": "2-Back",
}

GARDEN_KEY = "dementiasense_garden_v1"

# Saves "played today". Used inside the JavaScript games and after the Python games.
MARK_PLAYED_JS = """
function dsMarkPlayed(game) {
  try {
    var key = "__KEY__";
    var data = JSON.parse(localStorage.getItem(key) || "{}");
    data.days = data.days || [];
    var d = new Date();
    var today = d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
    if (data.days.indexOf(today) < 0) { data.days.push(today); data.grewOn = today; }
    data.plays = (data.plays || 0) + 1;
    data.lastGame = game;
    localStorage.setItem(key, JSON.stringify(data));
    return true;
  } catch (e) { return false; }
}
""".replace("__KEY__", GARDEN_KEY)


def record_play(game):
    """Tell the browser a game was finished (for the Python games)."""
    n = st.session_state["play_count"] = st.session_state.get("play_count", 0) + 1
    st.html(f"<script>/* {n} */ {MARK_PLAYED_JS} dsMarkPlayed('{game}');</script>",
            unsafe_allow_javascript=True)


def show_games():
    st.html('<div class="step-head"><h1>Daily brain games</h1>'
            '<p>A few minutes a day for fun and focus. Every day you play waters your garden.</p></div>')

    with st.container(key="card_garden"):
        st.iframe(GARDEN_HTML, height="content")

    choice = st.segmented_control("Pick a game", list(GAMES), format_func=GAMES.get,
                                  default="speed", required=True, key="game_choice",
                                  label_visibility="collapsed")
    with st.container(key="card_game"):
        {"speed": speed_spotter, "words": word_puzzle,
         "memory": memory_match, "nback": two_back}[choice]()


# ---------------------------------------------------------------------------
# THE STREAK GARDEN
# ---------------------------------------------------------------------------
_PLANTS_JSON = json.dumps([{"name": name, "need": need, "svg": potted_svg(drawing)}
                           for name, need, drawing in GARDEN_PLANTS])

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

GARDEN_HTML = """
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Young+Serif&family=Atkinson+Hyperlegible+Next:wght@400;700&display=swap">
<style>
  html, body { margin: 0; background: transparent; }
  body { font-family: 'Atkinson Hyperlegible Next', system-ui, sans-serif; color: #1F4A40; }
  .g { position: relative; overflow: hidden; padding: 2px 2px 6px; }
  .head { display: flex; flex-wrap: wrap; gap: 14px 24px; align-items: center; justify-content: space-between; }
  h2 { font-family: 'Young Serif', Georgia, serif; font-weight: 400; font-size: 28px; margin: 0 0 4px; }
  .sub { margin: 0; color: #52695F; font-size: 16px; }
  .streak { display: flex; align-items: center; gap: 14px; }
  .drop { width: 66px; height: 66px; border-radius: 50%; flex: none; display: grid; place-items: center;
          background: radial-gradient(circle at 35% 30%, #FFFFFF, #E3F1F7 60%, #C3DEEA);
          box-shadow: 0 10px 22px -14px rgba(44, 102, 128, .8); }
  .drop svg { width: 28px; height: 34px; }
  .drop.dry { background: radial-gradient(circle at 35% 30%, #FFFFFF, #EEF1EA 60%, #DDE4D6); box-shadow: none; }
  .num { font-family: 'Young Serif', Georgia, serif; font-size: 46px; line-height: 1; }
  .lab { font-size: 15px; color: #52695F; }
  .week { display: flex; gap: 6px; margin-top: 18px; flex-wrap: wrap; }
  .day { display: flex; flex-direction: column; align-items: center; gap: 6px; font-size: 13px; color: #52695F; min-width: 40px; }
  .dot { width: 32px; height: 32px; border-radius: 50%; background: #E3ECDB; display: grid; place-items: center;
         transition: background .4s; }
  .dot svg { width: 16px; height: 16px; opacity: 0; }
  .day.on .dot { background: #2F7A63; }
  .day.on .dot svg { opacity: 1; }
  .day.today { color: #1F4A40; font-weight: 700; }
  .day.today .dot { box-shadow: 0 0 0 3px #F2B03D; }
  .status { margin: 16px 0 0; padding: 12px 14px; border-radius: 14px; background: rgba(241, 245, 236, .9);
            font-size: 16px; line-height: 1.45; }
  .chips { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 10px; }
  .chip { font-size: 14px; padding: 6px 12px; border-radius: 999px; background: rgba(255, 255, 255, .8);
          border: 1px solid #DCE6D4; }
  .shelf { display: grid; grid-template-columns: repeat(auto-fit, minmax(98px, 1fr)); gap: 10px; margin-top: 16px; }
  .pl { display: flex; flex-direction: column; align-items: center; gap: 2px; padding: 10px 6px 10px; border-radius: 18px;
        background: rgba(255, 255, 255, .78); border: 1px solid #DCE6D4; text-align: center; }
  .pl svg { width: 76px; height: 91px; }
  .pl .nm { font-weight: 700; font-size: 14px; }
  .pl .rq { font-size: 13px; color: #52695F; }
  .pl.locked svg { filter: grayscale(1) opacity(.28); }
  .pl.locked .nm { color: #52695F; font-weight: 400; }
  .pl .plant { transform-box: view-box; transform-origin: 50px 88px; animation: sway 6s ease-in-out infinite; }
  .pl:nth-child(2) .plant { animation-delay: -1.2s; } .pl:nth-child(3) .plant { animation-delay: -2.4s; }
  .pl:nth-child(4) .plant { animation-delay: -3.6s; } .pl:nth-child(5) .plant { animation-delay: -4.8s; }
  .pl:nth-child(6) .plant { animation-delay: -.6s; }
  .pl.locked .plant { animation: none; }
  .pl.new { animation: bloom 1.2s cubic-bezier(.34, 1.56, .64, 1) both;
            box-shadow: 0 0 0 3px #F2B03D, 0 16px 30px -16px rgba(242, 176, 61, .9); }
  .next { margin-top: 16px; }
  .nt { font-size: 15px; margin: 0 0 8px; }
  .bar { height: 10px; border-radius: 999px; background: #E3ECDB; overflow: hidden; }
  .bar i { display: block; height: 100%; width: 0; border-radius: 999px;
           background: linear-gradient(90deg, #2F7A63, #6DB28A); transition: width 1.4s cubic-bezier(.34, 1.56, .64, 1); }
  .kind { font-size: 14px; color: #52695F; margin: 14px 0 0; line-height: 1.45; }
  .toast { position: absolute; left: 50%; top: 8px; transform: translate(-50%, -160%); z-index: 6;
           background: #1F4A40; color: #FFFFFF; padding: 12px 20px; border-radius: 16px; font-weight: 700; font-size: 17px;
           text-align: center; max-width: 88%; box-shadow: 0 18px 34px -18px rgba(31, 74, 64, .9);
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
<div class="g" id="g">
  <div class="toast" id="toast" role="status" aria-live="polite"></div>
  <div class="head">
    <div><h2>My garden</h2><p class="sub">Play any game once a day to water it.</p></div>
    <div class="streak">
      <div class="drop" id="drop"><svg viewBox="0 0 28 34" aria-hidden="true"><path d="M14 2 C 9 10 3 16 3 22 a11 11 0 0 0 22 0 C 25 16 19 10 14 2 Z" fill="#5E9BB2"/><path d="M8.5 22.5 a5.5 5.5 0 0 0 5 5.4" stroke="#FFFFFF" stroke-width="2.2" fill="none" stroke-linecap="round" opacity=".8"/></svg></div>
      <div><div class="num" id="num">0</div><div class="lab" id="lab">day streak</div></div>
    </div>
  </div>
  <div class="week" id="week" aria-label="The last seven days"></div>
  <div class="status" id="status"></div>
  <div class="chips" id="chips"></div>
  <div class="shelf" id="shelf"></div>
  <div class="next" id="next"></div>
  <p class="kind">Missed a day? That's okay. Your garden never wilts, and your streak simply starts again.</p>
</div>
<script>
const KEY = "__KEY__";
const PLANTS = __PLANTS__;
const CHECK = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3.5 8.5 L6.8 11.5 L12.5 4.5" stroke="#FFFFFF" stroke-width="2.4" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>';
const DAYNAMES = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];


let storageWorks = true;
__STATS__
function load() {
  try { localStorage.setItem(KEY + "_test", "1"); localStorage.removeItem(KEY + "_test");
        return JSON.parse(localStorage.getItem(KEY) || "{}"); }
  catch (e) { storageWorks = false; return {}; }
}
function save(data) { try { localStorage.setItem(KEY, JSON.stringify(data)); } catch (e) {} }

function plural(n, word) { return n + " " + word + (n === 1 ? "" : "s"); }

function render(newPlant) {
  const data = load(), s = stats(data.days || []);
  document.getElementById("num").textContent = s.streak;
  document.getElementById("drop").classList.toggle("dry", !s.playedToday);

  const now = new Date();
  let week = "";
  for (let i = 6; i >= 0; i--) {
    const d = shift(now, -i), key = ymd(d), on = s.set.has(key);
    const label = i === 0 ? "Today" : DAYNAMES[d.getDay()];
    week += '<div class="day' + (on ? " on" : "") + (i === 0 ? " today" : "") + '"><div class="dot">' + CHECK +
            '</div><span>' + label + '</span><span style="position:absolute;left:-9999px">' + (on ? "played" : "not played") + '</span></div>';
  }
  document.getElementById("week").innerHTML = week;

  let status;
  if (!storageWorks) status = "This browser isn't saving progress right now (maybe a private window), so your garden can't grow here.";
  else if (s.total === 0) status = "Plant your first seed: finish any game below.";
  else if (s.playedToday) status = "Watered today. Your garden is happy. See you tomorrow!";
  else if (s.streak > 0) status = "Not watered yet today. Finish any game below to keep your " + s.streak + "-day streak going.";
  else status = "Welcome back! Finish any game below to start a new streak.";
  document.getElementById("status").textContent = status;

  document.getElementById("chips").innerHTML = s.total === 0 ? "" :
    '<span class="chip">Best streak: ' + plural(s.best, "day") + '</span><span class="chip">' + plural(s.total, "day") + ' played</span>';

  let shelf = "";
  PLANTS.forEach(p => {
    const grown = s.total >= p.need;
    shelf += '<div class="pl' + (grown ? "" : " locked") + (newPlant === p.name ? " new" : "") + '">' + p.svg +
             '<div class="nm">' + p.name + '</div><div class="rq">' +
             (grown ? "Grown" : "After " + plural(p.need, "day")) + '</div></div>';
  });
  document.getElementById("shelf").innerHTML = shelf;

  const upcoming = PLANTS.find(p => p.need > s.total);
  const prevNeed = PLANTS.filter(p => p.need <= s.total).reduce((m, p) => Math.max(m, p.need), 0);
  let nextHtml;
  if (upcoming) {
    const left = upcoming.need - s.total, pct = Math.round(100 * (s.total - prevNeed) / (upcoming.need - prevNeed));
    nextHtml = '<p class="nt">' + plural(left, "more day") + ' of play to grow a <b>' + upcoming.name + '</b></p><div class="bar"><i id="bar"></i></div>';
    document.getElementById("next").innerHTML = nextHtml;
    requestAnimationFrame(() => requestAnimationFrame(() => { document.getElementById("bar").style.width = Math.max(pct, 3) + "%"; }));
  } else {
    document.getElementById("next").innerHTML = '<p class="nt">You have grown the whole garden. Keep it watered!</p><div class="bar"><i style="width:100%"></i></div>';
  }
  return { data, s };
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

function maybeCelebrate() {
  const data = load(), s = stats(data.days || []);
  if (!data.grewOn || data.grewOn !== s.today || data.celebrated === s.today) return false;
  const grownNow = PLANTS.find(p => p.need === s.total);
  render(grownNow ? grownNow.name : null);
  const toast = document.getElementById("toast");
  if (s.total === 1) toast.innerHTML = "You planted your first seed!<small>Come back tomorrow to keep it growing.</small>";
  else if (grownNow) toast.innerHTML = "A " + grownNow.name.toLowerCase() + " grew in your garden!<small>" + s.streak + "-day streak</small>";
  else toast.innerHTML = "Garden watered!<small>" + s.streak + "-day streak</small>";
  toast.classList.add("show");
  setTimeout(() => toast.classList.remove("show"), 4200);
  petals();
  data.celebrated = s.today;
  save(data);
  return true;
}

render(null);
maybeCelebrate();
window.addEventListener("storage", e => { if (e.key === KEY) { if (!maybeCelebrate()) render(null); } });
document.addEventListener("visibilitychange", () => { if (!document.hidden) render(null); });
</script>
""".replace("__STATS__", STATS_JS).replace("__KEY__", GARDEN_KEY).replace("__PLANTS__", _PLANTS_JSON)


def garden_badge():
    """A one-line streak badge for the home page. It runs in the page itself, so it sizes like text."""
    st.html(BADGE_HTML, unsafe_allow_javascript=True)


_DROP_SVG = (b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 28 34"><path d="M14 2 C 9 10 3 16 3 22 '
             b'a11 11 0 0 0 22 0 C 25 16 19 10 14 2 Z" fill="#5E9BB2"/></svg>')
BADGE_HTML = """
<div class="ds-badge"><span class="ds-drop-wrap"><img class="ds-drop" alt="" src="data:image/svg+xml;base64,__DROP__"></span><span id="ds-badge-text">Your first seed is waiting.</span></div>
<script>
(function () {
__STATS__
  function show() {
    const t = document.getElementById("ds-badge-text");
    if (!t || document.hidden) return;
    let days = [];
    try { days = (JSON.parse(localStorage.getItem("__KEY__") || "{}").days) || []; } catch (e) {}
    const s = stats(days);
    // Built with DOM calls: Streamlit's HTML cleaner deletes scripts that contain tags in strings
    function say(bold, rest) {
      t.textContent = "";
      if (bold) { const b = document.createElement("b"); b.textContent = bold; t.appendChild(b); }
      t.appendChild(document.createTextNode(rest));
    }
    if (s.total === 0) say("", "Your first seed is waiting.");
    else if (s.playedToday) say(s.streak + "-day streak.", " Your garden is watered today.");
    else if (s.streak > 0) say(s.streak + "-day streak.", " Play a game today to keep it going.");
    else say("", "Your garden is waiting for today's water.");
  }
  if (window.__dsBadge) {                     // only one listener, however often the page is opened
    window.removeEventListener("storage", window.__dsBadge);
    document.removeEventListener("visibilitychange", window.__dsBadge);
  }
  window.__dsBadge = show;
  window.addEventListener("storage", show);
  document.addEventListener("visibilitychange", show);
  show(); setTimeout(show, 300);
})();
</script>
""".replace("__STATS__", STATS_JS).replace("__KEY__", GARDEN_KEY).replace(
    "__DROP__", base64.b64encode(_DROP_SVG).decode())


# Shared look for the two games that run as small web pages
GAME_CSS = """
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Atkinson+Hyperlegible+Next:wght@400;700&display=swap">
<style>
  body { margin: 0; font-family: 'Atkinson Hyperlegible Next', system-ui, sans-serif; color: #1F4A40; }
  .wrap { text-align: center; padding: 6px 0; }
  button { font: inherit; font-weight: 700; border-radius: 999px; cursor: pointer;
           transition: transform .25s cubic-bezier(.34, 1.56, .64, 1), background .15s; }
  button:active { transform: scale(.95); }
  .main-btn { font-size: 18px; padding: 12px 30px; background: #2F7A63; color: #fff; border: 0;
              box-shadow: 0 6px 16px -8px rgba(47,122,99,.8); }
  .main-btn:hover { background: #245F4D; transform: translateY(-2px); }
  .soft-btn { background: #fff; border: 2px solid #D3E0CA; color: #1F4A40; }
  .soft-btn:hover { border-color: #2F7A63; }
  button:focus-visible { outline: 3px solid #F2B03D; outline-offset: 2px; }
  .msg { font-size: 18px; min-height: 54px; margin: 14px 0 10px; line-height: 1.4; }
  .water { color: #2C6680; font-weight: 700; }
  @media (prefers-reduced-motion: reduce) { * { animation: none !important; transition: none !important; } }
</style>
<script>__MARK__</script>
""".replace("__MARK__", MARK_PLAYED_JS)


# ---------------------------------------------------------------------------
# GAME 1: SPEED SPOTTER (speed-of-processing training)
# ---------------------------------------------------------------------------
# Written in JavaScript because it needs millisecond timing, which Python on a
# server can't do. st.iframe() runs this small web page inside the app.
def speed_spotter():
    st.markdown("### Speed Spotter")
    st.markdown("A car or truck flashes in the middle while a ⭐ flashes around the edge. "
                "Pick **which vehicle** you saw, then click **where the star was**. "
                "The flash gets faster as you improve.")
    st.caption("Based on the speed training in the ACTIVE study, where speed training plus booster sessions "
               "was linked to fewer dementia diagnoses over 20 years. That's one study, and this game is a "
               "simplified version.")
    st.iframe(SPEED_SPOTTER_HTML, height=560)


SPEED_SPOTTER_HTML = GAME_CSS + """
<div class="wrap">
  <div id="board" style="position:relative;width:340px;height:340px;margin:0 auto;border-radius:28px;
       background:radial-gradient(circle at 50% 45%,#FFFFFF 0,#EEF4E9 70%);border:1px solid #D3E0CA"></div>
  <p id="msg" class="msg">Press Start when you're ready.</p>
  <div id="vehicles" style="display:none">
    <button class="v soft-btn" data-v="🚗">🚗</button> <button class="v soft-btn" data-v="🚚">🚚</button>
  </div>
  <button id="start" class="main-btn">Start</button>
</div>
<style>
 .v{font-size:40px;padding:6px 22px;margin:4px}
 .spot{position:absolute;width:44px;height:44px;border-radius:50%;background:#E3ECDB;display:flex;
       align-items:center;justify-content:center;font-size:28px;cursor:default;transition:background .2s,transform .2s}
 .spot.pick{cursor:pointer;background:#F8DB9F}
 .spot.pick:hover{background:#F2B03D;transform:scale(1.1)}
 #center{position:absolute;left:140px;top:140px;width:60px;height:60px;display:flex;align-items:center;
         justify-content:center;font-size:46px}
</style>
<script>
const board=document.getElementById('board'), msg=document.getElementById('msg');
const vehicles=document.getElementById('vehicles'), startBtn=document.getElementById('start');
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
  msg.textContent='Round '+round+' of '+ROUNDS+': watch the middle...';
  target=Math.floor(Math.random()*8); vehicle=Math.random()<0.5?'🚗':'🚚';
  setTimeout(()=>{
    center.textContent=vehicle; spots[target].textContent='⭐';
    setTimeout(()=>{
      clearBoard(); center.textContent='▒'; spots.forEach(s=>s.textContent='▒');   // mask
      setTimeout(()=>{ clearBoard(); phase='vehicle'; vehicles.style.display='block';
                       msg.textContent='Which vehicle was in the middle?'; },250);
    }, ms);
  }, 700);
}
document.querySelectorAll('.v').forEach(b=>b.onclick=()=>{
  if(phase!=='vehicle')return; chosenV=b.dataset.v; vehicles.style.display='none'; phase='spot';
  spots.forEach(s=>s.classList.add('pick')); msg.textContent='Now click where the ⭐ was.';
});
function pickSpot(i){
  if(phase!=='spot')return; phase='wait';
  const ok=(chosenV===vehicle)&&(i===target);
  if(ok){ correctCount++; streak++; if(best===null||ms<best)best=ms;
          if(streak>=2){ ms=Math.max(17,Math.round(ms*0.8)); streak=0; } }
  else  { streak=0; ms=Math.min(1000,Math.round(ms*1.25)); }
  msg.textContent=(ok?'✅ Correct!':'Not quite.')+'  Next flash: '+ms+' ms';
  setTimeout(nextRound,1100);
}
function finish(){
  phase='idle'; clearBoard(); startBtn.style.display='inline-block'; startBtn.textContent='Play again';
  const saved = dsMarkPlayed('speed');
  msg.innerHTML='Done! '+correctCount+' of '+ROUNDS+' correct.<br>Fastest flash you got right: <b>'+
                (best===null?'-':best+' ms')+'</b>'+(saved?'<br><span class="water">Your garden got its water.</span>':'');
  ms=best?Math.round(best*1.25):500; round=0; correctCount=0;
}
startBtn.onclick=()=>{ startBtn.style.display='none'; best=null; nextRound(); };
</script>
"""


# ---------------------------------------------------------------------------
# GAME 2: WORD PUZZLE (a new set of 3 scrambled words every day)
# ---------------------------------------------------------------------------
WORDS = ["GARDEN", "PLANET", "WINDOW", "SUMMER", "BRIDGE", "CANDLE", "ORANGE", "MARKET", "PENCIL",
         "TURTLE", "BASKET", "FOREST", "RABBIT", "SILVER", "TICKET", "HONEST", "JACKET", "FLOWER",
         "ISLAND", "KITTEN", "LEMONS", "MEADOW", "NAPKIN", "PEPPER", "RIVERS", "SADDLE", "TEAPOT",
         "VALLEY", "WALNUT", "BUTTER", "CASTLE", "DINNER", "ENGINE", "FAMILY", "GUITAR", "HAMMER"]


def word_puzzle():
    st.markdown("### Daily Word Puzzle")
    st.markdown("Unscramble today's three words. There's a new set every day.")
    st.caption("In a study of more than 10,000 Australians aged 70+, regular word puzzles and similar "
               "activities were linked to 9 to 11% lower dementia risk. That's a link, not proof that "
               "puzzles prevent it.")

    rnd = random.Random(date.today().toordinal())   # same date = same words for everyone
    todays = rnd.sample(WORDS, 3)
    solved = 0
    for n, word in enumerate(todays):
        letters = list(word)
        while "".join(letters) == word:             # make sure it's actually scrambled
            rnd.shuffle(letters)
        st.html(f'<p class="scramble" style="font-family:var(--serif);font-size:2rem;letter-spacing:.35em;'
                f'color:var(--pine);margin:.8rem 0 .2rem">{" ".join(letters)}</p>')
        guess = st.text_input(f"Your answer for word {n + 1}", key=f"word{n}").strip().upper()
        if guess:
            if guess == word:
                solved += 1
                st.success("Correct!")
            else:
                st.warning(f"Not yet. Hint: it starts with **{word[0]}**.")

    if solved == 3:
        st.success("🎉 All three solved! Your garden got its water.")
        done_key = f"words_recorded_{date.today().isoformat()}"
        if not st.session_state.get(done_key):
            st.session_state[done_key] = True
            record_play("words")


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


def memory_match():
    st.markdown("### Memory Match")
    st.markdown("Flip two cards at a time and find all 8 pairs in as few moves as you can.")
    st.caption("Memory training can bring short-term memory gains, but studies haven't shown it prevents "
               "dementia. Play it for fun and focus.")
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

    st.markdown(f"Moves: **{g['moves']}**   ·   Pairs found: **{len(g['matched']) // 2} of 8**")
    if len(g["matched"]) == 16:
        st.success(f"🎉 You found every pair in {g['moves']} moves! Your garden got its water.")
        if not g.get("recorded"):
            g["recorded"] = True
            record_play("memory")
    st.button("New game", on_click=new_memory_game)


# ---------------------------------------------------------------------------
# GAME 4: 2-BACK (working memory)
# ---------------------------------------------------------------------------
def two_back():
    st.markdown("### 2-Back")
    st.markdown("Letters appear one at a time. Press **Match!** (or the space bar) when the letter is the "
                "**same as the one two letters ago**. Example: B, K, **B** is a match.")
    st.caption("In studies of people with mild memory problems, training like this gave small to moderate "
               "short-term gains in working memory. There's no proof it prevents dementia.")
    st.iframe(TWO_BACK_HTML, height=380)


TWO_BACK_HTML = GAME_CSS + """
<div class="wrap">
  <div id="letter" style="width:150px;height:150px;margin:0 auto;border-radius:50%;display:grid;place-items:center;
       font-size:84px;font-weight:700;color:#1F4A40;background:radial-gradient(circle at 40% 35%,#FDE7B4,#F8DB9F 70%);
       box-shadow:0 14px 30px -18px rgba(242,176,61,.9)"></div>
  <p id="info" class="msg">25 letters, about 1 minute. Press Start.</p>
  <button id="match" class="soft-btn" style="font-size:22px;padding:12px 40px" disabled>Match!</button>
  <button id="start" class="main-btn">Start</button>
</div>
<script>
const L='BCDFGHJKLM', N=25;
const letterEl=document.getElementById('letter'), info=document.getElementById('info');
const matchBtn=document.getElementById('match'), startBtn=document.getElementById('start');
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
  letterEl.textContent=seq[i]; info.textContent='Letter '+(i+1)+' of '+N;
  setTimeout(()=>{ letterEl.textContent=''; },600);
  timer=setTimeout(step,2400);
}
function press(){
  if(i<0||i>=N||pressed) return;
  pressed=true; matchBtn.style.background='#E3ECDB';
}
function end(){
  matchBtn.disabled=true; startBtn.style.display='inline-block'; startBtn.textContent='Play again';
  const targets=hits+misses, saved=dsMarkPlayed('nback');
  info.innerHTML='Done! You caught <b>'+hits+' of '+targets+'</b> matches, with '+falseAlarms+' false alarm(s).'+
                 (saved?'<br><span class="water">Your garden got its water.</span>':'');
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
