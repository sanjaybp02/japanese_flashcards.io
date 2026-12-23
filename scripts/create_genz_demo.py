"""Gen Z-style explainer cut of the app (no emoji): hook, slangy pop-in captions, numbered callout
annotations with arrows pointing at the real UI, punch-zooms, flash transitions, floating kana, and an
original synthesized beat + SFX synced to the captions.

Usage (repo root):  python -m http.server 8791  (other terminal), then
    python -X utf8 -I scripts/create_genz_demo.py
Outputs (git-ignored): recordings/genz/kana_genz.mp4 (1080x1920, with audio), kana_genz_silent.mp4
Requires: playwright (+chromium), numpy, ffmpeg on PATH.
"""
import os, re, shutil, subprocess, time, wave
import numpy as np
from playwright.sync_api import sync_playwright

BASE = os.environ.get("BASE", "http://localhost:8791/")
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "recordings", "genz")
os.makedirs(OUT, exist_ok=True)
W, H = 390, 844

JS = r"""
(() => {
  if (window.__g) return;
  const st = document.createElement('style');
  st.textContent = `
  #g-cap{position:fixed;left:10px;right:10px;bottom:26px;z-index:99998;text-align:center;pointer-events:none}
  #g-cap .pill{display:inline-block;padding:12px 18px;border-radius:20px;color:#fff;font:900 24px/1.15 Inter,system-ui,sans-serif;
    letter-spacing:-.3px;background:linear-gradient(120deg,#ff2d95,#8a2be2);box-shadow:0 6px 0 #1b0a2e,0 12px 26px rgba(0,0,0,.4);
    transform:rotate(-2deg);animation:gpop .38s cubic-bezier(.2,1.6,.4,1) both;border:3px solid #fff}
  #g-cap .pill.alt{background:linear-gradient(120deg,#c6ff00,#00e5ff);color:#101010;border-color:#101010;transform:rotate(1.5deg)}
  #g-cap small{display:block;font:700 13px/1.25 Inter,system-ui,sans-serif;opacity:.92;margin-top:4px}
  @keyframes gpop{0%{transform:scale(.3) rotate(-8deg);opacity:0}100%{opacity:1}}
  .g-ring{position:fixed;z-index:99995;border:4px solid #c6ff00;border-radius:20px;pointer-events:none;
    box-shadow:0 0 0 4px #101010,0 0 24px 6px rgba(198,255,0,.6);animation:gring .7s ease-in-out infinite}
  @keyframes gring{50%{transform:scale(1.07)}}
  .g-tap{position:fixed;z-index:99999;width:60px;height:60px;margin:-30px 0 0 -30px;border-radius:50%;pointer-events:none;
    background:rgba(255,45,149,.45);border:4px solid #fff;animation:gtap .55s ease-out forwards}
  @keyframes gtap{from{transform:scale(.3);opacity:1}to{transform:scale(1.7);opacity:0}}
  .g-stk{position:fixed;z-index:99994;font:900 40px 'Yu Gothic',system-ui,sans-serif;color:#fff;text-shadow:0 3px 0 #101010,0 0 14px #ff2d95;
    pointer-events:none;animation:gstk 1.6s ease-out forwards}
  @keyframes gstk{from{transform:translateY(0) scale(.5) rotate(0);opacity:1}to{transform:translateY(-280px) scale(1.3) rotate(25deg);opacity:0}}
  #g-flash{position:fixed;inset:0;z-index:100001;background:#fff;opacity:0;pointer-events:none}
  /* callout annotations */
  #g-svg{position:fixed;inset:0;width:100%;height:100%;z-index:99996;pointer-events:none}
  #g-svg .ln{stroke:#101010;stroke-width:7;stroke-linecap:round;fill:none}
  #g-svg .ln2{stroke:#c6ff00;stroke-width:3.5;stroke-linecap:round;fill:none;stroke-dasharray:var(--len);stroke-dashoffset:var(--len);animation:gdraw .35s .1s ease-out forwards}
  @keyframes gdraw{to{stroke-dashoffset:0}}
  #g-svg .dot{fill:#c6ff00;stroke:#101010;stroke-width:3;animation:gdotpop .3s .35s both}
  @keyframes gdotpop{from{r:0}to{r:7}}
  .g-note{position:fixed;z-index:99997;display:flex;align-items:center;gap:7px;padding:7px 11px 7px 7px;border-radius:12px;background:#101010;
    color:#fff;font:800 13.5px/1.15 Inter,system-ui,sans-serif;border:2.5px solid #c6ff00;box-shadow:0 5px 14px rgba(0,0,0,.45);
    max-width:170px;pointer-events:none;animation:gpop .32s cubic-bezier(.2,1.6,.4,1) both}
  .g-note i{flex:0 0 auto;width:22px;height:22px;border-radius:50%;background:#c6ff00;color:#101010;font:900 13px/22px Inter,system-ui,sans-serif;text-align:center;font-style:normal}
  #g-card{position:fixed;inset:0;z-index:100000;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:14px;
    text-align:center;padding:28px;color:#fff;font-family:Inter,system-ui,sans-serif;opacity:0;pointer-events:none;background:#0d0d14}
  #g-card.on{opacity:1}
  #g-card .hook{font:900 38px/1.12 Inter,system-ui,sans-serif;letter-spacing:-1px}
  #g-card .hook b{background:linear-gradient(120deg,#ff2d95,#c6ff00);-webkit-background-clip:text;color:transparent}
  #g-card .sub{font:700 17px Inter,system-ui,sans-serif;opacity:.8}
  #g-card .big{font:900 92px/1 'Yu Gothic',system-ui,sans-serif;background:linear-gradient(120deg,#ff2d95,#ffb300);-webkit-background-clip:text;color:transparent}
  #g-card .url{background:#c6ff00;color:#101010;font:900 19px Inter,system-ui,sans-serif;padding:12px 22px;border-radius:99px;box-shadow:0 5px 0 #fff3}
  #g-card .tags{display:flex;flex-wrap:wrap;gap:8px;justify-content:center}
  #g-card .tags span{background:#ffffff1f;border:2px solid #ffffff55;padding:6px 12px;border-radius:99px;font:800 14px Inter,system-ui,sans-serif}
  @keyframes gglitch{0%,100%{transform:translate(0)}20%{transform:translate(-4px,2px)}40%{transform:translate(4px,-2px)}60%{transform:translate(-3px,-3px)}80%{transform:translate(3px,3px)}}
  #g-card.glitch .hook,#g-card.glitch .big{animation:gglitch .25s steps(2) 6}
  `;
  document.head.appendChild(st);
  const cap = document.createElement('div'); cap.id='g-cap'; document.body.appendChild(cap);
  const flash = document.createElement('div'); flash.id='g-flash'; document.body.appendChild(flash);
  const card = document.createElement('div'); card.id='g-card'; document.body.appendChild(card);
  const NS='http://www.w3.org/2000/svg';
  const svg = document.createElementNS(NS,'svg'); svg.id='g-svg'; document.body.appendChild(svg);
  const $ = s => document.querySelector(s);
  window.__g = {
    cap(t, s, alt){ cap.innerHTML=''; const p=document.createElement('div'); p.className='pill'+(alt?' alt':'');
      p.innerHTML = t + (s?'<small>'+s+'</small>':''); cap.appendChild(p); },
    uncap(){ cap.innerHTML=''; },
    ring(sel,pad=6){ document.querySelectorAll('.g-ring').forEach(e=>e.remove()); if(!sel) return; const el=$(sel); if(!el) return;
      const r=el.getBoundingClientRect(); const d=document.createElement('div'); d.className='g-ring';
      d.style.cssText=`left:${r.left-pad}px;top:${r.top-pad}px;width:${r.width+pad*2}px;height:${r.height+pad*2}px`; document.body.appendChild(d); },
    // numbered callout with an arrow to the element; (dx,dy) = label offset from the element centre
    note(sel,text,dx,dy,num){ const el=$(sel); if(!el) return; const r=el.getBoundingClientRect();
      const tx=r.left+r.width/2, ty=r.top+r.height/2;
      const lab=document.createElement('div'); lab.className='g-note'; lab.innerHTML=(num?`<i>${num}</i>`:'')+`<span>${text}</span>`;
      document.body.appendChild(lab); const w=lab.offsetWidth,h=lab.offsetHeight;
      let lx=tx+dx-w/2, ly=ty+dy-h/2; lx=Math.max(8,Math.min(innerWidth-w-8,lx)); ly=Math.max(8,Math.min(innerHeight-h-80,ly));
      lab.style.left=lx+'px'; lab.style.top=ly+'px';
      const cx=lx+w/2, cy=ly+h/2, vx=tx-cx, vy=ty-cy;
      const s=Math.min(vx?(w/2)/Math.abs(vx):1e9, vy?(h/2)/Math.abs(vy):1e9); const x1=cx+vx*s, y1=cy+vy*s;
      const len=Math.hypot(tx-x1,ty-y1);
      for(const c of ['ln','ln2']){ const l=document.createElementNS(NS,'line'); l.setAttribute('class',c);
        l.setAttribute('x1',x1); l.setAttribute('y1',y1); l.setAttribute('x2',tx); l.setAttribute('y2',ty); l.style.setProperty('--len',len); svg.appendChild(l); }
      const dt=document.createElementNS(NS,'circle'); dt.setAttribute('class','dot'); dt.setAttribute('cx',tx); dt.setAttribute('cy',ty); svg.appendChild(dt); },
    unnote(){ document.querySelectorAll('.g-note').forEach(e=>e.remove()); svg.innerHTML=''; },
    tap(sel){ const el=$(sel); if(!el) return; const r=el.getBoundingClientRect(); const d=document.createElement('div'); d.className='g-tap';
      d.style.left=(r.left+r.width/2)+'px'; d.style.top=(r.top+r.height/2)+'px'; document.body.appendChild(d); setTimeout(()=>d.remove(),600); },
    stickers(list){ list.forEach((e,i)=>setTimeout(()=>{ const d=document.createElement('div'); d.className='g-stk'; d.textContent=e;
      d.style.left=(30+Math.random()*300)+'px'; d.style.top=(520+Math.random()*180)+'px'; document.body.appendChild(d); setTimeout(()=>d.remove(),1700); }, i*110)); },
    flash(){ flash.animate([{opacity:.95},{opacity:0}],{duration:260}); },
    punch(){ const el=$('#card-scene'); el&&el.animate([{transform:'scale(1)'},{transform:'scale(1.07)'},{transform:'scale(1)'}],{duration:240}); },
    shake(){ const el=$('#card-scene'); el&&el.animate([{transform:'translateX(0)'},{transform:'translateX(-9px)'},{transform:'translateX(9px)'},{transform:'translateX(-6px)'},{transform:'translateX(0)'}],{duration:300}); },
    card(html,cls){ if(html===null){card.classList.remove('on','glitch');return;} card.innerHTML=html; card.className='on '+(cls||''); },
  };
})();
"""

