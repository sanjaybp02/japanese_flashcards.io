"""Clean, modern "gen z but professional" explainer video of the app: confident short captions, numbered
callouts with arrows anchored to element edges (never on top of text), subtle motion, and an original
synthesized lo-fi beat + soft SFX. Frames come from Chrome's CDP screencast on an exact 9:16 viewport
(414x736), upscaled to 1080x1920, so the clip is full-frame 9:16 with no blurred bars.

Usage (repo root):  python -m http.server 8791  (other terminal), then
    python -X utf8 -I scripts/create_genz_demo.py
Outputs (git-ignored): recordings/genz/kana_promo.mp4 (with audio), kana_promo_silent.mp4
Requires: playwright (+chromium), numpy, ffmpeg on PATH.
"""
import base64, os, re, shutil, subprocess, time, wave
import numpy as np
from playwright.sync_api import sync_playwright

BASE = os.environ.get("BASE", "http://localhost:8791/")
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "recordings", "genz")
os.makedirs(OUT, exist_ok=True)
VW, VH = 414, 736            # exactly 9:16
DSF = 1080 / VW              # -> 1080x1920 device pixels

JS = r"""
(() => {
  if (window.__g) return;
  const st = document.createElement('style');
  st.textContent = `
  #g-cap{position:fixed;left:14px;right:14px;bottom:20px;z-index:99998;pointer-events:none}
  #g-cap .pill{display:block;padding:12px 16px 12px 18px;border-radius:18px;background:rgba(14,14,22,.92);color:#fff;text-align:left;
    border:1px solid rgba(255,255,255,.16);border-left:6px solid #ff5a47;box-shadow:0 10px 30px rgba(0,0,0,.4);
    animation:gslide .42s cubic-bezier(.2,.9,.3,1) both}
  #g-cap .t{display:block;font:800 21px/1.15 Inter,system-ui,sans-serif;letter-spacing:-.2px}
  #g-cap .s{display:block;font:500 13.5px/1.25 Inter,system-ui,sans-serif;opacity:.78;margin-top:3px}
  @keyframes gslide{from{opacity:0;transform:translateY(18px)}to{opacity:1;transform:none}}
  .g-ring{position:fixed;z-index:99995;border:3px solid #fff;border-radius:18px;pointer-events:none;
    box-shadow:0 0 0 3px rgba(0,0,0,.28),0 0 20px 4px rgba(255,255,255,.45);animation:gring .9s ease-in-out infinite}
  @keyframes gring{50%{transform:scale(1.05)}}
  .g-tap{position:fixed;z-index:99999;width:56px;height:56px;margin:-28px 0 0 -28px;border-radius:50%;pointer-events:none;
    background:rgba(255,255,255,.35);border:3px solid #fff;animation:gtap .55s ease-out forwards}
  @keyframes gtap{from{transform:scale(.35);opacity:1}to{transform:scale(1.6);opacity:0}}
  #g-flash{position:fixed;inset:0;z-index:100001;background:#fff;opacity:0;pointer-events:none}
  #g-svg{position:fixed;inset:0;width:100%;height:100%;z-index:99996;pointer-events:none}
  #g-svg .ln{stroke:#fff;stroke-width:6;stroke-linecap:round;fill:none}
  #g-svg .ln2{stroke:#14141c;stroke-width:2.5;stroke-linecap:round;fill:none;stroke-dasharray:var(--len);stroke-dashoffset:var(--len);animation:gdraw .35s .1s ease-out forwards}
  @keyframes gdraw{to{stroke-dashoffset:0}}
  #g-svg .dot{fill:#14141c;stroke:#fff;stroke-width:3;animation:gdotpop .3s .35s both}
  @keyframes gdotpop{from{r:0}to{r:6}}
  .g-note{position:fixed;z-index:99997;display:flex;align-items:center;gap:8px;padding:7px 12px 7px 7px;border-radius:12px;background:#fff;
    color:#14141c;font:700 13px/1.2 Inter,system-ui,sans-serif;box-shadow:0 8px 22px rgba(0,0,0,.35);max-width:168px;pointer-events:none;
    animation:gslide .34s cubic-bezier(.2,.9,.3,1) both}
  .g-note i{flex:0 0 auto;width:21px;height:21px;border-radius:50%;background:#c0392b;color:#fff;font:800 12px/21px Inter,system-ui,sans-serif;text-align:center;font-style:normal}
  #g-card{position:fixed;inset:0;z-index:100000;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:16px;
    text-align:center;padding:30px;color:#fff;font-family:Inter,system-ui,sans-serif;opacity:0;pointer-events:none;
    background:radial-gradient(120% 80% at 50% 0%,#2a1f3d 0%,#12121c 60%)}
  #g-card.on{opacity:1;transition:opacity .4s}
  #g-card .big{font:900 78px/1 'Yu Gothic',system-ui,sans-serif;letter-spacing:2px}
  #g-card .rule{width:64px;height:5px;border-radius:3px;background:#ff5a47}
  #g-card .hook{font:800 34px/1.15 Inter,system-ui,sans-serif;letter-spacing:-.6px}
  #g-card .sub{font:500 16px/1.4 Inter,system-ui,sans-serif;opacity:.75}
  #g-card .url{background:#fff;color:#14141c;font:800 18px Inter,system-ui,sans-serif;padding:12px 22px;border-radius:99px}
  #g-card .tags{display:flex;flex-wrap:wrap;gap:8px;justify-content:center}
  #g-card .tags span{background:rgba(255,255,255,.1);border:1px solid rgba(255,255,255,.25);padding:6px 12px;border-radius:99px;font:700 13px Inter,system-ui,sans-serif}
  #g-card .rise{animation:gslide .6s .15s cubic-bezier(.2,.9,.3,1) both}
  `;
  document.head.appendChild(st);
  const cap = document.createElement('div'); cap.id='g-cap'; document.body.appendChild(cap);
  const flash = document.createElement('div'); flash.id='g-flash'; document.body.appendChild(flash);
  const card = document.createElement('div'); card.id='g-card'; document.body.appendChild(card);
  const NS='http://www.w3.org/2000/svg';
  const svg = document.createElementNS(NS,'svg'); svg.id='g-svg'; document.body.appendChild(svg);
  const $ = s => document.querySelector(s);
  window.__g = {
    cap(t, s){ cap.innerHTML=''; const p=document.createElement('div'); p.className='pill';
      p.innerHTML='<span class="t">'+t+'</span>'+(s?'<span class="s">'+s+'</span>':''); cap.appendChild(p); },
    uncap(){ cap.innerHTML=''; },
    ring(sel,pad=6){ document.querySelectorAll('.g-ring').forEach(e=>e.remove()); if(!sel) return; const el=$(sel); if(!el) return;
      const r=el.getBoundingClientRect(); const d=document.createElement('div'); d.className='g-ring';
      d.style.cssText=`left:${r.left-pad}px;top:${r.top-pad}px;width:${r.width+pad*2}px;height:${r.height+pad*2}px`; document.body.appendChild(d); },
    // callout: arrow ends at fractional point (fx,fy) of the element's box; label centre is (dx,dy) from that point
    note(sel,text,fx,fy,dx,dy,num){ const el=$(sel); if(!el) return; const r=el.getBoundingClientRect();
      const tx=r.left+r.width*fx, ty=r.top+r.height*fy;
      const lab=document.createElement('div'); lab.className='g-note'; lab.innerHTML=(num?`<i>${num}</i>`:'')+`<span>${text}</span>`;
      document.body.appendChild(lab); const w=lab.offsetWidth,h=lab.offsetHeight;
      let lx=tx+dx-w/2, ly=ty+dy-h/2; lx=Math.max(8,Math.min(innerWidth-w-8,lx)); ly=Math.max(8,Math.min(innerHeight-h-86,ly));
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
    flash(){ flash.animate([{opacity:.5},{opacity:0}],{duration:240}); },
    punch(){ const el=$('#card-scene'); el&&el.animate([{transform:'scale(1)'},{transform:'scale(1.035)'},{transform:'scale(1)'}],{duration:240}); },
    shake(){ const el=$('#card-scene'); el&&el.animate([{transform:'translateX(0)'},{transform:'translateX(-8px)'},{transform:'translateX(8px)'},{transform:'translateX(-5px)'},{transform:'translateX(0)'}],{duration:300}); },
    card(html){ if(html===null){card.classList.remove('on');return;} card.innerHTML=html; card.className='on'; },
  };
})();
"""

