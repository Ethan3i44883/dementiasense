# Brain games for DementiaSense
# These are OPTIONAL daily activities. They are not proven treatments.

import random
from datetime import date

import streamlit as st


def show_games():
    st.header("🎮 Daily brain games")
    st.caption("Optional activities to keep your mind busy. They are not treatments, and they won't diagnose "
               "or cure anything. Try a few minutes a day.")

    game = st.radio("Pick a game", ["⚡ Speed Spotter", "🔤 Word Puzzle", "🃏 Memory Match", "🔁 2-Back"],
                    horizontal=True)
    st.divider()
    if game == "⚡ Speed Spotter":
        speed_spotter()
    elif game == "🔤 Word Puzzle":
        word_puzzle()
    elif game == "🃏 Memory Match":
        memory_match()
    else:
        two_back()


# ---------------------------------------------------------------------------
# GAME 1: SPEED SPOTTER (speed-of-processing training)
# ---------------------------------------------------------------------------
# Written in JavaScript because it needs millisecond timing, which Python on a
# server can't do. st.iframe() runs this small web page inside the app.
def speed_spotter():
    st.subheader("⚡ Speed Spotter")
    st.markdown("A car or truck flashes in the middle while a ⭐ flashes around the edge. "
                "Pick **which vehicle** you saw, then click **where the star was**. "
                "The flash gets faster as you improve.")
    st.caption("Based on the speed training in the ACTIVE study, where speed training plus booster sessions was "
               "linked to fewer dementia diagnoses over 20 years. That's one study, and this game is a simplified version.")
    st.iframe(SPEED_SPOTTER_HTML, height=560)


SPEED_SPOTTER_HTML = """
<div id="g" style="font-family:sans-serif;text-align:center">
  <div id="board" style="position:relative;width:340px;height:340px;margin:0 auto;border-radius:16px;background:#f1f5f9"></div>
  <p id="msg" style="font-size:18px;min-height:52px">Press Start when you're ready.</p>
  <div id="vehicles" style="display:none">
    <button class="v" data-v="🚗">🚗</button> <button class="v" data-v="🚚">🚚</button>
  </div>
  <button id="start" style="font-size:18px;padding:10px 24px">Start</button>
</div>
<style>
 .v{font-size:40px;padding:6px 18px;margin:4px;cursor:pointer}
 .spot{position:absolute;width:44px;height:44px;border-radius:50%;background:#e2e8f0;display:flex;
       align-items:center;justify-content:center;font-size:28px;cursor:default}
 .spot.pick{cursor:pointer;background:#cbd5e1}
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
  msg.textContent='Round '+round+' of '+ROUNDS+' – watch the centre...';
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
  msg.textContent=(ok?'✅ Correct!':'❌ Not quite.')+'  Next flash: '+ms+' ms';
  setTimeout(nextRound,1100);
}
function finish(){
  phase='idle'; clearBoard(); startBtn.style.display='inline-block'; startBtn.textContent='Play again';
  msg.innerHTML='Done! '+correctCount+'/'+ROUNDS+' correct.<br>Fastest flash you got right: <b>'+
                (best===null?'-':best+' ms')+'</b>';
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
    st.subheader("🔤 Daily Word Puzzle")
    st.markdown("Unscramble today's 3 words. You get a new set every day.")
    st.caption("In a study of 10,000+ Australians aged 70+, regular word puzzles and similar activities were "
               "linked to 9-11% lower dementia risk. That's a link, not proof that puzzles prevent it.")

    rnd = random.Random(date.today().toordinal())   # same date = same words for everyone
    todays = rnd.sample(WORDS, 3)
    for n, word in enumerate(todays):
        letters = list(word)
        while "".join(letters) == word:             # make sure it's actually scrambled
            rnd.shuffle(letters)
        guess = st.text_input(f"Word {n + 1}:  **{' '.join(letters)}**", key=f"word{n}").strip().upper()
        if guess:
            if guess == word:
                st.success("✅ Correct!")
            else:
                st.warning(f"Not yet. Hint: it starts with **{word[0]}**.")


# ---------------------------------------------------------------------------
# GAME 3: MEMORY MATCH (find the 8 pairs)
# ---------------------------------------------------------------------------
EMOJIS = ["🍎", "🌻", "🐢", "🎵", "⚽", "🚲", "☕", "🌙"]


def new_memory_game():
    deck = EMOJIS * 2
    random.shuffle(deck)
    st.session_state.mm = {"deck": deck, "up": [], "matched": set(), "moves": 0}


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
    st.subheader("🃏 Memory Match")
    st.markdown("Flip two cards at a time and find all 8 pairs in as few moves as you can.")
    st.caption("Memory training can bring short-term memory gains, but studies haven't shown it prevents dementia. "
               "Play it for fun and focus.")
    if "mm" not in st.session_state:
        new_memory_game()
    g = st.session_state.mm

    for r in range(4):
        cols = st.columns(4)
        for c in range(4):
            i = r * 4 + c
            face = g["deck"][i] if (i in g["matched"] or i in g["up"]) else "❓"
            cols[c].button(face, key=f"card{i}", on_click=flip, args=(i,), width="stretch")

    st.write(f"Moves: **{g['moves']}**   ·   Pairs found: **{len(g['matched']) // 2} / 8**")
    if len(g["matched"]) == 16:
        st.success(f"🎉 You found every pair in {g['moves']} moves!")
    st.button("New game", on_click=new_memory_game)


# ---------------------------------------------------------------------------
# GAME 4: 2-BACK (working memory)
# ---------------------------------------------------------------------------
def two_back():
    st.subheader("🔁 2-Back")
    st.markdown("Letters appear one at a time. Press **Match!** (or the space bar) when the letter is the "
                "**same as the one two letters ago**. Example: B - K - **B** ← match!")
    st.caption("In studies of people with mild memory problems, training like this gave small-to-moderate "
               "short-term gains in working memory. There's no proof it prevents dementia.")
    st.iframe(TWO_BACK_HTML, height=330)


TWO_BACK_HTML = """
<div style="font-family:sans-serif;text-align:center">
  <div id="letter" style="font-size:96px;height:120px;line-height:120px;font-weight:bold;color:#1e3a8a"></div>
  <p id="info" style="font-size:18px;min-height:48px">25 letters, about 1 minute. Press Start.</p>
  <button id="match" style="font-size:22px;padding:12px 36px" disabled>Match!</button>
  <button id="start" style="font-size:18px;padding:10px 24px">Start</button>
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
  pressed=true; matchBtn.style.background='#bfdbfe';
}
function end(){
  matchBtn.disabled=true; startBtn.style.display='inline-block'; startBtn.textContent='Play again';
  const targets=hits+misses;
  info.innerHTML='Done! You caught <b>'+hits+' of '+targets+'</b> matches, with '+falseAlarms+' false alarm(s).';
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
