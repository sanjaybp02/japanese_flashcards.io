"""Record a captioned phone-sized demo clip of the app (Playwright) and
export annotated screenshots.

Usage (repo root):
    python -m http.server 8791        # in another terminal
    python -X utf8 -I scripts/create_mobile_demo.py

Outputs go to recordings/mobile_demo/ (git-ignored):
    raw.webm, kana_demo_mobile.mp4, kana_demo_mobile.gif, shots/*.png
Requires: playwright (+ chromium), ffmpeg on PATH.
"""
import os, shutil, subprocess, sys
from playwright.sync_api import sync_playwright

BASE = os.environ.get("BASE", "http://localhost:8791/")
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "recordings", "mobile_demo")
SHOTS = os.path.join(OUT, "shots")
os.makedirs(SHOTS, exist_ok=True)
W, H = 390, 844

OVERLAY_JS = r"""
(() => {
  if (window.__demo) return;
  const css = document.createElement('style');
  css.textContent = `
  #demo-cap{position:fixed;left:14px;right:14px;bottom:34px;z-index:99998;padding:14px 18px;border-radius:18px;
    background:rgba(20,20,32,.92);color:#fff;font:700 17px/1.3 Inter,system-ui,sans-serif;text-align:center;
    box-shadow:0 8px 28px rgba(0,0,0,.35);opacity:0;transform:translateY(14px);transition:all .35s ease;pointer-events:none}
  #demo-cap.on{opacity:1;transform:none}
  #demo-cap small{display:block;font-weight:500;font-size:13px;opacity:.75;margin-top:3px}
  .demo-ring{position:fixed;z-index:99997;border:3px solid #ffd54a;border-radius:18px;pointer-events:none;
    box-shadow:0 0 0 6px rgba(255,213,74,.28);animation:demoPulse 1s ease-in-out infinite}
  @keyframes demoPulse{50%{transform:scale(1.05);box-shadow:0 0 0 12px rgba(255,213,74,.12)}}
  .demo-tap{position:fixed;z-index:99999;width:54px;height:54px;margin:-27px 0 0 -27px;border-radius:50%;
    background:rgba(255,255,255,.55);border:3px solid #fff;pointer-events:none;animation:demoTap .6s ease-out forwards}
  @keyframes demoTap{from{transform:scale(.4);opacity:1}to{transform:scale(1.5);opacity:0}}
  #demo-card{position:fixed;inset:0;z-index:100000;display:flex;flex-direction:column;align-items:center;justify-content:center;
    gap:14px;text-align:center;color:#fff;padding:30px;background:linear-gradient(160deg,#c0392b,#e74c3c 60%,#ff7a59);
    font-family:Inter,system-ui,sans-serif;opacity:0;pointer-events:none;transition:opacity .45s}
  #demo-card.on{opacity:1}
  #demo-card .big{font-size:120px;line-height:1;text-shadow:0 6px 24px rgba(0,0,0,.25)}
  #demo-card h1{font-size:30px;margin:0}
  #demo-card p{font-size:18px;margin:0;opacity:.92}
  #demo-card .pill{margin-top:8px;background:#fff;color:#c0392b;font-weight:800;padding:10px 20px;border-radius:99px;font-size:16px}
  #demo-card .chips{display:flex;flex-wrap:wrap;gap:8px;justify-content:center;margin-top:6px}
  #demo-card .chips span{background:rgba(255,255,255,.2);padding:7px 13px;border-radius:99px;font-weight:700;font-size:14px}
  `;
  document.head.appendChild(css);
  const cap = document.createElement('div'); cap.id='demo-cap'; document.body.appendChild(cap);
  const card = document.createElement('div'); card.id='demo-card'; document.body.appendChild(card);
  window.__demo = {
    cap(t, s){ cap.innerHTML = t + (s ? '<small>'+s+'</small>' : ''); cap.classList.add('on'); },
    uncap(){ cap.classList.remove('on'); },
    ring(sel, pad=6){
      document.querySelectorAll('.demo-ring').forEach(e=>e.remove());
      if(!sel) return;
      const el = document.querySelector(sel); if(!el) return;
      const r = el.getBoundingClientRect(); const d = document.createElement('div'); d.className='demo-ring';
      d.style.cssText = `left:${r.left-pad}px;top:${r.top-pad}px;width:${r.width+pad*2}px;height:${r.height+pad*2}px`;
      document.body.appendChild(d);
    },
    tap(sel){
      const el = document.querySelector(sel); if(!el) return;
      const r = el.getBoundingClientRect(); const d = document.createElement('div'); d.className='demo-tap';
      d.style.left = (r.left+r.width/2)+'px'; d.style.top=(r.top+r.height/2)+'px';
      document.body.appendChild(d); setTimeout(()=>d.remove(), 700);
    },
    card(html){ if(html===null){card.classList.remove('on');return;} card.innerHTML = html; card.classList.add('on'); },
  };
})();
"""