HOOK = ('<div class="big rise">日本語</div><div class="rule rise"></div>'
        '<div class="hook rise">Learn Japanese,<br>one card at a time.</div>'
        '<div class="sub rise">Hiragana &middot; Katakana &middot; Numbers &middot; N5 Kanji</div>')
OUTRO = ('<div class="big rise">あ</div><div class="rule rise"></div><div class="hook rise">Start learning, free.</div>'
         '<div class="tags rise"><span>No ads</span><span>Works offline</span><span>Installs like an app</span>'
         '<span>Dark mode</span><span>Syncs across devices</span></div>'
         '<div class="url rise">japanese-flash-cards.web.app</div>'
         '<div class="sub rise">Open it on your phone and add it to your home screen.</div>')


def run():
    events = []
    frames = []          # (timestamp, path)
    pending = []         # screencast session ids to ack from the main loop
    fdir = os.path.join(OUT, "_frames"); shutil.rmtree(fdir, ignore_errors=True); os.makedirs(fdir)
    clock = {}
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={"width": VW, "height": VH}, device_scale_factor=DSF, is_mobile=True, has_touch=True,
                            service_workers="block")
        pg = ctx.new_page()
        pg.add_init_script("localStorage.setItem('kana-skip-sync','true');"
                           "if(!localStorage.getItem('kana-srs'))localStorage.setItem('kana-srs',JSON.stringify("
                           "{'か':{s:1,d:1,t:1},'き':{s:1,d:1,t:1},'く':{s:1,d:1,t:1}}))")
        pg.goto(BASE); pg.wait_for_timeout(900)
        pg.evaluate(JS)

        cdp = ctx.new_cdp_session(pg)

        def on_frame(params):
            if "perf0" not in clock:
                clock["perf0"] = time.perf_counter(); clock["ts0"] = params["metadata"]["timestamp"]
            path = os.path.join(fdir, f"f{len(frames):05d}.png")
            with open(path, "wb") as f: f.write(base64.b64decode(params["data"]))
            frames.append((params["metadata"]["timestamp"], path)); pending.append(params["sessionId"])

        cdp.on("Page.screencastFrame", on_frame)

        def flush():
            while pending: cdp.send("Page.screencastFrameAck", {"sessionId": pending.pop(0)})

        def wait(ms):
            end = time.perf_counter() + ms / 1000
            while time.perf_counter() < end:
                pg.wait_for_timeout(25); flush()

        # show the hook card BEFORE the first frame is captured so the video opens on it
        pg.evaluate("h=>__g.card(h)", HOOK); pg.wait_for_timeout(250)
        cdp.send("Page.startScreencast", {"format": "png", "everyNthFrame": 1})
        while "perf0" not in clock: pg.wait_for_timeout(20)
        now = lambda: time.perf_counter() - clock["perf0"]
        ev = lambda k: events.append((now(), k))

        def cap(t, s="", ms=1200):
            ev("pop"); pg.evaluate("([t,s])=>__g.cap(t,s)", [t, s]); wait(ms)

        def notes(items, hold=1800, gap=420):
            """items: (selector, text, fx, fy, dx, dy). Reveal numbered callouts one by one, then hold."""
            for n, (sel, text, fx, fy, dx, dy) in enumerate(items, 1):
                ev("note"); pg.evaluate("([s,t,a,b,x,y,n])=>__g.note(s,t,a,b,x,y,n)", [sel, text, fx, fy, dx, dy, n]); wait(gap)
            wait(hold); pg.evaluate("__g.unnote()")

        def ring(sel, pad=6): pg.evaluate("([s,p])=>__g.ring(s,p)", [sel, pad])
        def unring(): pg.evaluate("__g.ring(null)")

        def tap(sel, w=500, punch=True):
            ev("tap"); pg.evaluate("s=>__g.tap(s)", sel); wait(90)
            pg.click(sel)
            if punch: pg.evaluate("__g.punch()")
            wait(w)

        def flash_cut(): ev("whoosh"); pg.evaluate("__g.flash()")

        # ---- hook ----
        ev("boom"); wait(2600)
        flash_cut(); pg.evaluate("__g.card(null)"); wait(300)

        # ---- 1. card front ----
        cap("one card. one character.", "tap the card to flip it", 500)
        notes([("#front-badge", "deck + category", .5, 0, -95, -48),
               ("#front-char", "the character to learn", 1, .5, 85, -30),
               (".card-hint", "tap anywhere to flip", .5, 1, 0, 46)], hold=1500)
        tap("#card-scene", 700)

        # ---- 2. card back ----
        cap("flip for the answer", "reading + audio, every card", 400)
        notes([("#romaji-pill", "romaji reading", 1, .5, 85, 0),
               ("#speaker-back", "tap to hear it", .5, 1, 70, 52),
               ("#back-badge", "what this side shows", 1, .5, 105, -4)], hold=1500)
        tap("#card-scene", 500)

        # ---- 3. mark known + progress ----
        flash_cut(); cap("track what you know", "progress saves automatically", 400)
        tap("#next-btn", 350, False)
        tap("#mark-btn", 500); ev("good")
        tap("#next-btn", 350, False); tap("#mark-btn", 500); ev("good")
        notes([("#mark-btn", "turns green when known", .5, 0, -80, -56),
               ("#known-label", "known count + %", .5, 1, -55, 44),
               ("#pos-label", "your position in the deck", .5, 1, 50, 44)], hold=1400, gap=450)

        # ---- 4. decks ----
        flash_cut(); cap("5 decks, one app", "hiragana, katakana, both, numbers, N5 kanji", 300)
        for s, nm in (("katakana", "katakana"), ("numbers", "numbers"), ("kanji", "N5 kanji")):
            ring(f'[data-script="{s}"]', 4); tap(f'[data-script="{s}"]', 450); ev("whoosh")
            cnt = pg.inner_text("#pos-label").split("/")[-1].strip()
            pg.evaluate("([s,t])=>__g.note(s,t,.5,1,0,44,1)", ['[data-script="%s"]' % s, f"{nm}: {cnt} cards"]); ev("note")
            wait(1000); pg.evaluate("__g.unnote()")
        unring(); tap('[data-script="both"]', 500); ev("whoosh")
        pg.evaluate("__g.note('[data-script=\"both\"]','hiragana + katakana mixed',.5,1,0,44,1)"); ev("note"); wait(1100)
        pg.evaluate("__g.unnote()"); tap('[data-script="hiragana"]', 350)

        # ---- 5. grid ----
        flash_cut(); cap("see your progress at a glance", "", 300)
        tap("#grid-btn", 700, False)
        notes([(".grid-filter-pills", "filter: mastered / not yet", .5, 1, 0, 46),
               ("#grid-stats-label", "total mastered", .5, 0, 0, -46)], hold=1300, gap=500)
        pg.evaluate("__g.uncap()"); pg.click("#grid-close-bottom-btn"); wait(450)

        # ---- 6. shuffle ----
        flash_cut(); cap("shuffle to mix it up", "so you learn the characters, not the order", 300)
        ring("#shuffle-btn", 6); wait(500); tap("#shuffle-btn", 800); unring()

        # ---- 7. revision quiz ----
        flash_cut(); cap("now test yourself", "revision mode quizzes you on every card", 300)
        tap("#mode-revision-btn", 500)
        pg.evaluate("__g.note('#mode-revision-btn','switch modes any time',.5,1,-50,46,1)"); ev("note"); wait(1400); pg.evaluate("__g.unnote()")
        tap("#card-scene", 650)
        answers = {"あ": "A", "い": "I", "う": "U", "え": "E", "お": "O"}
        for i, mode in enumerate(("right", "wrong", "right")):
            ch = pg.inner_text("#front-char").strip()
            want = answers.get(ch)
            opts = pg.query_selector_all(".quiz-option-btn")
            correct = next((o for o in opts if want and re.sub(r"^\d+\s*", "", o.inner_text().strip()).upper() == want), opts[0])
            pick = correct if mode == "right" else next(o for o in opts if o is not correct)
            if i == 0:
                notes([(".quiz-option-btn", "pick the right reading", .88, 1, 0, 46)], hold=500, gap=300)
            pg.evaluate("el=>{const r=el.getBoundingClientRect();const d=document.createElement('div');d.className='g-tap';"
                        "d.style.left=(r.left+r.width/2)+'px';d.style.top=(r.top+r.height/2)+'px';document.body.appendChild(d);}", pick)
            ev("tap"); wait(100); pick.click(); ev("good" if mode == "right" else "bad")
            if mode == "wrong":
                pg.evaluate("__g.shake()"); pg.evaluate("__g.cap('missed one? no stress.','it comes back in 10 minutes')"); ev("pop")
            wait(1200)
            if i == 1: pg.evaluate("__g.uncap()")
            pg.click("#next-btn"); wait(350); pg.click("#card-scene"); wait(450)

        # ---- 8. spaced repetition ----
        if pg.is_visible("#due-chip"):
            cap("spaced repetition, built in", "review what's due. skip what you know.", 300)
            items = [("#due-chip", "cards due for review", .5, 1, -40, 50)]
            if pg.is_visible("#streak-badge"): items.append(("#streak-badge", "correct answers in a row", .5, 0, -10, -48))
            notes(items, hold=1300, gap=500)

        # ---- 9. dark mode ----
        flash_cut(); cap("dark mode for late sessions", "", 300)
        tap("#theme-toggle-btn", 700)
        notes([("#theme-toggle-btn", "light / dark switch", .5, 1, 78, 46)], hold=900, gap=300)
        tap("#theme-toggle-btn", 300)

        # ---- 10. sync ----
        flash_cut(); cap("pick up on any device", "sign in with google to sync. totally optional.", 350)
        if pg.query_selector("#auth-bar button"): tap("#auth-bar button", 800, False)
        notes([(".login-box", "progress follows you", .5, 0, 0, -44),
               ("#lp-skip-btn", "or skip: works without an account", .5, 1, 0, 52)], hold=900, gap=500)
        pg.evaluate("__g.uncap()")
        if pg.is_visible("#lp-skip-btn"): pg.click("#lp-skip-btn")
        wait(300)

        # ---- outro ----
        flash_cut(); pg.evaluate("h=>__g.card(h)", OUTRO); ev("boom"); wait(4000)
        total = now()
        cdp.send("Page.stopScreencast")
        b.close()
    return events, total, frames, clock


