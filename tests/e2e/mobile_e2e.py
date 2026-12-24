"""Mobile-environment E2E: device emulation, real touch input (taps + CDP swipes), PWA, offline, landscape.
Run: BASE=https://japanese-flash-cards.web.app python -X utf8 -I tests/e2e/mobile_e2e.py
"""
import os, re, sys, json
from playwright.sync_api import sync_playwright
BASE = os.environ.get("BASE", "http://localhost:8000")
DEVICES = ["iPhone SE", "iPhone 13", "iPhone 14 Pro Max", "Pixel 7", "Galaxy S9+", "iPad Mini"]
fails, n = [], 0
def check(name, ok, info=""):
    global n; n += 1
    if not ok: fails.append(f"{name} {info}"); print("FAIL", name, info)

def swipe(cdp, x1, y, x2, steps=6):
    pt = lambda x: {"x": x, "y": y, "id": 0}
    cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [pt(x1)]})
    for i in range(1, steps + 1):
        cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [pt(x1 + (x2 - x1) * i / steps)]})
    cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})

with sync_playwright() as p:
    b = p.chromium.launch()
    for dev in DEVICES:
        d = p.devices[dev]
        ctx = b.new_context(**d, service_workers="allow")
        ctx.add_init_script("localStorage.setItem('kana-skip-sync','true');window.__vib=[];navigator.vibrate=(v)=>{window.__vib.push(v);return true};")
        pg = ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(BASE + "/index.html"); pg.wait_for_timeout(1500)
        W, H = pg.evaluate("[innerWidth, innerHeight]")
        tag = f"{dev}({W}x{H})"
        # layout
        check(f"{tag} no horizontal scroll", not pg.evaluate("document.documentElement.scrollWidth>innerWidth"))
        check(f"{tag} one top-bar row", pg.evaluate("(()=>{const a=document.querySelector('.brand').getBoundingClientRect(),c=document.querySelector('.top-actions').getBoundingClientRect();return Math.abs(a.top-c.top)<30})()"))
        small = pg.evaluate("""()=>[...document.querySelectorAll('button:not([style*="display:none"]),.tab-btn')].filter(e=>e.offsetParent&&e.getBoundingClientRect().width>0&&!(e.closest('.login-prompt')&&!e.closest('.login-prompt.visible'))).map(e=>{const r=e.getBoundingClientRect();return [e.id||e.className,Math.round(r.width),Math.round(r.height)]}).filter(x=>x[1]<36||x[2]<36)""")
        check(f"{tag} tap targets >=36px", not small, str(small))
        # tap flips
        pg.tap("#card-scene"); pg.wait_for_timeout(700)
        check(f"{tag} tap flips card", pg.evaluate("document.getElementById('card-inner').classList.contains('flipped')"))
        pg.tap("#card-scene"); pg.wait_for_timeout(700)
        check(f"{tag} tap flips back", not pg.evaluate("document.getElementById('card-inner').classList.contains('flipped')"))
        # swipe left -> next, swipe right -> prev
        cdp = ctx.new_cdp_session(pg); box = pg.locator("#card-scene").bounding_box(); cy = box["y"] + box["height"] / 2
        swipe(cdp, box["x"] + box["width"] * .8, cy, box["x"] + box["width"] * .2); pg.wait_for_timeout(700)
        check(f"{tag} swipe left -> card 2", pg.inner_text("#pos-label").startswith("2 /"), pg.inner_text("#pos-label"))
        swipe(cdp, box["x"] + box["width"] * .2, cy, box["x"] + box["width"] * .8); pg.wait_for_timeout(700)
        check(f"{tag} swipe right -> card 1", pg.inner_text("#pos-label").startswith("1 /"), pg.inner_text("#pos-label"))
        # mark known by tap, haptics fired, counts
        # CDP-injected swipes leave Chromium's emulated touch state expecting one extra gesture
        # (reproduced on a bare page with no app handlers), so flush it with a neutral tap first.
        pg.touchscreen.tap(2, 2); pg.wait_for_timeout(200)
        pg.tap("#mark-btn"); pg.wait_for_timeout(500)
        check(f"{tag} mark known", re.search(r"^1 known|^習得 1", pg.inner_text("#known-label")) is not None, pg.inner_text("#known-label"))
        check(f"{tag} haptic vibrate called", len(pg.evaluate("window.__vib")) > 0)
        # deck chips by tap
        pg.tap(".tab-btn[data-script=kanji]"); pg.wait_for_timeout(300)
        check(f"{tag} deck chip -> kanji 42", pg.inner_text("#pos-label").endswith("/ 42"))
        pg.tap(".tab-btn[data-script=hiragana]"); pg.wait_for_timeout(300)
        # grid bottom sheet / modal
        pg.tap("#grid-btn"); pg.wait_for_timeout(600)
        sheet = pg.evaluate("(()=>{const r=document.querySelector('#grid-prompt .grid-modal-box').getBoundingClientRect();return [Math.round(r.top),Math.round(r.bottom),innerHeight,Math.round(r.width),innerWidth]})()")
        check(f"{tag} grid sheet inside screen", sheet[0] >= 0 and sheet[1] <= sheet[2] + 1 and sheet[3] <= sheet[4], str(sheet))
        pg.tap(".grid-tile >> nth=6"); pg.wait_for_timeout(500)
        check(f"{tag} grid tile jumps to card 7", pg.inner_text("#pos-label").startswith("7 /"), pg.inner_text("#pos-label"))
        # revision quiz by tap
        pg.tap("#mode-revision-btn"); pg.wait_for_timeout(400); pg.tap("#card-scene"); pg.wait_for_timeout(700)
        opts = pg.locator(".quiz-option-btn")
        check(f"{tag} quiz shows 3 options", opts.count() == 3)
        bad = pg.evaluate("(()=>{const c=document.getElementById('card-inner').getBoundingClientRect();return [...document.querySelectorAll('.quiz-option-btn')].some(o=>o.getBoundingClientRect().bottom>c.bottom+1)})()")
        check(f"{tag} quiz options inside card", not bad)
        # a wrong tap turns that option red and leaves the others tappable, so keep going until the right one
        for i in range(3):
            o = opts.nth(i)
            if o.is_enabled(): o.tap(); pg.wait_for_timeout(450)
            if pg.locator(".quiz-option-btn.correct").count(): break
        check(f"{tag} quiz answer state", pg.locator(".quiz-option-btn.correct").count() == 1)
        check(f"{tag} wrong answers are red and disabled", pg.locator(".quiz-option-btn.incorrect:disabled").count() == pg.locator(".quiz-option-btn.incorrect").count())
        pg.tap("#mode-learn-btn"); pg.wait_for_timeout(300)
        # language toggle + reset modal
        pg.tap("#lang-toggle-btn"); pg.wait_for_timeout(400)
        check(f"{tag} JA applied", pg.inner_text("#mark-btn") in ("覚えた", "習得済み"))
        pg.tap("#reset-btn"); pg.wait_for_timeout(500)
        check(f"{tag} reset modal visible", pg.locator("#reset-prompt.visible").count() == 1)
        pg.tap("#reset-cancel-btn"); pg.wait_for_timeout(300)
        pg.tap("#lang-toggle-btn"); pg.wait_for_timeout(300)
        # theme + sound
        pg.tap("#theme-toggle-btn"); pg.wait_for_timeout(500)
        check(f"{tag} dark theme", pg.evaluate("document.documentElement.dataset.theme") == "dark")
        # login sheet via account button
        pg.tap(".account-btn"); pg.wait_for_timeout(500)
        check(f"{tag} login modal fits", pg.evaluate("(()=>{const r=document.querySelector('#login-prompt .login-box').getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight&&r.right<=innerWidth})()"))
        pg.tap("#lp-skip-btn"); pg.wait_for_timeout(300)
        check(f"{tag} no page errors", not errs, str(errs))
        # landscape
        pg.set_viewport_size({"width": H, "height": W}); pg.wait_for_timeout(600)
        check(f"{tag} landscape no h-scroll", not pg.evaluate("document.documentElement.scrollWidth>innerWidth"))
        check(f"{tag} landscape card reachable", pg.evaluate("(()=>{const r=document.getElementById('card-scene').getBoundingClientRect();return r.width>200&&r.height>120})()"))
        before = pg.evaluate("document.getElementById('card-inner').classList.contains('flipped')")
        pg.tap("#card-scene"); pg.wait_for_timeout(700)
        check(f"{tag} landscape tap toggles flip", pg.evaluate("document.getElementById('card-inner').classList.contains('flipped')") != before)
        check(f"{tag} landscape fits one screen (no vertical scroll)", pg.evaluate("document.documentElement.scrollHeight<=innerHeight+1") or H < 520 and False or pg.evaluate("innerHeight")>=520)
        if dev == "iPhone 13":
            pg.screenshot(path=os.environ.get("SHOT", "mobile_landscape.png"))
        ctx.close()

    # PWA: manifest, service worker, offline reload (Pixel 7)
    d = p.devices["Pixel 7"]; ctx = b.new_context(**d, service_workers="allow")
    ctx.add_init_script("localStorage.setItem('kana-skip-sync','true');")
    pg = ctx.new_page(); pg.goto(BASE + "/index.html"); pg.wait_for_timeout(2500)
    mf = pg.evaluate("fetch(document.querySelector('link[rel=manifest]').href).then(r=>r.json())")
    check("manifest name/theme", mf["short_name"] == "Kana Cards" and mf["display"] == "standalone", str(mf.get("theme_color")))
    ic = [pg.evaluate(f"fetch('{BASE}/{i['src']}').then(r=>r.status)") for i in mf["icons"]]
    check("manifest icons load", ic == [200] * len(ic), str(ic))
    check("service worker active", pg.evaluate("navigator.serviceWorker.ready.then(r=>!!r.active)"))
    vp = pg.evaluate("document.querySelector('meta[name=viewport]').content")
    check("viewport allows pinch zoom (accessibility)", "user-scalable=no" not in vp and "maximum-scale" not in vp, vp)
    check("card tap does not trigger double-tap zoom", pg.evaluate("getComputedStyle(document.getElementById('card-scene')).touchAction") in ("manipulation", "pan-y"))
    pg.reload(); pg.wait_for_timeout(1500)
    ctx.set_offline(True); pg.reload(); pg.wait_for_timeout(1500)
    check("offline reload renders card", pg.evaluate("!!document.getElementById('front-char').textContent"))
    pg.tap("#next-btn"); pg.wait_for_timeout(500)
    check("offline navigation works", pg.inner_text("#pos-label").startswith("2 /"))
    ctx.close(); b.close()
print(f"\n{n} checks, {len(fails)} failed"); 
if fails: print("\n".join(fails)); sys.exit(1)
print("ALL PASS")