INTRO = ('<div class="big">あ</div><h1>日本語 Flash Cards</h1>'
         '<p>Learn Japanese kana &amp; N5 kanji<br>in minutes a day</p>'
         '<div class="chips"><span>Free</span><span>No ads</span><span>Works offline</span></div>')
OUTRO = ('<div class="big">⛩️</div><h1>Try it free</h1>'
         '<div class="chips"><span>Hiragana</span><span>Katakana</span><span>Numbers</span><span>N5 Kanji</span>'
         '<span>Spaced repetition</span><span>Sync</span><span>Offline</span><span>Dark mode</span></div>'
         '<div class="pill">japanese-flash-cards.web.app</div><p>Open on your phone &mdash; add to Home Screen</p>')


def run():
    with sync_playwright() as p:
        b = p.chromium.launch()
        vid_dir = os.path.join(OUT, "_vid")
        shutil.rmtree(vid_dir, ignore_errors=True)
        ctx = b.new_context(viewport={"width": W, "height": H}, device_scale_factor=2, is_mobile=True, has_touch=True,
                            service_workers="block", record_video_dir=vid_dir,
                            record_video_size={"width": W, "height": H})  # must equal the viewport; a bigger size renders into a corner
        pg = ctx.new_page()
        # seed two cards as already due so the "N due" chip shows in the clip
        pg.add_init_script("localStorage.setItem('kana-skip-sync','true');"
                           "if(!localStorage.getItem('kana-srs'))localStorage.setItem('kana-srs',JSON.stringify("
                           "{'か':{s:1,d:1,t:1},'き':{s:1,d:1,t:1},'く':{s:1,d:1,t:1}}))")
        pg.goto(BASE)
        pg.wait_for_timeout(900)
        pg.evaluate(OVERLAY_JS)

        def cap(t, s="", ms=1800):
            pg.evaluate("([t,s])=>__demo.cap(t,s)", [t, s]); pg.wait_for_timeout(ms)

        def ring(sel, ms=0, pad=6):
            pg.evaluate("([s,p])=>__demo.ring(s,p)", [sel, pad])
            if ms: pg.wait_for_timeout(ms)

        def tap(sel, wait=700):
            pg.evaluate("s=>__demo.tap(s)", sel); pg.wait_for_timeout(120)
            pg.click(sel); pg.wait_for_timeout(wait)

        def shot(name):
            pg.screenshot(path=os.path.join(SHOTS, name + ".png"))

        # --- intro card ---
        pg.evaluate("h=>__demo.card(h)", INTRO); pg.wait_for_timeout(2200)
        pg.evaluate("__demo.card(null)"); pg.wait_for_timeout(600)

        # --- 1. flip ---
        cap("Tap a card to flip it", "Hiragana, katakana, numbers & N5 kanji", 1200)
        ring("#card-scene", 700, 4)
        shot("01_front"); pg.evaluate("__demo.ring(null)")
        tap("#card-scene", 900)
        cap("See the reading, an emoji hint &amp; hear it", "", 1000)
        ring("#speaker-back", 0, 8)
        pg.wait_for_timeout(1000)
        shot("02_back"); pg.evaluate("__demo.ring(null)")
        tap("#card-scene", 600)

        # --- 2. navigate + mark ---
        cap("Swipe or tap › for the next card", "", 900)
        ring("#next-btn", 500, 6); pg.evaluate("__demo.ring(null)")
        tap("#next-btn", 600)
        cap("Mark what you know", "The progress bar fills as you go", 600)
        ring("#mark-btn", 400, 6)
        tap("#mark-btn", 500); pg.evaluate("__demo.ring(null)")
        tap("#next-btn", 500); tap("#mark-btn", 500)
        ring(".bar-known-track", 1200, 4); pg.evaluate("__demo.ring(null)")
        shot("03_progress")

        # --- 3. decks ---
        cap("Four decks to learn", "Hiragana · Katakana · Numbers · N5 Kanji", 700)
        for s in ("katakana", "numbers", "kanji"):
            ring(f'[data-script="{s}"]', 0, 4)
            tap(f'[data-script="{s}"]', 900)
            if s == "numbers": shot("04_numbers")
            if s == "kanji": shot("05_kanji")
        pg.evaluate("__demo.ring(null)")
        tap('[data-script="hiragana"]', 600)

        # --- 4. grid ---
        cap("Progress chart", "See every card you've mastered", 700)
        tap("#grid-btn", 1500)
        shot("06_grid")
        pg.evaluate("__demo.uncap()")
        pg.click("#grid-close-bottom-btn"); pg.wait_for_timeout(600)

        # --- 5. revision quiz ---
        cap("Revision mode: quiz yourself", "Wrong answers come back in 10 minutes", 700)
        tap("#mode-revision-btn", 800)
        tap("#card-scene", 900)
        shot("07_quiz")
        # answer: pick the correct option by reading the card's known romaji for the first cards
        answers = {"あ": "A", "い": "I", "う": "U", "え": "E", "お": "O"}
        for _ in range(2):
            ch = pg.inner_text("#front-char").strip()
            opts = pg.query_selector_all(".quiz-option-btn")
            want = answers.get(ch)
            import re
            pick = next((o for o in opts if want and re.sub(r"^\d+\s*", "", o.inner_text().strip()).upper() == want), opts[0])
            pg.evaluate("el=>{const r=el.getBoundingClientRect();const d=document.createElement('div');d.className='demo-tap';"
                        "d.style.left=(r.left+r.width/2)+'px';d.style.top=(r.top+r.height/2)+'px';document.body.appendChild(d);}", pick)
            pg.wait_for_timeout(150); pick.click(); pg.wait_for_timeout(1100)
            if _ == 0: shot("08_quiz_answer")
            nxt = pg.query_selector("#next-btn")
            nxt.click(); pg.wait_for_timeout(500)
            pg.click("#card-scene"); pg.wait_for_timeout(600)
        cap("Spaced repetition", "The app tells you what's due for review", 600)
        if pg.is_visible("#due-chip"):
            ring("#due-chip", 1300, 6); shot("09_due"); pg.evaluate("__demo.ring(null)")

        # --- 6. dark mode ---
        cap("Dark mode", "Easy on the eyes at night", 500)
        tap("#theme-toggle-btn", 1400)
        shot("10_dark")
        tap("#theme-toggle-btn", 700)

        # --- 7. sync ---
        pg.evaluate("__demo.uncap()")
        cap("Sign in with Google to sync", "Your progress follows you across devices", 400)
        tap("#auth-bar button, #auth-bar .auth-btn", 1400) if pg.query_selector("#auth-bar button") else None
        shot("11_signin")
        pg.wait_for_timeout(1400)
        pg.evaluate("__demo.uncap()")
        if pg.is_visible("#lp-skip-btn"):
            pg.click("#lp-skip-btn")
        pg.wait_for_timeout(600)

        # --- outro ---
        pg.evaluate("h=>__demo.card(h)", OUTRO); pg.wait_for_timeout(3200)
        shot("12_outro")

        ctx.close()  # finalizes video
        webm = [f for f in os.listdir(vid_dir) if f.endswith(".webm")][0]
        shutil.move(os.path.join(vid_dir, webm), os.path.join(OUT, "raw.webm"))
        shutil.rmtree(vid_dir, ignore_errors=True)
        b.close()


def encode():
    raw = os.path.join(OUT, "raw.webm")
    # plain: the recording upscaled 2x
    plain = os.path.join(OUT, "kana_demo_mobile_plain.mp4")
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-vf",
                           "scale=780:1688:flags=lanczos,unsharp=5:5:0.6,fps=30",
                           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-movflags", "+faststart", plain])
    # 9:16 (1080x1920) with a blurred copy as backdrop so no player shows black or cropped edges
    mp4 = os.path.join(OUT, "kana_demo_mobile.mp4")
    fc = ("[0:v]split[a][b];[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=30:5[bg];"
          "[b]scale=-2:1920:flags=lanczos,unsharp=5:5:0.6[fg];[bg][fg]overlay=(W-w)/2:0,fps=30")
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-filter_complex", fc,
                           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-movflags", "+faststart", mp4])
    gif = os.path.join(OUT, "kana_demo_mobile.gif")
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-vf",
                           "fps=12,scale=360:-1:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse", gif])
    print("wrote", mp4, plain, gif)


if __name__ == "__main__":
    run()
    encode()