HOOK = ('<div class="big">日本語</div><div class="hook">POV: you said<br>you\'d learn <b>Japanese</b><br>this year</div>'
        '<div class="sub">(spoiler: it\'s December)</div>')
OUTRO = ('<div class="big">あ</div><div class="hook" style="font-size:40px">free. no ads.<br><b>no cap.</b></div>'
         '<div class="tags"><span>ひらがな</span><span>カタカナ</span><span>数字</span><span>N5 漢字</span>'
         '<span>spaced reps</span><span>offline</span><span>dark mode</span><span>sync</span></div>'
         '<div class="url">japanese-flash-cards.web.app</div><div class="sub">link in comments &middot; add it to ur home screen</div>')
KANA = ["あ", "カ", "日", "い", "ウ", "漢", "ん", "ル"]


def run():
    events = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        vd = os.path.join(OUT, "_vid"); shutil.rmtree(vd, ignore_errors=True)
        ctx = b.new_context(viewport={"width": W, "height": H}, device_scale_factor=2, is_mobile=True, has_touch=True,
                            service_workers="block", record_video_dir=vd, record_video_size={"width": W, "height": H})
        t0 = time.perf_counter()
        pg = ctx.new_page()
        pg.add_init_script("localStorage.setItem('kana-skip-sync','true');"
                           "if(!localStorage.getItem('kana-srs'))localStorage.setItem('kana-srs',JSON.stringify("
                           "{'か':{s:1,d:1,t:1},'き':{s:1,d:1,t:1},'く':{s:1,d:1,t:1}}))")
        pg.goto(BASE); pg.wait_for_timeout(700)
        pg.evaluate(JS)
        now = lambda: time.perf_counter() - t0
        ev = lambda k: events.append((now(), k))
        wait = pg.wait_for_timeout

        def cap(t, s="", ms=1200, alt=False, stick=False):
            ev("pop"); pg.evaluate("([t,s,a])=>__g.cap(t,s,a)", [t, s, alt])
            if stick: pg.evaluate("l=>__g.stickers(l)", KANA[:4] if stick is True else stick)
            wait(ms)

        def notes(items, hold=1800, gap=420):
            """items: (selector, text, dx, dy). Reveal numbered callouts one by one, then hold."""
            for n, (sel, text, dx, dy) in enumerate(items, 1):
                ev("note"); pg.evaluate("([s,t,x,y,n])=>__g.note(s,t,x,y,n)", [sel, text, dx, dy, n]); wait(gap)
            wait(hold)
            pg.evaluate("__g.unnote()")

        def ring(sel, pad=6): pg.evaluate("([s,p])=>__g.ring(s,p)", [sel, pad])
        def unring(): pg.evaluate("__g.ring(null)")

        def tap(sel, w=500, punch=True):
            ev("tap"); pg.evaluate("s=>__g.tap(s)", sel); wait(90)
            pg.click(sel)
            if punch: pg.evaluate("__g.punch()")
            wait(w)

        def flash(): ev("whoosh"); pg.evaluate("__g.flash()")

        # ---- hook ----
        pg.evaluate("([h,c])=>__g.card(h,c)", [HOOK, "glitch"]); ev("boom"); wait(2200)
        flash(); pg.evaluate("__g.card(null)"); wait(250)

        # ---- 1. the card front ----
        cap("meet the card", "one kana per card. that's the whole game.", 500, stick=True)
        notes([("#front-badge", "which deck + group", -75, -70),
               ("#front-char", "the character", 95, -40),
               (".card-hint", "tap anywhere to flip", 0, 95)], hold=1500)
        tap("#card-scene", 700)

        # ---- 2. the card back ----
        cap("flip it. get the answer.", "", 400, alt=True)
        notes([("#romaji-pill", "romaji reading", 105, 55),
               ("#speaker-back", "tap to hear it", 90, 60),
               ("#back-badge", "what this side shows", 100, -55)], hold=1500)
        tap("#card-scene", 500)

        # ---- 3. mark known + progress ----
        flash(); cap("mark what you know", "the app keeps score for you", 400, stick=True)
        tap("#next-btn", 350, False)
        tap("#mark-btn", 500); ev("good")
        tap("#next-btn", 350, False); tap("#mark-btn", 500); ev("good")
        notes([("#mark-btn", "turns green when known", -75, -62),
               ("#known-label", "how many u know + %", -40, -48),
               (".bar-known-track", "green progress bar", 70, 50),
               ("#pos-label", "which card ur on", 30, -48)], hold=1400, gap=450)

        # ---- 4. decks ----
        flash(); cap("5 decks. zero excuses.", "", 300, alt=True)
        for s, nm in (("katakana", "katakana"), ("numbers", "numbers"), ("kanji", "N5 kanji")):
            ring(f'[data-script="{s}"]', 4); tap(f'[data-script="{s}"]', 450); ev("whoosh")
            cnt = pg.inner_text("#pos-label").split("/")[-1].strip()
            pg.evaluate("([s,t])=>__g.note(s,t,0,62,1)", ['[data-script="%s"]' % s, f"{nm}: {cnt} cards"]); ev("note")
            wait(1000); pg.evaluate("__g.unnote()")
        unring(); tap('[data-script="both"]', 500); ev("whoosh")
        pg.evaluate("__g.note('[data-script=\"both\"]','hiragana + katakana mixed',0,62,1)"); ev("note"); wait(1100)
        pg.evaluate("__g.unnote()"); tap('[data-script="hiragana"]', 350)

        # ---- 5. grid ----
        flash(); cap("the grid = ur report card", "", 300, stick=True)
        tap("#grid-btn", 700, False)
        notes([(".grid-filter-pills", "filter: mastered / not yet", 0, 75),
               ("#grid-stats-label", "total mastered", 0, -50)], hold=1300, gap=500)
        pg.evaluate("__g.uncap()"); pg.click("#grid-close-bottom-btn"); wait(450)

        # ---- 6. shuffle ----
        flash(); cap("shuffle so u can't cheat", "no memorizing the order", 300, alt=True)
        ring("#shuffle-btn", 6); wait(500); tap("#shuffle-btn", 800); unring()

        # ---- 7. revision quiz ----
        flash(); cap("revision mode = the quiz", "wrong answers come back fast", 300)
        tap("#mode-revision-btn", 500)
        pg.evaluate("__g.note('#mode-revision-btn','switch modes any time',-70,60,1)"); ev("note"); wait(1400); pg.evaluate("__g.unnote()")
        tap("#card-scene", 650)
        answers = {"あ": "A", "い": "I", "う": "U", "え": "E", "お": "O"}
        for i, mode in enumerate(("right", "wrong", "right")):
            ch = pg.inner_text("#front-char").strip()
            want = answers.get(ch)
            opts = pg.query_selector_all(".quiz-option-btn")
            correct = next((o for o in opts if want and re.sub(r"^\d+\s*", "", o.inner_text().strip()).upper() == want), opts[0])
            pick = correct if mode == "right" else next(o for o in opts if o is not correct)
            if i == 0:
                notes([(".quiz-option-btn", "pick the right reading", 40, 120)], hold=500, gap=300)
            pg.evaluate("el=>{const r=el.getBoundingClientRect();const d=document.createElement('div');d.className='g-tap';"
                        "d.style.left=(r.left+r.width/2)+'px';d.style.top=(r.top+r.height/2)+'px';document.body.appendChild(d);}", pick)
            ev("tap"); wait(100); pick.click(); ev("good" if mode == "right" else "bad")
            if mode == "right": pg.evaluate("__g.stickers(['正解','○','◎'])");
            else:
                pg.evaluate("__g.shake()"); pg.evaluate("__g.cap('missed one? no stress','it comes back in 10 min',true)"); ev("pop")
            wait(1100)
            if i == 1: pg.evaluate("__g.uncap()")
            pg.click("#next-btn"); wait(350); pg.click("#card-scene"); wait(450)

        # ---- 8. spaced repetition ----
        if pg.is_visible("#due-chip"):
            cap("spaced repetition", "the app tells u what to review", 300, alt=True)
            items = [("#due-chip", "cards due for review now", -40, 62)]
            if pg.is_visible("#streak-badge"): items.append(("#streak-badge", "right answers in a row", 40, 62))
            notes(items, hold=1300, gap=500)

        # ---- 9. dark mode ----
        flash(); cap("2am study sesh", "dark mode hits different", 300)
        tap("#theme-toggle-btn", 700)
        notes([("#theme-toggle-btn", "light / dark switch", 85, 60)], hold=900, gap=300)
        tap("#theme-toggle-btn", 300)

        # ---- 10. sync ----
        flash(); cap("syncs to ur phone AND laptop", "sign in with google. optional.", 350, alt=True)
        if pg.query_selector("#auth-bar button"): tap("#auth-bar button", 800, False)
        notes([("#login-prompt h2", "progress follows u everywhere", 0, -92),
               ("#lp-skip-btn", "or skip: works without an account", 0, 62)], hold=900, gap=500)
        pg.evaluate("__g.uncap()")
        if pg.is_visible("#lp-skip-btn"): pg.click("#lp-skip-btn")
        wait(300)

        # ---- outro ----
        flash(); pg.evaluate("h=>__g.card(h)", OUTRO); ev("boom"); wait(3600)
        total = now()
        ctx.close()
        webm = [f for f in os.listdir(vd) if f.endswith(".webm")][0]
        shutil.move(os.path.join(vd, webm), os.path.join(OUT, "raw.webm")); shutil.rmtree(vd, ignore_errors=True)
        b.close()
    return events, total