SR = 44100


def synth(events, dur, path):
    """Original mellow lo-fi bed in a Japanese (hirajoshi) scale + soft SFX at event times. No samples used."""
    n = int(SR * (dur + 1)); out = np.zeros(n, dtype=np.float32)
    bpm = 96; beat = 60 / bpm

    def add(t, sig, g=1.0):
        i = int(t * SR)
        if i < 0 or i >= n: return
        j = min(n, i + len(sig)); out[i:j] += sig[: j - i] * g

    def tone(f, d, kind="sin", vol=.2, dec=6):
        x = np.arange(int(d * SR)) / SR
        if kind == "tri": w = 2 * np.abs(2 * (x * f % 1) - 1) - 1
        elif kind == "sq": w = np.sign(np.sin(2 * np.pi * f * x))
        else: w = np.sin(2 * np.pi * f * x)
        return (w * np.exp(-dec * x) * vol).astype(np.float32)

    def kick():
        x = np.arange(int(.22 * SR)) / SR
        return (np.sin(2 * np.pi * (45 + 100 * np.exp(-28 * x)) * x) * np.exp(-9 * x) * .8).astype(np.float32)

    def hat():
        x = np.arange(int(.05 * SR)) / SR
        return (np.random.default_rng(3).standard_normal(len(x)) * np.exp(-70 * x) * .08).astype(np.float32)

    hz = lambda semis: 220.0 * 2 ** (semis / 12)
    scale = [0, 2, 3, 7, 8, 12, 14, 15]
    chords = [(0, 3, 7), (8, 12, 15), (3, 7, 10), (7, 10, 14)]
    bass = [0, 8, 3, 7]
    t, b = 0.0, 0
    rng = np.random.default_rng(11)
    while t < dur + .5:
        bar = (b // 4) % 4
        if b % 4 == 0:
            for c in chords[bar]:
                add(t, tone(hz(c), beat * 3.8, "tri", .05, 1.2))
        if b % 2 == 0: add(t, kick(), .55)
        add(t + beat / 2, hat(), .6)
        if b % 4 in (1, 3): add(t, tone(hz(bass[bar] - 24), beat * .9, "tri", .26, 3))
        if rng.random() < .75:
            add(t + beat / 2, tone(hz(scale[int(rng.integers(0, len(scale)))] + 12), beat * .8, "sin", .06, 5))
        t += beat; b += 1
    for tm, kind in events:
        tt = max(0, tm + .06)
        if kind == "pop":
            add(tt, tone(520, .12, "sin", .22, 22)); add(tt + .05, tone(780, .14, "sin", .18, 20))
        elif kind == "note":
            add(tt, tone(1500, .05, "sin", .12, 60))
        elif kind == "tap":
            add(tt, tone(900, .05, "sin", .2, 55))
        elif kind == "whoosh":
            x = np.arange(int(.28 * SR)) / SR
            nz = np.random.default_rng(5).standard_normal(len(x)); env = np.sin(np.pi * x / .28) ** 2
            add(tt, (np.convolve(nz, np.ones(60) / 60, "same") * env * .35).astype(np.float32))
        elif kind == "good":
            for k, f in enumerate((660, 880, 1320)): add(tt + k * .08, tone(f, .3, "sin", .18, 7))
        elif kind == "bad":
            for k, f in enumerate((330, 247)): add(tt + k * .1, tone(f, .3, "tri", .2, 6))
        elif kind == "boom":
            add(tt, kick(), 1.0); add(tt, tone(98, .8, "sin", .3, 4))
    out = np.tanh(out * 1.2) * .85
    fade = int(SR * 1.5); out[int(dur * SR) - fade:int(dur * SR)] *= np.linspace(1, 0, fade)
    out = out[: int(dur * SR)]
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype(np.int16).tobytes())


