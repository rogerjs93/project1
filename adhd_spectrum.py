import streamlit as st
import random, time, os, json, io, base64
import plotly.graph_objects as go

st.set_page_config(page_title="ADHD Perception Spectrum", page_icon="🧠", layout="wide", initial_sidebar_state="expanded")

# ── Session State ──
defaults = {
    "current_module": 0, "theme": "light",
    "timer_start": None, "timer_result": None,
    "wm_phase": "ready", "puzzle_word": None,
    "scores": {}, "reading_submitted": False, "emo_responses": {},
    "preview_seen": set(),
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ── Module metadata ──
MODULES = [
    {"name": "🏠 Intro",              "icon": "🏠", "color": "#a78bfa", "time": "~30s", "desc": "Overview of the experience"},
    {"name": "📖 Reading",            "icon": "📖", "color": "#60a5fa", "time": "~1 min", "desc": "Read a passage under ADHD distraction with a 30s timer"},
    {"name": "⏰ Time Blindness",     "icon": "⏰", "color": "#fbbf24", "time": "~1 min", "desc": "Estimate 30 seconds and see how ADHD warps time perception"},
    {"name": "🧠 Working Memory",     "icon": "🧠", "color": "#34d399", "time": "~1 min", "desc": "Memorize a grocery list in 5 seconds while items scramble"},
    {"name": "🎯 Task Paralysis",     "icon": "🎯", "color": "#f87171", "time": "~1 min", "desc": "Prioritize a chaotic, shifting to-do list"},
    {"name": "🔥 Hyperfocus",         "icon": "🔥", "color": "#fb923c", "time": "~2 min", "desc": "Compare boring vs stimulating tasks side-by-side"},
    {"name": "😤 Emotional Dysreg.",  "icon": "😤", "color": "#f472b6", "time": "~2 min", "desc": "Rate your emotional reactions to 5 ambiguous social scenarios"},
    {"name": "💭 Internal Monologue", "icon": "💭", "color": "#a78bfa", "time": "~2 min", "desc": "Read a passage interrupted by your overactive Default Mode Network"},
    {"name": "🎮 Cognitive Load",     "icon": "🎮", "color": "#22d3ee", "time": "~1 min", "desc": "Play Flappy Bird while typing words simultaneously"},
    {"name": "🏁 Results",            "icon": "🏁", "color": "#10b981", "time": "",        "desc": "Your personalized score dashboard"},
]

mod = st.session_state.current_module
cur = MODULES[min(mod, len(MODULES)-1)]
accent = cur["color"]

# ── Sidebar ──
with st.sidebar:
    st.markdown("### 🎛️ Settings")
    theme_choice = st.radio("Theme", ["🌙 Dark", "☀️ Light"],
        index=0 if st.session_state.theme == "dark" else 1, horizontal=True)
    st.session_state.theme = "dark" if "Dark" in theme_choice else "light"
    is_dark = st.session_state.theme == "dark"
    st.markdown("---")
    severity = st.slider("🎚️ ADHD Severity", 0, 10, 5, help="0 = neurotypical, 10 = severe")
    st.markdown("---")
    audio_on = st.toggle("🔊 Audio distractors", value=False)
    st.markdown("---")
    st.markdown("### 📍 Modules")
    for i, m in enumerate(MODULES):
        lbl = f"{'✅ ' if i < mod else ''}{m['name']}"
        if i <= mod:
            if st.button(lbl, key=f"nav_{i}", use_container_width=True):
                st.session_state.current_module = i; st.rerun()
        else:
            st.button(lbl, key=f"nav_{i}", use_container_width=True, disabled=True)

# ── Theme ──
if is_dark:
    bg="linear-gradient(145deg,#0a0e1a,#111833,#0d1117)";tc="#e0e0e0";tm="#8888aa"
    card_bg="rgba(139,92,246,0.08)";card_bd="rgba(139,92,246,0.15)"
    demo_bg="rgba(15,22,41,0.5)";notif_tc="#fca5a5";thought_tc="#fde68a"
    task_bg="rgba(30,40,70,0.4)";result_bg="rgba(16,185,129,0.1)"
    sb_bg="linear-gradient(180deg,#0f1629,#161d3a)"
    hero_overlay="rgba(10,14,26,0.6)";preview_bg="rgba(15,22,41,0.7)"
else:
    bg="linear-gradient(145deg,#f8f9fc,#eef1f8,#f0f2f7)";tc="#1a1a2e";tm="#5a5a7a"
    card_bg="rgba(99,62,206,0.06)";card_bd="rgba(99,62,206,0.15)"
    demo_bg="rgba(255,255,255,0.7)";notif_tc="#dc2626";thought_tc="#92400e"
    task_bg="rgba(240,242,248,0.8)";result_bg="rgba(16,185,129,0.08)"
    sb_bg="linear-gradient(180deg,#f0f2f8,#e8ebf4)"
    hero_overlay="rgba(248,249,252,0.7)";preview_bg="rgba(255,255,255,0.8)"

st.markdown(f"""<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
html,body,[class*="css"]{{font-family:'Inter',sans-serif}}
.stApp{{background:{bg};color:{tc}}}
section[data-testid="stSidebar"]{{background:{sb_bg};border-right:1px solid {card_bd}}}
/* Fade-in animation */
.fade-in{{animation:fadeSlideIn 0.5s ease-out both}}
@keyframes fadeSlideIn{{from{{opacity:0;transform:translateY(18px)}}to{{opacity:1;transform:translateY(0)}}}}
/* Hero banner */
.hero-banner{{position:relative;border-radius:16px;padding:40px 32px;margin:0 0 20px;overflow:hidden;
  background:linear-gradient(135deg,{accent}22,{accent}08);border:1px solid {accent}30}}
.hero-banner .hero-icon{{font-size:3rem;margin-bottom:8px}}
.hero-banner h2{{margin:0;font-size:1.6rem;color:{tc}}}
.hero-banner .hero-sub{{color:{tm};font-size:0.9rem;margin-top:4px}}
.hero-accent{{position:absolute;top:-30px;right:-30px;width:120px;height:120px;border-radius:50%;
  background:{accent};opacity:0.08;filter:blur(30px)}}
/* Preview card */
.preview-card{{background:{preview_bg};border:1px solid {accent}30;border-radius:14px;padding:24px;
  margin:10px 0 20px;text-align:center;backdrop-filter:blur(8px)}}
.preview-card .preview-title{{font-size:1.1rem;font-weight:600;color:{tc};margin-bottom:8px}}
.preview-card .preview-meta{{display:flex;gap:16px;justify-content:center;margin:12px 0;font-size:0.85rem;color:{tm}}}
.preview-card .preview-desc{{color:{tm};font-size:0.9rem;line-height:1.5}}
/* Cards */
.sci-card{{background:{card_bg};border:1px solid {card_bd};border-radius:12px;padding:20px 24px;margin:12px 0 20px}}
.sci-card h4{{color:{accent};margin:0 0 8px;font-size:.95rem;font-weight:600}}
.sci-card p{{color:{tm};font-size:.88rem;line-height:1.6;margin:0}}
.sci-card a{{color:{accent};text-decoration:none}}
.demo-box{{background:{demo_bg};border:1px solid rgba(0,0,0,0.06);border-radius:12px;padding:24px;margin:16px 0}}
.notif{{background:rgba(239,68,68,0.12);border-radius:8px;padding:10px 14px;margin:6px 0;font-size:.82rem;color:{notif_tc};animation:slideIn .3s ease-out}}
@keyframes slideIn{{from{{opacity:0;transform:translateX(20px)}}to{{opacity:1;transform:translateX(0)}}}}
.task-item{{background:{task_bg};border:1px solid rgba(0,0,0,0.06);border-radius:8px;padding:10px 14px;margin:4px 0;font-size:.9rem}}
.thought{{background:rgba(251,191,36,0.15);border-radius:16px;padding:10px 16px;margin:8px 0;font-size:.85rem;color:{thought_tc};font-style:italic;animation:fadeF .5s ease-out}}
@keyframes fadeF{{from{{opacity:0;transform:translateY(10px)}}to{{opacity:1;transform:translateY(0)}}}}
.result-card{{background:{result_bg};border:1px solid rgba(16,185,129,0.2);border-radius:12px;padding:20px;margin:12px 0}}
.emo-card{{background:{card_bg};border:1px solid {card_bd};border-radius:12px;padding:16px 20px;margin:10px 0}}
.time-seg{{display:inline-block;height:36px;border-right:1px solid rgba(0,0,0,.06);position:relative;overflow:hidden;background:var(--seg-empty)}}
.time-seg::after{{content:'';position:absolute;top:0;left:0;width:0;height:100%;background:var(--seg-fill);animation:fillBar var(--sp) var(--ease) infinite;animation-delay:var(--dl)}}
@keyframes fillBar{{0%{{width:0%}}50%{{width:100%}}100%{{width:0%}}}}
/* Progress */
.progress-outer{{width:100%;background:rgba(0,0,0,0.12);border-radius:8px;height:8px;margin:10px 0}}
.progress-inner{{height:8px;border-radius:8px;background:linear-gradient(90deg,{accent},{accent}aa);transition:width .5s ease}}
/* Mobile responsive */
@media(max-width:768px){{
  .hero-banner{{padding:24px 16px}}
  .hero-banner h2{{font-size:1.2rem}}
  .hero-banner .hero-icon{{font-size:2rem}}
  .demo-box{{padding:14px}}
  .stApp>[data-testid="stMainBlockContainer"]{{padding:0.5rem 1rem!important}}
  [data-testid="stHorizontalBlock"]{{flex-wrap:wrap}}
  [data-testid="stHorizontalBlock"]>[data-testid="stColumn"]{{min-width:100%!important;flex:1 1 100%!important}}
  .preview-card .preview-meta{{flex-direction:column;gap:4px}}
  .sci-card{{padding:14px 16px}}
  .result-card{{padding:14px}}
}}
@media(max-width:480px){{
  .hero-banner{{padding:16px 12px;border-radius:10px}}
  .hero-banner h2{{font-size:1rem}}
  .task-item{{padding:8px 10px;font-size:.82rem}}
  .emo-card{{padding:10px 14px}}
  [data-testid="stButton"]>button{{font-size:.85rem!important;padding:8px 12px!important}}
}}
</style>""", unsafe_allow_html=True)

# ── Audio ──
if audio_on:
    audio_path = os.path.join(os.path.dirname(__file__), "freesound_community-city-noise-30537.mp3")
    audio_b64 = ""
    if os.path.exists(audio_path):
        with open(audio_path, "rb") as af:
            audio_b64 = base64.b64encode(af.read()).decode()
    beep_interval = max(1500, 5000 - severity * 350)
    beep_vol = 0.02 + severity * 0.005
    st.components.v1.html(f"""
    <div id="audio-ctl" style="text-align:center;padding:8px">
      <button id="audio-btn" onclick="startAudio()" style="
        background:linear-gradient(135deg,{accent}33,{accent}11);border:1px solid {accent}44;
        color:{accent};padding:8px 20px;border-radius:8px;font-family:Inter,sans-serif;
        font-size:0.85rem;cursor:pointer;transition:all 0.3s">
        🔊 Click to enable ambient audio
      </button>
    </div>
    <script>
    function startAudio(){{
      const btn=document.getElementById('audio-btn');
      btn.textContent='🔊 Playing...';btn.disabled=true;btn.style.opacity='0.5';
      const AC=new(window.AudioContext||window.webkitAudioContext)();
      const b64='{audio_b64}';
      if(b64){{
        const raw=atob(b64),arr=new Uint8Array(raw.length);
        for(let i=0;i<raw.length;i++)arr[i]=raw.charCodeAt(i);
        AC.decodeAudioData(arr.buffer,function(buf){{
          const src=AC.createBufferSource(),g=AC.createGain();
          src.buffer=buf;src.loop=true;src.connect(g);g.connect(AC.destination);
          g.gain.value=0.25;src.start();
        }});
      }}
      function ping(){{
        const o=AC.createOscillator(),g=AC.createGain();
        o.connect(g);g.connect(AC.destination);
        o.frequency.value=600+Math.random()*500;
        o.type=['sine','triangle'][Math.floor(Math.random()*2)];
        g.gain.setValueAtTime({beep_vol},AC.currentTime);
        g.gain.exponentialRampToValueAtTime(0.001,AC.currentTime+0.25);
        o.start();o.stop(AC.currentTime+0.25);
      }}
      function sched(){{ping();setTimeout(sched,{beep_interval}+Math.random()*3000);}}
      setTimeout(sched,2000);
    }}
    </script>
    """, height=50)

# ── Progress bar ──
total_mods = 9
prog = min(mod, total_mods)/total_mods*100
st.markdown(f'<div class="progress-outer"><div class="progress-inner" style="width:{prog}%"></div></div>', unsafe_allow_html=True)

# ── Helpers ──
def hero(title, subtitle=""):
    m = MODULES[min(mod, len(MODULES)-1)]
    st.markdown(f'''<div class="hero-banner fade-in">
        <div class="hero-accent"></div>
        <div class="hero-icon">{m["icon"]}</div>
        <h2>{title}</h2>
        <div class="hero-sub">{subtitle}</div>
    </div>''', unsafe_allow_html=True)

def preview_card():
    """Show a preview card for this module before starting."""
    m = MODULES[min(mod, len(MODULES)-1)]
    key = f"preview_{mod}"
    if mod in st.session_state.preview_seen or mod == 0 or mod >= 9:
        return True  # Skip preview for intro and results
    if key not in st.session_state:
        st.session_state[key] = False
    if not st.session_state[key]:
        st.markdown(f'''<div class="preview-card fade-in">
            <div style="font-size:2.5rem;margin-bottom:8px">{m["icon"]}</div>
            <div class="preview-title">{m["name"]}</div>
            <div class="preview-meta">
                <span>⏱️ {m["time"]}</span>
                <span>🎚️ Severity: {severity}/10</span>
            </div>
            <div class="preview-desc">{m["desc"]}</div>
        </div>''', unsafe_allow_html=True)
        c1, c2 = st.columns([3, 1])
        with c1:
            if st.button("▶️ Start this module", key=f"start_mod_{mod}", use_container_width=True):
                st.session_state[key] = True
                st.session_state.preview_seen.add(mod)
                st.rerun()
        with c2:
            if st.button("Skip ⏭️", key=f"skip_preview_{mod}", use_container_width=True):
                st.session_state.current_module += 1; st.rerun()
        return False
    return True

def sci(title, desc, paper, pmid, url):
    with st.expander(f"🔬 The Science — {title}", expanded=False):
        st.markdown(f'<div class="sci-card"><h4>{title}</h4><p>{desc}</p><p style="margin-top:10px;font-size:.82rem">📄 <b>Paper:</b> {paper}<br>🔗 <a href="{url}" target="_blank">PubMed: PMID {pmid}</a></p></div>', unsafe_allow_html=True)

def next_btn(label="Continue ➡️"):
    st.markdown("---")
    c1, c2 = st.columns([3, 1])
    with c1:
        if st.button(label, key=f"next_{mod}", use_container_width=True):
            st.session_state.current_module += 1; st.rerun()
    with c2:
        if st.button("Skip ⏭️", key=f"skip_{mod}", use_container_width=True):
            st.session_state.current_module += 1; st.rerun()

def save_score(name, **kw):
    st.session_state.scores[name] = kw

# ============================================================
# MODULE 0: INTRO
# ============================================================
if mod == 0:
    hero("ADHD Perception Spectrum", "Experience how ADHD reshapes perception — backed by peer-reviewed neuroscience")
    st.markdown('<div class="fade-in">', unsafe_allow_html=True)
    st.markdown("Each module simulates a core ADHD symptom. Use the **severity slider** in the sidebar to adjust intensity. Complete each to unlock the next.")
    st.markdown(f'<div class="demo-box"><b>8 Interactive Modules:</b><br>📖 Reading → ⏰ Time Blindness → 🧠 Working Memory → 🎯 Task Paralysis → 🔥 Hyperfocus → 😤 Emotional Dysregulation → 💭 Internal Monologue → 🎮 Cognitive Load</div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)
    next_btn("Start the experience ➡️")

# ============================================================
# MODULE 1: READING
# ============================================================
elif mod == 1:
    hero("Reading with ADHD", "Sensory gating deficit — every stimulus competes for attention")
    if not preview_card(): pass
    else:
        sci("Sensory Gating Deficit",
            "The ADHD brain has compromised <em>sensory gating</em> — the PFC filter that blocks irrelevant stimuli.",
            "Gomes, H. et al. (2012). <em>Auditory selective attention in ADHD.</em> Clin Neurophysiol, 123(2), 293–302.",
            "21839675", "https://pubmed.ncbi.nlm.nih.gov/21839675/")
        passage = "The professor walked into the lecture hall carrying a stack of papers. She placed them on the desk and adjusted her glasses. Today we discuss the role of neurotransmitters in brain signaling. Dopamine plays a crucial role in motivation and reward processing. The students took notes as she drew a diagram."
        words = passage.split()
        sv = st.slider("Distraction intensity", 0, 10, severity, key="t1_sv")
        st.markdown("**Read and understand — you have 30 seconds!**")
        if not st.session_state.reading_submitted:
            st.components.v1.html(f"""<div id="cd" style="font-family:Inter,sans-serif;font-size:1.2rem;font-weight:700;
                color:{accent};padding:8px 0">⏳ 30 seconds remaining</div>
            <script>(function(){{let s=30;const el=document.getElementById('cd');
            const iv=setInterval(()=>{{s--;if(s<=0){{el.innerHTML='⏰ <span style="color:#ef4444">Time\\'s up!</span>';clearInterval(iv);}}
            else{{el.textContent='⏳ '+s+' seconds remaining';}}}},1000);}})();</script>""", height=45)
        html = ""
        for w in words:
            sz=random.randint(16,18+sv);y=random.randint(-sv,sv);x=random.randint(-sv//2,sv//2)
            if sv>0 and random.random()<sv/50: w=f'<span style="opacity:0.1">{w}</span>'
            col=f"rgb({random.randint(100,255)},{random.randint(100,255)},{random.randint(100,255)})" if sv>0 and random.random()<sv/15 else tc
            op=max(0.4,1-random.random()*(sv/14))
            html+=f'<span style="position:relative;left:{x}px;top:{y}px;font-size:{sz}px;color:{col};opacity:{op};display:inline-block;margin:1px 2px">{w}</span> '
        st.markdown(f'<div class="demo-box">{html}</div>', unsafe_allow_html=True)
        if sv>2:
            for d in random.sample(["📱 Text from Mom","🎵 Song stuck in head","💡 Did I submit that?","🔔 Laugh outside","📧 3 unread emails","🍕 What's for dinner?","👀 Pen tapping"],k=max(1,sv//2)):
                st.markdown(f'<div class="notif">{d}</div>', unsafe_allow_html=True)
        st.markdown("---\n**👉 What was the lecture about?**")
        ans = st.text_input("Answer:", key="t1_a", placeholder="Type what you remember...")
        if ans and not st.session_state.reading_submitted:
            st.session_state.reading_submitted = True
            save_score("reading", correct=any(k in ans.lower() for k in ["neurotransmit","dopamine","brain signal"]), answer=ans)
            st.success("The lecture was about **neurotransmitters** and **dopamine's role in motivation**.")
        if st.session_state.reading_submitted: next_btn()

# ============================================================
# MODULE 2: TIME BLINDNESS
# ============================================================
elif mod == 2:
    hero("Time Blindness", "The internal clock doesn't match reality")
    if not preview_card(): pass
    else:
        sci("Fronto-Striato-Cerebellar Timing",
            "The PFC, basal ganglia, and cerebellum form the brain's clock. In ADHD, dopamine distorts time into 'now' vs 'not now'.",
            "Noreika, V. et al. (2013). <em>Timing deficits in ADHD.</em> Neuropsychologia, 51(2), 235–266.",
            "23022430", "https://pubmed.ncbi.nlm.nih.gov/23022430/")
        st.markdown("### ⏱️ Estimate 30 seconds")
        c1,c2 = st.columns(2)
        with c1:
            if st.button("▶️ Start",key="t2s",use_container_width=True):
                st.session_state.timer_start=time.time();st.session_state.timer_result=None
        with c2:
            if st.button("⏹️ Stop",key="t2e",use_container_width=True):
                if st.session_state.timer_start:
                    st.session_state.timer_result=time.time()-st.session_state.timer_start;st.session_state.timer_start=None
        if st.session_state.timer_start: st.info("⏳ Running...")
        if st.session_state.timer_result:
            e=st.session_state.timer_result;d=e-30
            save_score("time",elapsed=round(e,1),error=round(abs(d),1))
            st.markdown(f'<div class="result-card"><p style="font-size:2.5rem;font-weight:700;text-align:center;color:{accent}">{e:.1f}s</p><p style="text-align:center;color:{tm}">Off by {abs(d):.1f}s</p></div>',unsafe_allow_html=True)
        st.markdown("---\n### 🌀 How Time *Feels*")
        ws=st.slider("Warp",0,10,severity,key="t2w")
        # JS-animated continuous loading bars
        st.components.v1.html(f"""
        <style>
          .bar-wrap{{position:relative;width:100%;height:36px;border-radius:8px;overflow:hidden;margin:8px 0}}
          .bar-track{{position:absolute;top:0;left:0;width:100%;height:100%;background:rgba(0,0,0,0.08);border-radius:8px}}
          .bar-fill{{position:absolute;top:0;left:0;width:0%;height:100%;border-radius:8px;transition:none}}
          .bar-label{{font-family:Inter,sans-serif;font-size:0.85rem;margin:4px 0 4px;font-weight:600}}
          .bar-pct{{position:absolute;right:8px;top:50%;transform:translateY(-50%);font-family:Inter,sans-serif;font-size:0.75rem;font-weight:600;opacity:0.8}}
        </style>
        <div style="padding:16px;font-family:Inter,sans-serif">
          <p class="bar-label" style="color:{accent}">⏱️ Neurotypical — steady, predictable:</p>
          <div class="bar-wrap">
            <div class="bar-track"></div>
            <div class="bar-fill" id="nt-fill" style="background:linear-gradient(90deg,rgba(96,165,250,0.3),rgba(96,165,250,0.65))"></div>
            <div class="bar-pct" id="nt-pct" style="color:#60a5fa">0%</div>
          </div>
          <p class="bar-label" style="color:{accent};margin-top:20px">🧠 ADHD — erratic, unpredictable:</p>
          <div class="bar-wrap">
            <div class="bar-track"></div>
            <div class="bar-fill" id="adhd-fill" style="background:linear-gradient(90deg,rgba(139,92,246,0.3),rgba(139,92,246,0.65))"></div>
            <div class="bar-pct" id="adhd-pct" style="color:#a78bfa">0%</div>
          </div>
          <div id="adhd-status" style="text-align:center;font-size:0.8rem;margin-top:6px;color:#888;font-family:Inter,sans-serif;min-height:1.2em"></div>
        </div>
        <script>
        (function(){{
          const warp = {ws};
          const dur = 8000; // total cycle ms
          const ntFill = document.getElementById('nt-fill');
          const ntPct = document.getElementById('nt-pct');
          const adhdFill = document.getElementById('adhd-fill');
          const adhdPct = document.getElementById('adhd-pct');
          const adhdStatus = document.getElementById('adhd-status');

          // Neurotypical: constant speed
          let ntStart = performance.now();
          // ADHD: erratic speed via random segment speeds
          let adhdProgress = 0;
          let adhdSpeed = 1.0; // multiplier
          let nextSpeedChange = 300 + Math.random()*500;
          let adhdElapsed = 0;
          let lastTime = performance.now();

          function getAdhdColor(speed) {{
            if (speed < 0.3) return 'linear-gradient(90deg,rgba(239,68,68,0.3),rgba(239,68,68,0.7))';
            if (speed > 2.0) return 'linear-gradient(90deg,rgba(16,185,129,0.3),rgba(16,185,129,0.7))';
            return 'linear-gradient(90deg,rgba(139,92,246,0.3),rgba(139,92,246,0.65))';
          }}

          function getAdhdLabel(speed) {{
            if (speed < 0.3) return '🐌 time crawling...';
            if (speed < 0.6) return '🐌 dragging...';
            if (speed > 3.0) return '⏩ racing!';
            if (speed > 2.0) return '⏩ speeding up';
            return '';
          }}

          function tick(now) {{
            const dt = now - lastTime;
            lastTime = now;

            // Neurotypical: smooth linear
            let ntElapsed = (now - ntStart) % dur;
            let ntP = (ntElapsed / dur) * 100;
            ntFill.style.width = ntP + '%';
            ntPct.textContent = Math.round(ntP) + '%';

            // ADHD: erratic
            adhdElapsed += dt;
            if (adhdElapsed > nextSpeedChange) {{
              adhdElapsed = 0;
              // Higher warp = more extreme speed changes
              const r = Math.random();
              if (r < 0.15 * (warp/10)) adhdSpeed = 0.05 + Math.random()*0.2; // near-stall
              else if (r < 0.3 * (warp/10)) adhdSpeed = 0.3 + Math.random()*0.3; // slow
              else if (r < 0.5) adhdSpeed = 0.8 + Math.random()*0.5; // normalish
              else if (r < 0.7) adhdSpeed = 1.5 + Math.random()*1.0; // fast
              else if (r < 0.85) adhdSpeed = 2.5 + Math.random()*1.5; // very fast
              else adhdSpeed = 4.0 + Math.random()*2.0; // racing
              nextSpeedChange = 200 + Math.random()*800;
              adhdFill.style.background = getAdhdColor(adhdSpeed);
            }}

            adhdProgress += (dt / dur) * 100 * adhdSpeed;
            if (adhdProgress >= 100) adhdProgress = 0;
            adhdFill.style.width = adhdProgress + '%';
            adhdPct.textContent = Math.round(adhdProgress) + '%';
            adhdStatus.textContent = getAdhdLabel(adhdSpeed);

            requestAnimationFrame(tick);
          }}
          requestAnimationFrame(tick);
        }})();
        </script>
        """, height=220)
        next_btn()

# ============================================================
# MODULE 3: WORKING MEMORY
# ============================================================
elif mod == 3:
    hero("Working Memory Overload", "Information leaks from your mental notepad")
    if not preview_card(): pass
    else:
        sci("DLPFC Hypoactivation",
            "55 fMRI studies show the DLPFC is underactive in ADHD during working memory tasks.",
            "Cortese, S. et al. (2012). <em>Toward systems neuroscience of ADHD.</em> Am J Psychiatry, 169(10), 1038–1055.",
            "22983386", "https://pubmed.ncbi.nlm.nih.gov/22983386/")
        items=["🥛 Milk","🍞 Bread","🥚 Eggs","🍌 Bananas","🧀 Cheese","🍅 Tomatoes","🥬 Lettuce","🍗 Chicken"]
        intr=["💭 Did I turn off the stove?","💭 Reply to that text","💭 What was that melody...","💭 Am I out of toothpaste?"]
        ms=st.slider("Interference",0,10,severity,key="t3s")
        if st.session_state.wm_phase=="ready":
            st.markdown("**5 seconds** to memorize a grocery list.")
            c1,c2=st.columns([3,1])
            with c1:
                if st.button("▶️ Start",key="wm_go",use_container_width=True):st.session_state.wm_phase="study";st.rerun()
            with c2:
                if st.button("Skip ⏭️",key="wm_skip",use_container_width=True):st.session_state.current_module+=1;st.rerun()
        elif st.session_state.wm_phase=="study":
            disp=list(items)
            if ms>0:
                for idx in random.sample(range(len(disp)),k=min(ms//2,len(disp))):
                    a=random.choice(["fade","replace","scramble"])
                    if a=="fade":disp[idx]=f'<span style="opacity:0.2">{disp[idx]}</span>'
                    elif a=="replace":disp[idx]=random.choice(intr)
                    else:c=list(disp[idx]);random.shuffle(c);disp[idx]=f'<span style="color:#666">{"".join(c)}</span>'
            cd=st.empty();ib=st.empty()
            h="".join(f'<div style="display:inline-block;width:24%;padding:8px;margin:2px"><div class="task-item">{it}</div></div>' for it in disp)
            for s in range(5,0,-1):
                cd.markdown(f"⏳ **{s}s**");ib.markdown(f'<div>{h}</div>',unsafe_allow_html=True);time.sleep(1)
            cd.empty();ib.empty();st.session_state.wm_phase="recall";st.rerun()
        elif st.session_state.wm_phase=="recall":
            r=st.text_input("Items (comma-separated):",key="wm_r",placeholder="milk, bread...")
            if st.button("Check",key="wm_c") and r:
                recalled=set(w.strip().lower() for w in r.split(","))
                actual=set(it.split(" ",1)[1].lower() for it in items)
                score=len(recalled&actual)
                save_score("memory",recalled=score,total=len(actual))
                st.markdown(f'<div class="result-card"><p style="font-size:1.3rem;text-align:center;font-weight:600">{score}/{len(actual)} remembered</p></div>',unsafe_allow_html=True)
            c1,c2,c3=st.columns(3)
            with c1:
                if st.button("🔄 Retry",key="wm_rt"):st.session_state.wm_phase="ready";st.rerun()
            with c2:
                if st.button("Continue ➡️",key="wm_nx"):st.session_state.current_module+=1;st.rerun()
            with c3:
                if st.button("Skip ⏭️",key="wm_skp2"):st.session_state.current_module+=1;st.rerun()

# ============================================================
# MODULE 4: TASK PARALYSIS
# ============================================================
elif mod == 4:
    hero("Task Paralysis", "When everything feels equally urgent, nothing gets done")
    if not preview_card(): pass
    else:
        sci("PFC Executive Dysfunction",
            "Dopamine/norepinephrine imbalances impair task sequencing and initiation.",
            "Arnsten, A.F.T. (2009). <em>Toward a new understanding of ADHD pathophysiology.</em> CNS Drugs, 23 Suppl 1, 33–41.",
            "19621976", "https://pubmed.ncbi.nlm.nih.gov/19621976/")
        ts=st.slider("Chaos",0,10,severity,key="t4s")
        base=["Reply to urgent email","Buy groceries","Do laundry","Study for exam","Call dentist","Water plants"]
        extra=["Tax deadline TOMORROW!","Forgot the dog","Mom called twice NOW","Assignment due 2h","Almost out of meds","Missed meeting 30min ago"]
        tasks=list(base)
        if ts>0:tasks.extend(random.sample(extra,k=min(ts,len(extra))));random.shuffle(tasks)
        for i,t in enumerate(tasks):
            if ts>0 and random.random()<ts/12:pri=random.choice(["🔴 URGENT","🟡 MED","🟢 LOW"])
            elif any(k in t.lower() for k in ["urgent","now","tomorrow","due","missed"]):pri="🔴 URGENT"
            elif any(k in t.lower() for k in ["call","buy","forgot","med"]):pri="🟡 MED"
            else:pri="🟢 LOW"
            st.markdown(f'<div class="task-item"><b>{i+1}.</b> {pri} — {t}</div>',unsafe_allow_html=True)
        if ts>3:st.markdown('<div class="thought">💭 Where do I even start?</div>',unsafe_allow_html=True)
        picks=st.text_input("Top 3 urgent (e.g. 1,4,7):",key="t4p")
        if st.button("Submit",key="t4sub") and picks:
            try:
                nums=[int(x.strip()) for x in picks.split(",")]
                picked=[tasks[n-1] for n in nums if 1<=n<=len(tasks)]
                ukw=["urgent","now","tomorrow","due","missed","med"]
                real=[t for t in tasks if any(k in t.lower() for k in ukw)]
                hit=len([t for t in picked if t in real])
                save_score("paralysis",hits=hit,total=len(picked))
                st.markdown(f'<div class="result-card"><p style="text-align:center;font-weight:600">{hit} genuinely urgent out of {len(picked)}</p></div>',unsafe_allow_html=True)
            except:st.error("Enter valid numbers.")
        next_btn()

# ============================================================
# MODULE 5: HYPERFOCUS
# ============================================================
elif mod == 5:
    hero("Hyperfocus vs. Distraction", "Attention regulation, not attention deficit")
    if not preview_card(): pass
    else:
        sci("Dopamine Reward Pathway",
            "PET shows reduced dopamine in the nucleus accumbens. Boring=starved; stimulating=hyperfocus.",
            "Volkow, N.D. et al. (2009). <em>Evaluating dopamine reward pathway in ADHD.</em> JAMA, 302(10), 1084–1091.",
            "19738093", "https://pubmed.ncbi.nlm.nih.gov/19738093/")
        cb,cf=st.columns(2)
        with cb:
            st.markdown("#### 😴 Boring Task")
            txt="The elderly gentleman entered the elevator and pressed the seventh level. He remembered the envelope left at the entrance. The receptionist never seemed to remember his name despite seeing her every evening."
            actual=txt.lower().count('e');hs=st.slider("Distractions",0,10,severity,key="t5s")
            d=txt
            if hs>3:
                wl=d.split()
                for p in sorted(random.sample(range(len(wl)),k=min(hs//2,len(wl))),reverse=True):
                    wl.insert(p,f'<span style="font-size:1.2rem">{random.choice(["🔔","📱","⚡","💬"])}</span>')
                d=" ".join(wl)
            st.markdown(f'<div class="demo-box" style="line-height:1.8">{d}</div>',unsafe_allow_html=True)
            ea=st.number_input("Count of 'e':",0,100,0,key="t5e")
            if st.button("Check",key="t5c"):
                save_score("hyperfocus_boring",error=abs(ea-actual),actual=actual)
                if abs(ea-actual)==0:st.success(f"Correct! {actual} e's.")
                elif abs(ea-actual)<=3:st.warning(f"Close! Actual: {actual}")
                else:st.error(f"Actual: {actual}.")
        with cf:
            st.markdown("#### 🔥 Stimulating Task")
            if not st.session_state.puzzle_word:
                ws=["NEUROSCIENCE","DOPAMINE","SYNAPSE","CORTEX","IMPULSE","MEMORY"]
                st.session_state.puzzle_word=random.choice(ws);w=st.session_state.puzzle_word
                idx=random.sample(range(len(w)),k=len(w)//3);d=list(w)
                for i in idx:d[i]="_"
                st.session_state.puzzle_display="".join(d)
            st.markdown(f'<div class="demo-box" style="text-align:center"><p style="font-size:2rem;font-weight:700;letter-spacing:8px;color:{accent}">{st.session_state.puzzle_display}</p></div>',unsafe_allow_html=True)
            g=st.text_input("Guess:",key="t5g")
            if st.button("Submit",key="t5sub"):
                ok=g.upper()==st.session_state.puzzle_word
                save_score("hyperfocus_puzzle",solved=ok)
                if ok:st.success("🎉 Correct!");st.balloons()
                else:st.error(f"Word was **{st.session_state.puzzle_word}**")
                ws=["NEUROSCIENCE","DOPAMINE","SYNAPSE","CORTEX","IMPULSE","MEMORY"]
                st.session_state.puzzle_word=random.choice(ws);w=st.session_state.puzzle_word
                idx=random.sample(range(len(w)),k=len(w)//3);d=list(w)
                for i in idx:d[i]="_"
                st.session_state.puzzle_display="".join(d)
        next_btn()

# ============================================================
# MODULE 6: EMOTIONAL DYSREGULATION
# ============================================================
elif mod == 6:
    hero("Emotional Dysregulation", "Amplified reactions from weakened amygdala-PFC connectivity")
    if not preview_card(): pass
    else:
        sci("Amygdala-PFC Connectivity",
            "The amygdala has weakened connectivity with the PFC in ADHD, causing amplified emotional responses.",
            "Shaw, P. et al. (2014). <em>Emotion dysregulation in ADHD.</em> Am J Psychiatry, 171(3), 276–293.",
            "24480998", "https://pubmed.ncbi.nlm.nih.gov/24480998/")
        st.markdown("### 💬 Rate your emotional intensity (1=calm, 10=overwhelming)")
        scenarios=[
            ("📱","Friend texts 'Hey, free?' then 20 min later: 'nvm'","Plans changed. ADHD: 'They don't want to see me.'"),
            ("💼","Boss says: 'Can we talk later?'","Likely routine. ADHD: Panic spiral — 'Am I fired?'"),
            ("💬","You text someone. 3 hours. No reply.","They're busy. ADHD: 'They hate me.'"),
            ("📝","Colleague: 'Your report was... fine.'","Adequate. ADHD: '\"Fine\" means terrible.'"),
            ("👥","Friends plan without inviting you.","Oversight. ADHD: 'Deliberate exclusion.'"),
        ]
        total=0
        for i,(emoji,sit,exp) in enumerate(scenarios):
            st.markdown(f'<div class="emo-card"><b>{emoji} Scenario {i+1}:</b> {sit}</div>',unsafe_allow_html=True)
            r=st.slider(f"Intensity",1,10,5,key=f"emo_{i}")
            total+=r
            with st.expander("💡 ADHD vs Neurotypical"):
                st.markdown(f"**Neurotypical:** {exp}")
        avg=total/len(scenarios)
        save_score("emotional",avg_intensity=round(avg,1))
        st.markdown(f'<div class="result-card"><p style="font-size:1.2rem;text-align:center;font-weight:600">Avg intensity: {avg:.1f}/10</p><p style="text-align:center;color:{tm};font-size:.9rem">{"Scores above 6 are common in ADHD." if avg>6 else "Most ADHD adults score 6+."}</p></div>',unsafe_allow_html=True)
        next_btn()

# ============================================================
# MODULE 7: DMN
# ============================================================
elif mod == 7:
    hero("Internal Monologue", "The Default Mode Network won't stop talking")
    if not preview_card(): pass
    else:
        sci("DMN Interference",
            "In ADHD the DMN doesn't deactivate during tasks — intrusive thoughts compete with focus.",
            "Sonuga-Barke & Castellanos (2007). <em>Spontaneous attentional fluctuations.</em> Neurosci Biobehav Rev, 31(7), 977–986.",
            "17445893", "https://pubmed.ncbi.nlm.nih.gov/17445893/")
        ds=st.slider("DMN level",0,10,severity,key="t6s")
        passage=["Neuroplasticity is the brain's ability to reorganize by forming new neural connections.",
            "This occurs primarily in the hippocampus and prefrontal cortex.",
            "It allows neurons to compensate for injury and adapt.",
            "A meta-analysis found exercise significantly increases BDNF, a key neuroplasticity protein.",
            "Hölzel et al. (2011) showed 8 weeks of meditation increases hippocampal grey matter."]
        thoughts=["Did I lock the door?","What time is it?","Text mom","What's for dinner?","That was awkward","Reschedule appt","Phone buzzing?","Song stuck in head","Forgot deadline!"]
        for s in passage:
            st.markdown(f'<div class="demo-box" style="margin:4px 0;padding:12px 18px">{s}</div>',unsafe_allow_html=True)
            if ds>0 and random.random()<ds/7:
                st.markdown(f'<div class="thought">💭 {random.choice(thoughts)}</div>',unsafe_allow_html=True)
        st.markdown("---")
        q1=st.text_input("1. Where does neuroplasticity occur?",key="dq1")
        q2=st.text_input("2. What protein does exercise increase?",key="dq2")
        q3=st.text_input("3. How many weeks of meditation?",key="dq3")
        if st.button("Check",key="dc"):
            sc=0
            if q1 and any(k in q1.lower() for k in ["hippocampus","prefrontal"]):sc+=1
            if q2 and "bdnf" in q2.lower():sc+=1
            if q3 and "8" in q3:sc+=1
            save_score("dmn",correct=sc,total=3)
            st.markdown(f'<div class="result-card"><p style="text-align:center;font-weight:600">{sc}/3 correct</p></div>',unsafe_allow_html=True)
        next_btn()

# ============================================================
# MODULE 8: COGNITIVE LOAD
# ============================================================
elif mod == 8:
    hero("Cognitive Load Stacking", "Real life means juggling everything at once")
    if not preview_card(): pass
    else:
        sci("Compound Functional Impairment",
            "ADHD symptoms compound — working memory, attention, and motor tasks overlap, creating exhaustion.",
            "Adler, L.A. et al. (2017). <em>Functional impairment in adults with ADHD.</em> J Atten Disord, 21(10), 846–857.",
            "24866109", "https://pubmed.ncbi.nlm.nih.gov/24866109/")
        st.markdown("**LEFT:** Click to fly · **RIGHT:** Type each word & press Enter · **Do both for 45s!**")
        html_path=os.path.join(os.path.dirname(__file__),"flappy_component.html")
        with open(html_path,"r",encoding="utf-8") as f:
            st.components.v1.html(f.read(),height=500,scrolling=False)
        next_btn("Finish → See results 🏁")

# ============================================================
# MODULE 9: RESULTS + RADAR + DOWNLOAD
# ============================================================
elif mod >= 9:
    hero("Your ADHD Experience Summary", "Personalized results across all modules")
    scores = st.session_state.scores

    # Build radar chart data
    categories = ["Reading", "Time Est.", "Memory", "Prioritize", "Boring Task", "Puzzle", "Emotional", "DMN Quiz"]
    values = []
    labels = []

    # Normalize each score to 0-10 scale
    if "reading" in scores:
        values.append(10 if scores["reading"]["correct"] else 3); labels.append("✅" if scores["reading"]["correct"] else "❌")
    else: values.append(0); labels.append("—")
    if "time" in scores:
        v = max(0, 10 - scores["time"]["error"]); values.append(round(v, 1)); labels.append(f'{scores["time"]["error"]}s off')
    else: values.append(0); labels.append("—")
    if "memory" in scores:
        v = scores["memory"]["recalled"]/scores["memory"]["total"]*10; values.append(round(v,1)); labels.append(f'{scores["memory"]["recalled"]}/{scores["memory"]["total"]}')
    else: values.append(0); labels.append("—")
    if "paralysis" in scores:
        v = scores["paralysis"]["hits"]/max(1,scores["paralysis"]["total"])*10; values.append(round(v,1)); labels.append(f'{scores["paralysis"]["hits"]}/{scores["paralysis"]["total"]}')
    else: values.append(0); labels.append("—")
    if "hyperfocus_boring" in scores:
        v = max(0, 10 - scores["hyperfocus_boring"]["error"]); values.append(round(v,1)); labels.append(f'{scores["hyperfocus_boring"]["error"]} off')
    else: values.append(0); labels.append("—")
    if "hyperfocus_puzzle" in scores:
        values.append(10 if scores["hyperfocus_puzzle"]["solved"] else 2); labels.append("✅" if scores["hyperfocus_puzzle"]["solved"] else "❌")
    else: values.append(0); labels.append("—")
    if "emotional" in scores:
        values.append(round(scores["emotional"]["avg_intensity"],1)); labels.append(f'{scores["emotional"]["avg_intensity"]}/10')
    else: values.append(0); labels.append("—")
    if "dmn" in scores:
        v = scores["dmn"]["correct"]/scores["dmn"]["total"]*10; values.append(round(v,1)); labels.append(f'{scores["dmn"]["correct"]}/{scores["dmn"]["total"]}')
    else: values.append(0); labels.append("—")

    if any(v > 0 for v in values):
        fig = go.Figure()
        fig.add_trace(go.Scatterpolar(
            r=values + [values[0]],
            theta=categories + [categories[0]],
            fill='toself',
            fillcolor=f'rgba({int(accent[1:3],16)},{int(accent[3:5],16)},{int(accent[5:7],16)},0.2)',
            line=dict(color=accent, width=2),
            name='Your Scores',
            text=labels + [labels[0]],
            hovertemplate='%{theta}: %{text}<extra></extra>'
        ))
        fig.update_layout(
            polar=dict(
                bgcolor='rgba(0,0,0,0)' if is_dark else 'rgba(255,255,255,0.5)',
                radialaxis=dict(visible=True, range=[0, 10], tickfont=dict(size=10, color=tm),
                    gridcolor='rgba(139,92,246,0.15)'),
                angularaxis=dict(tickfont=dict(size=11, color=tc), gridcolor='rgba(139,92,246,0.1)')
            ),
            showlegend=False,
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            margin=dict(l=60, r=60, t=30, b=30),
            height=400,
        )
        st.plotly_chart(fig, use_container_width=True)

    # Score cards grid
    metrics = []
    if "reading" in scores: metrics.append(("📖 Reading","✅ Understood" if scores["reading"]["correct"] else "❌ Missed"))
    if "time" in scores: metrics.append(("⏰ Time",f'{scores["time"]["error"]}s off'))
    if "memory" in scores: metrics.append(("🧠 Memory",f'{scores["memory"]["recalled"]}/{scores["memory"]["total"]}'))
    if "paralysis" in scores: metrics.append(("🎯 Priority",f'{scores["paralysis"]["hits"]}/{scores["paralysis"]["total"]} urgent'))
    if "hyperfocus_boring" in scores: metrics.append(("😴 Boring",f'{scores["hyperfocus_boring"]["error"]} off'))
    if "hyperfocus_puzzle" in scores: metrics.append(("🔥 Puzzle","✅" if scores["hyperfocus_puzzle"]["solved"] else "❌"))
    if "emotional" in scores: metrics.append(("😤 Emotional",f'{scores["emotional"]["avg_intensity"]}/10'))
    if "dmn" in scores: metrics.append(("💭 DMN",f'{scores["dmn"]["correct"]}/{scores["dmn"]["total"]}'))

    if metrics:
        cols = st.columns(min(4, len(metrics)))
        for i,(l,v) in enumerate(metrics):
            with cols[i%len(cols)]:
                st.markdown(f'<div class="result-card"><p style="text-align:center;font-size:.8rem;color:{tm}">{l}</p><p style="text-align:center;font-size:1.3rem;font-weight:700;color:{accent}">{v}</p></div>',unsafe_allow_html=True)

    # Download results
    st.markdown("---")
    st.markdown("### 📥 Download Your Results")
    summary_lines = ["ADHD Perception Spectrum — Results Summary", "="*45, ""]
    for l, v in metrics:
        summary_lines.append(f"{l}: {v}")
    summary_lines.extend(["", "---", "ADHD is not laziness. It is a neurodevelopmental condition", "rooted in measurable brain differences.", "",
        "All scientific claims linked to peer-reviewed PubMed papers.", "Not a diagnostic tool."])
    summary_text = "\n".join(summary_lines)
    st.download_button("📄 Download results (.txt)", summary_text, file_name="adhd_results.txt", mime="text/plain", use_container_width=True)

    st.markdown(f'<div class="demo-box"><b>Remember:</b> ADHD is not laziness, lack of willpower, or a character flaw. It is a neurodevelopmental condition rooted in measurable brain differences.</div>',unsafe_allow_html=True)
    if st.button("🔄 Restart",key="restart",use_container_width=True):
        for k in defaults:st.session_state[k]=defaults[k]
        st.rerun()

# Footer
st.markdown("---")
st.markdown(f'<div style="text-align:center;padding:20px 0;color:{tm}"><p style="font-size:.85rem">🧠 <b>ADHD Perception Spectrum</b> · All claims linked to PubMed · <em>Not a diagnostic tool.</em></p></div>',unsafe_allow_html=True)