SR = 44100


def synth(events, dur, path, offset=0.0):
    """Original lo-fi/chiptune bed in a Japanese (hirajoshi) scale + SFX at event times. No samples used."""
    n = int(SR * (dur + 1)); out = np.zeros(n, dtype=np.float32)
    bpm = 112; beat = 60 / bpm

    def add(t, sig, g=1.0):
        i = int(t * SR)
        if i < 0 or i >= n: return
        j = min(n, i + len(sig)); out[i:j] += sig[: j - i] * g

    def tone(f, d, kind="sq", vol=.2, dec=6):
        x = np.arange(int(d * SR)) / SR
        w = np.sign(np.sin(2 * np.pi * f * x)) if kind == "sq" else np.sin(2 * np.pi * f * x)
        if kind == "tri": w = 2 * np.abs(2 * (x * f % 1) - 1) - 1
        return (w * np.exp(-dec * x) * vol).astype(np.float32)

    def kick():
        x = np.arange(int(.22 * SR)) / SR
        return (np.sin(2 * np.pi * (45 + 110 * np.exp(-28 * x)) * x) * np.exp(-9 * x) * .9).astype(np.float32)

    def hat():
        x = np.arange(int(.05 * SR)) / SR
        return (np.random.default_rng(3).standard_normal(len(x)) * np.exp(-70 * x) * .12).astype(np.float32)

    hz = lambda semis: 220.0 * 2 ** (semis / 12)
    scale = [0, 2, 3, 7, 8, 12, 14, 15]          # hirajoshi
    bass = [0, 0, 8, 8, 3, 3, 7, 7]
    t, b = 0.0, 0
    rng = np.random.default_rng(7)
    while t < dur + .5:
        bar_i = int(b // 4) % len(bass)
        add(t, kick(), .75)
        add(t + beat / 2, hat(), .6)
        add(t, tone(hz(bass[bar_i] - 24), beat * .9, "tri", .33, 3))
        for k in range(2):
            note = scale[int(rng.integers(0, len(scale)))] if (b + k) % 3 else scale[(bar_i + k) % len(scale)]
            add(t + k * beat / 2, tone(hz(note), beat / 2, "sq", .06, 9))
        t += beat; b += 1
    for tm, kind in events:
        tt = max(0, tm - offset + .1)
        if kind == "pop":
            x = np.arange(int(.18 * SR)) / SR
            add(tt, (np.sin(2 * np.pi * (300 + 900 * x * 5) * x) * np.exp(-14 * x) * .5).astype(np.float32))
        elif kind == "note":
            add(tt, tone(1500, .05, "sin", .25, 60)); add(tt + .04, tone(2000, .05, "sin", .2, 60))
        elif kind == "tap":
            add(tt, tone(1100, .06, "sin", .35, 50))
        elif kind == "whoosh":
            x = np.arange(int(.3 * SR)) / SR
            nz = np.random.default_rng(5).standard_normal(len(x)); env = np.sin(np.pi * x / .3) ** 2
            add(tt, (np.convolve(nz, np.ones(40) / 40, "same") * env * .5).astype(np.float32))
        elif kind == "good":
            for k, f in enumerate((660, 880, 1320)): add(tt + k * .07, tone(f, .25, "sin", .3, 7))
        elif kind == "bad":
            for k, f in enumerate((300, 220)): add(tt + k * .1, tone(f, .3, "tri", .35, 6))
        elif kind == "boom":
            add(tt, kick(), 1.3); add(tt, tone(110, .6, "sin", .4, 5))
    out = np.tanh(out * 1.1) * .85
    fade = int(SR * 1.2); out[int(dur * SR) - fade:int(dur * SR)] *= np.linspace(1, 0, fade)
    out = out[: int(dur * SR)]
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype(np.int16).tobytes())


def encode(events, total):
    raw = os.path.join(OUT, "raw.webm"); silent = os.path.join(OUT, "kana_genz_silent.mp4")
    trim = max(0.0, next(t for t, k in events if k == "boom") - 0.15)  # skip the blank page-load frames
    events = [(t - trim, k) for t, k in events if t - trim >= 0]
    fc = ("[0:v]split[a][b];[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=30:5[bg];"
          "[b]scale=-2:1920:flags=lanczos,unsharp=5:5:0.6[fg];[bg][fg]overlay=(W-w)/2:0,fps=30")
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{trim:.2f}", "-i", raw, "-filter_complex", fc,
                           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-movflags", "+faststart", silent])
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", silent]))
    wav = os.path.join(OUT, "beat.wav"); synth(events, dur, wav)
    final = os.path.join(OUT, "kana_genz.mp4")
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", wav, "-c:v", "copy", "-c:a", "aac",
                           "-b:a", "160k", "-shortest", "-movflags", "+faststart", final])
    print("wrote", final, f"{dur:.1f}s")


if __name__ == "__main__":
    ev, tot = run()
    encode(ev, tot)