def encode(events, total, frames, clock):
    ts0 = clock["ts0"]
    listing = os.path.join(OUT, "frames.txt")
    with open(listing, "w") as f:
        for i, (ts, path) in enumerate(frames):
            nxt = frames[i + 1][0] if i + 1 < len(frames) else ts0 + total
            f.write(f"file '{path.replace(chr(92), '/')}'\nduration {max(nxt - ts, 0.001):.4f}\n")
        f.write(f"file '{frames[-1][1].replace(chr(92), '/')}'\n")
    silent = os.path.join(OUT, "kana_promo_silent.mp4")
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", listing,
                           "-vf", "scale=1080:1920:flags=lanczos,unsharp=5:5:0.7,fps=30,format=yuv420p", "-c:v", "libx264", "-crf", "18", "-movflags", "+faststart", silent])
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", silent]))
    wav = os.path.join(OUT, "beat.wav"); synth(events, dur, wav)
    final = os.path.join(OUT, "kana_promo.mp4")
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", wav, "-c:v", "copy", "-c:a", "aac",
                           "-b:a", "160k", "-shortest", "-movflags", "+faststart", final])
    shutil.rmtree(os.path.join(OUT, "_frames"), ignore_errors=True)
    print("wrote", final, f"{dur:.1f}s, {len(frames)} frames")


if __name__ == "__main__":
    ev, tot, frs, clk = run()
    encode(ev, tot, frs, clk)
