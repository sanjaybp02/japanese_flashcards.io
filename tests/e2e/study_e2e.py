"""Study-tools E2E: wrong-answer retry (no endless shake), typing quiz, daily goal, mistakes review,
gojuon chart, writing practice, progress/settings, Japanese UI.
Run: python -m http.server 8000 (repo root), then BASE=http://localhost:8000 python -X utf8 -I tests/e2e/study_e2e.py
"""
import os, sys, json
from playwright.sync_api import sync_playwright
BASE = os.environ.get("BASE", "http://localhost:8000")
fails, checks = [], 0
def check(name, cond, info=""):
    global checks; checks += 1
    if not cond: fails.append(f"{name} {info}"); print("FAIL", name, info)

TODAY = "(()=>{const d=new Date();return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0')})()"

def new_page(b, w=1280, h=900, theme="light"):
    ctx = b.new_context(viewport={"width": w, "height": h}, service_workers="block", locale="en-US")
    ctx.add_init_script(f"localStorage.setItem('kana-skip-sync','true');localStorage.setItem('kana-theme','{theme}');")
    pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(BASE + "/index.html"); pg.wait_for_timeout(700)
    return ctx, pg, errs

def running_quiz_anims(pg):
    return pg.evaluate("document.getAnimations().filter(a=>a.playState==='running'&&/quiz/.test(a.animationName||'')).length")
def opt_text(o): return o.inner_text().split("\n")[-1].strip()

with sync_playwright() as p:
    b = p.chromium.launch()

    # ── Wrong answer: red, shakes once, others stay usable, retry succeeds, graded as a miss ──
    ctx, pg, errs = new_page(b)
    pg.click("#mode-revision-btn"); pg.wait_for_timeout(250); pg.click("#card-scene"); pg.wait_for_timeout(700)
    opts = pg.locator(".quiz-option-btn")
    wrong_i = [i for i in range(3) if opt_text(opts.nth(i)) != "A"][0]
    opts.nth(wrong_i).click(); pg.wait_for_timeout(100)
    check("wrong option gets .incorrect", "incorrect" in opts.nth(wrong_i).get_attribute("class"))
    bg = pg.evaluate(f"getComputedStyle(document.querySelectorAll('.quiz-option-btn')[{wrong_i}]).backgroundColor")
    check("wrong option is visibly red-tinted", bg not in ("rgb(255, 255, 255)", "rgba(0, 0, 0, 0)"), bg)
    check("wrong option is disabled", opts.nth(wrong_i).is_disabled())
    check("other options still enabled", sum(1 for i in range(3) if i != wrong_i and opts.nth(i).is_enabled()) == 2)
    check("shake is running right after the miss", running_quiz_anims(pg) >= 1)
    pg.wait_for_timeout(800)
    check("shake has stopped", running_quiz_anims(pg) == 0)
    pg.evaluate("window.dispatchEvent(new StorageEvent('storage',{key:'kana-srs'}))"); pg.wait_for_timeout(100)
    check("a re-render (cloud sync) does not restart the shake", running_quiz_anims(pg) == 0)
    check("wrong option stays red after re-render", "incorrect" in opts.nth(wrong_i).get_attribute("class"))
    check("hint says try another", "TRY ANOTHER" in pg.inner_text("#back-badge").upper())
    check("miss chip shows", "Mistakes (1)" in pg.inner_text("#miss-chip"), pg.inner_text("#miss-chip"))
    right_i = [i for i in range(3) if opt_text(opts.nth(i)) == "A"][0]
    opts.nth(right_i).click(); pg.wait_for_timeout(250)
    check("right option turns green after retry", "correct" in opts.nth(right_i).get_attribute("class"))
    srs = json.loads(pg.evaluate("localStorage.getItem('kana-srs')"))
    check("first-try miss was graded (box 0, due within minutes)", srs["あ"]["s"] == 0 and srs["あ"]["d"] - srs["あ"]["t"] <= 600000 + 50, srs["あ"])
    check("retry success does not mark known", "0 known" in pg.inner_text("#known-label"))
    miss = json.loads(pg.evaluate("localStorage.getItem('kana-miss')"))
    check("miss recorded", miss["あ"]["n"] == 1 and miss["あ"]["o"] == 1, miss)
    # mistakes-only review
    pg.click("#miss-chip"); pg.wait_for_timeout(250)
    check("mistakes-only deck has 1 card", pg.inner_text("#pos-label").strip() == "1 / 1", pg.inner_text("#pos-label"))
    check("mistakes chip toggled on", "Mistakes only (1)" in pg.inner_text("#miss-chip"))
    pg.click("#mode-learn-btn"); pg.wait_for_timeout(250)
    check("leaving Revision restores the full deck", pg.inner_text("#pos-label").strip() == "1 / 104", pg.inner_text("#pos-label"))
    # fast correct first try promotes to known
    pg.click("#mode-revision-btn"); pg.wait_for_timeout(250)
    pg.click("#next-btn"); pg.wait_for_timeout(400); pg.click("#card-scene"); pg.wait_for_timeout(600)
    opts = pg.locator(".quiz-option-btn")
    right_i = [i for i in range(3) if opt_text(opts.nth(i)) == "I"][0]
    opts.nth(right_i).click(); pg.wait_for_timeout(300)
    check("a fast correct first answer auto-marks the card known", "1 known" in pg.inner_text("#known-label"), pg.inner_text("#known-label"))
    srs = json.loads(pg.evaluate("localStorage.getItem('kana-srs')"))
    check("fast answer jumps two boxes", srs["い"]["s"] == 1, srs["い"])
    miss = json.loads(pg.evaluate("localStorage.getItem('kana-miss')"))
    check("answering correctly first try clears an open mistake only for that card", miss["あ"]["o"] == 1)
    check("no page errors (quiz)", not errs, errs); ctx.close()

    # ── Typing quiz ──
    ctx, pg, errs = new_page(b)
    pg.click("#progress-btn"); pg.wait_for_timeout(300)
    pg.click(".seg[data-set=qtype] .seg-btn[data-val=typing]"); pg.wait_for_timeout(100)
    check("quiz type saved", json.loads(pg.evaluate("localStorage.getItem('kana-settings')"))["qtype"] == "typing")
    pg.click("#stats-close-btn"); pg.wait_for_timeout(250)
    pg.click("#mode-revision-btn"); pg.wait_for_timeout(250); pg.click("#card-scene"); pg.wait_for_timeout(700)
    check("typing field shown instead of choices", pg.locator("#type-input").count() == 1 and pg.locator(".quiz-option-btn").count() == 0)
    pg.fill("#type-input", "zzz"); pg.keyboard.press("Enter"); pg.wait_for_timeout(200)
    check("wrong typed answer is flagged", pg.locator(".type-row.incorrect").count() == 1 and "Try again" in pg.inner_text(".type-msg"))
    check("input cleared and refocused after a miss", pg.input_value("#type-input") == "" and pg.evaluate("document.activeElement.id") == "type-input")
    pg.fill("#type-input", "a"); pg.evaluate("window.dispatchEvent(new StorageEvent('storage',{key:'kana-srs'}))"); pg.wait_for_timeout(100)
    check("a re-render keeps half-typed text", pg.input_value("#type-input") == "a")
    pg.keyboard.press("Enter"); pg.wait_for_timeout(250)
    check("correct typed answer accepted", pg.locator(".type-row.correct").count() == 1)
    pg.keyboard.press("Enter"); pg.wait_for_timeout(500)
    check("Enter after answering moves to the next card", pg.inner_text("#pos-label").startswith("2 /"), pg.inner_text("#pos-label"))
    pg.click("#card-scene"); pg.wait_for_timeout(700)
    pg.fill("#type-input", "xx"); pg.press("#type-input", "Enter"); pg.fill("#type-input", "xx"); pg.press("#type-input", "Enter"); pg.wait_for_timeout(200)
    check("hint appears after two misses", "starts with" in pg.inner_text(".type-msg"), pg.inner_text(".type-msg"))
    pg.click(".type-skip"); pg.wait_for_timeout(200)
    check("show answer reveals it", "Answer: I" in pg.inner_text(".type-msg"), pg.inner_text(".type-msg"))
    # kana alternates: し -> si
    check("no page errors (typing)", not errs, errs); ctx.close()

    # ── Daily goal ──
    ctx, pg, errs = new_page(b)
    pg.click("#progress-btn"); pg.wait_for_timeout(300); pg.click(".seg[data-set=goal] .seg-btn[data-val='10']"); pg.click("#stats-close-btn"); pg.wait_for_timeout(250)
    check("goal button shows 0/10", pg.inner_text("#goal-text").strip() == "0/10", pg.inner_text("#goal-text"))
    for i in range(10):
        pg.click("#card-scene"); pg.wait_for_timeout(150)
        if i == 4: check("goal button counts flips (5/10)", pg.inner_text("#goal-text").strip() == "5/10", pg.inner_text("#goal-text"))
        if i < 9: pg.click("#next-btn"); pg.wait_for_timeout(380)
    pg.wait_for_timeout(1000)
    check("goal reached shows the done dialog", pg.locator("#goal-prompt.visible").count() == 1)
    check("done dialog mentions cards studied", "10 cards" in pg.inner_text("#goal-desc"), pg.inner_text("#goal-desc"))
    daily = json.loads(pg.evaluate("localStorage.getItem('kana-daily')"))
    check("daily state recorded", daily["hit"] and len(daily["cards"]) == 10, daily)
    days = json.loads(pg.evaluate("localStorage.getItem('kana-days')"))
    check("day streak saved", pg.evaluate(TODAY) in days, days)
    check("progress button marked done", "done" in pg.get_attribute("#progress-btn", "class"))
    pg.click("#goal-more-btn"); pg.wait_for_timeout(300)
    pg.click("#next-btn"); pg.wait_for_timeout(400)
    check("done dialog does not return for the same day", pg.locator("#goal-prompt.visible").count() == 0)
    pg.click("#progress-btn"); pg.wait_for_timeout(300)
    check("stats show 1-day streak", "1-day streak" in pg.inner_text("#stats-body"), pg.inner_text("#stats-body")[:120])
    check("stats show cards today", "10 / 10 cards today" in pg.inner_text("#stats-body"))
    check("no page errors (goal)", not errs, errs); ctx.close()

    # ── Gojuon chart ──
    ctx, pg, errs = new_page(b)
    pg.click("#grid-btn"); pg.wait_for_timeout(500)
    check("chart has three sections", pg.locator(".grid-sec-title").count() == 3)
    check("chart has 104 real tiles", pg.locator("#grid-matrix .grid-tile:not(.ghost)").count() == 104)
    check("chart ya/wa/n gaps are placeholders", pg.locator("#grid-matrix .grid-tile.ghost").count() == 2 + 3 + 4, pg.locator("#grid-matrix .grid-tile.ghost").count())
    check("combo rows use 3 columns", pg.evaluate("getComputedStyle(document.querySelectorAll('.grid-sec-body')[2]).gridTemplateColumns.split(' ').length") == 3)
    pg.click(".grid-filter-pill[data-filter=known]"); pg.wait_for_timeout(200)
    check("filtered view falls back to a flat list", pg.locator(".grid-sec-title").count() == 0)
    pg.click(".grid-filter-pill[data-filter=all]"); pg.click("#grid-close-bottom-btn"); pg.wait_for_timeout(250)
    check("no page errors (chart)", not errs, errs); ctx.close()

    # ── Writing practice ──
    ctx, pg, errs = new_page(b)
    pg.click("#write-btn"); pg.wait_for_timeout(3200)
    check("write dialog shows あ strokes (3)", pg.locator(".w-draw").count() == 3, pg.locator(".w-draw").count())
    check("stroke numbers drawn", pg.locator(".w-num").count() == 3)
    check("title names the character", "あ" in pg.inner_text("#write-title"))
    bb = pg.locator("#write-canvas").bounding_box()
    pg.mouse.move(bb["x"] + 40, bb["y"] + 40); pg.mouse.down(); pg.mouse.move(bb["x"] + 150, bb["y"] + 120, steps=6); pg.mouse.up()
    ink = lambda: pg.evaluate("(()=>{const c=document.getElementById('write-canvas');const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;let n=0;for(let i=3;i<d.length;i+=4)if(d[i])n++;return n})()")
    check("drawing leaves ink on the canvas", ink() > 200, ink())
    pg.click("#write-clear-btn"); check("clear wipes it", ink() == 0)
    pg.click("#write-guide-btn"); check("guide toggles off", "no-guide" in pg.get_attribute("#write-stage", "class"))
    pg.click("#write-close-btn"); pg.wait_for_timeout(300)
    pg.evaluate("document.querySelector('.tab-btn[data-script=numbers]').click()"); pg.wait_for_timeout(200)
    pg.click("#write-btn"); pg.wait_for_timeout(1500)
    check("numbers have stroke data too", pg.locator(".w-draw").count() == 1, pg.locator(".w-draw").count())
    pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
    check("Escape closes the dialog", pg.locator("#write-prompt.visible").count() == 0)
    pg.evaluate("document.querySelector('.tab-btn[data-script=kanji]').click()"); pg.wait_for_timeout(200)
    pg.keyboard.press("w"); pg.wait_for_timeout(1500)
    check("W key opens writing practice for kanji", pg.locator("#write-prompt.visible").count() == 1 and pg.locator(".w-draw").count() >= 3)
    check("no page errors (write)", not errs, errs); ctx.close()

    # ── Japanese UI for the new screens ──
    ctx, pg, errs = new_page(b)
    pg.click("#lang-toggle-btn"); pg.wait_for_timeout(300)
    pg.click("#progress-btn"); pg.wait_for_timeout(300)
    body = pg.inner_text("#stats-body")
    check("stats are translated", "よく間違えるカード" in body and "設定" in body and "1日の目標" in body, body[:150])
    pg.click("#stats-close-btn"); pg.wait_for_timeout(250)
    check("write button translated", "書く" in pg.inner_text("#write-btn"))
    check("no page errors (ja)", not errs, errs); ctx.close()

    # ── Keyboard, focus and dialog accessibility ──
    ctx, pg, errs = new_page(b)
    hidden_reach = []
    for _ in range(70):
        pg.keyboard.press("Tab")
        inside = pg.evaluate("(()=>{const a=document.activeElement;const m=a&&a.closest('.login-prompt');return m?!m.classList.contains('visible'):false})()")
        if inside: hidden_reach.append(pg.evaluate("document.activeElement.id||document.activeElement.className"))
    check("Tab never lands on controls inside closed dialogs", not hidden_reach, hidden_reach)
    check("hidden card face is inert while the front shows", pg.evaluate("document.querySelector('.card-back').inert === true"))
    pg.keyboard.press("Space"); pg.wait_for_timeout(300)
    check("Space flips the card and swaps the inert face", pg.evaluate("document.querySelector('.card-back').inert === false && document.querySelector('.card-front').inert === true"))
    pg.click("#grid-btn"); pg.wait_for_timeout(500)
    check("dialog has role and is modal", pg.evaluate("(()=>{const b=document.querySelector('#grid-prompt .login-box');return b.getAttribute('role')==='dialog'&&b.getAttribute('aria-modal')==='true'&&!!b.getAttribute('aria-labelledby')})()"))
    check("focus moves into the opened dialog", pg.evaluate("!!document.activeElement.closest('#grid-prompt')"))
    for _ in range(40):
        pg.keyboard.press("Tab")
        if not pg.evaluate("!!document.activeElement.closest('#grid-prompt')"): break
    check("Tab stays trapped inside the dialog", pg.evaluate("!!document.activeElement.closest('#grid-prompt')"))
    pg.locator("#grid-matrix .grid-tile[role=button]").nth(2).focus(); pg.keyboard.press("Enter"); pg.wait_for_timeout(500)
    check("grid tile is keyboard-activatable (Enter jumps to card 3)", pg.inner_text("#pos-label").startswith("3 /"), pg.inner_text("#pos-label"))
    check("dialog closed and focus returned to the page", pg.evaluate("!document.activeElement.closest('.login-prompt')"))
    pg.keyboard.press("Control+k"); pg.keyboard.press("Control+s"); pg.wait_for_timeout(200)
    check("browser shortcuts do not trigger Mark Known", "0 known" in pg.inner_text("#known-label"))
    check("page has one h1", pg.locator("h1").count() == 1)
    check("viewport does not disable zoom", "user-scalable" not in pg.evaluate("document.querySelector('meta[name=viewport]').content"))
    check("no page errors (a11y)", not errs, errs); ctx.close()

    # Typing field must not steal keys while the card is face-down
    ctx = b.new_context(viewport={"width": 1280, "height": 900}, service_workers="block")
    ctx.add_init_script("localStorage.setItem('kana-skip-sync','true');localStorage.setItem('kana-settings',JSON.stringify({goal:20,qtype:'typing',pace:'standard'}));")
    pg = ctx.new_page(); pg.goto(BASE + "/index.html"); pg.wait_for_timeout(600)
    pg.click("#mode-revision-btn"); pg.wait_for_timeout(300)
    check("type box is not focused while the card is face-down", pg.evaluate("document.activeElement.id") != "type-input")
    pg.keyboard.press("Space"); pg.wait_for_timeout(500)
    check("Space flips the card in typing mode", pg.evaluate("document.getElementById('card-inner').classList.contains('flipped')"))
    check("type box gets focus once the card is face-up", pg.evaluate("document.activeElement.id") == "type-input")
    ctx.close()

    # Malformed saved data must not break start-up
    ctx = b.new_context(viewport={"width": 390, "height": 800}, service_workers="block")
    ctx.add_init_script("localStorage.setItem('kana-skip-sync','true');localStorage.setItem('kana-known-cards','\"abc\"');localStorage.setItem('kana-known-meta','[1,2]');"
                        "localStorage.setItem('kana-srs','{\"あ\":null}');localStorage.setItem('kana-miss','[]');localStorage.setItem('kana-settings','{\"goal\":7}');")
    pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(BASE + "/index.html"); pg.wait_for_timeout(700)
    check("app starts with corrupted storage", pg.inner_text("#pos-label").startswith("1 /") and not errs, errs)
    check("invalid goal falls back to 20", pg.inner_text("#goal-text").strip() == "0/20")
    ctx.close()

    # ── Swipe: the card follows the finger, springs back, or commits ──
    ctx = b.new_context(**p.devices["iPhone 13"], service_workers="block")
    ctx.add_init_script("localStorage.setItem('kana-skip-sync','true');")
    pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(BASE + "/index.html"); pg.wait_for_timeout(1500)
    cdp = ctx.new_cdp_session(pg)
    tp = lambda x, y=400: [{"x": x, "y": y, "id": 0}]
    def touch(t, pts): cdp.send("Input.dispatchTouchEvent", {"type": t, "touchPoints": pts})
    cs = lambda: pg.evaluate("document.getElementById('card-scene').style.transform")
    touch("touchStart", tp(300))
    for i in range(1, 9): touch("touchMove", tp(300 - i * 18))
    check("card follows the finger while dragging", "translateX(-144px)" in cs(), cs())
    touch("touchEnd", []); pg.wait_for_timeout(700)
    check("a long drag commits to the next card", pg.inner_text("#pos-label").startswith("2 /"), pg.inner_text("#pos-label"))
    check("card settles back to rest after the swipe", cs() == "", cs())
    touch("touchStart", tp(200))
    for i in range(1, 5): touch("touchMove", tp(200 + i * 8))
    touch("touchEnd", []); pg.wait_for_timeout(500)
    check("a short drag springs back without changing card", pg.inner_text("#pos-label").startswith("2 /") and cs() == "", (pg.inner_text("#pos-label"), cs()))
    touch("touchStart", tp(200))
    for i in range(1, 6): touch("touchMove", tp(203, 400 + i * 12))
    check("a vertical drag does not move the card", cs() == "", cs())
    touch("touchEnd", []); pg.wait_for_timeout(300)
    check("no page errors (swipe)", not errs, errs); ctx.close()

    # ── Phone: five-button row fits ──
    for w, h in ((320, 640), (390, 844)):
        ctx, pg, errs = new_page(b, w, h)
        r = pg.evaluate("[...document.querySelectorAll('.secondary .sec-btn')].map(b=>{const r=b.getBoundingClientRect();return [Math.round(r.left),Math.round(r.right),Math.round(r.height)]})")
        check(f"{w}px: five buttons", len(r) == 5)
        check(f"{w}px: buttons inside viewport and >=40px tall", all(a >= 0 and c <= w and hh >= 40 for a, c, hh in r), r)
        check(f"{w}px: no horizontal scroll", pg.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        ctx.close()
    b.close()

print(f"\n{checks} checks, {len(fails)} failed")
if fails: print("\n".join(fails)); sys.exit(1)
print("ALL PASS")
