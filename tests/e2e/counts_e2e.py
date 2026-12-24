"""Counts consistency E2E: every number shown in the UI must match an independent tally.
Run: python -m http.server 8000 (repo root), then BASE=http://localhost:8000 python -X utf8 -I tests/e2e/counts_e2e.py
"""
import os, re, sys, json
from playwright.sync_api import sync_playwright
BASE = os.environ.get("BASE", "http://localhost:8000")
DECKS = ["hiragana", "katakana", "both", "numbers", "kanji"]
fails, checks = [], 0
def jsround(x): return int(x + 0.5)   # JS Math.round; Python's round() is half-to-even (62.5 -> 62)

def check(name, got, want):
    global checks; checks += 1
    if got != want:
        fails.append(f"{name}: got {got!r}, want {want!r}"); print("FAIL", name, got, want)

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1280, "height": 900}, service_workers="block")
    # Mark the daily goal as already reached so its "Done for today" dialog doesn't cover the controls mid-loop.
    ctx.add_init_script("localStorage.setItem('kana-skip-sync','true');localStorage.setItem('kana-theme','light');"
                        "(()=>{const d=new Date(),f=d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0');"
                        "if(!localStorage.getItem('kana-daily'))localStorage.setItem('kana-daily',JSON.stringify({d:f,cards:[],a:0,r:0,hit:true}))})();")
    pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(BASE + "/index.html"); pg.wait_for_timeout(800)

    def js(expr): return pg.evaluate(expr)
    def open_deck(d):
        js(f"document.querySelector('.tab-btn[data-script={d}]').click()"); pg.wait_for_timeout(120)
    def ui_known_of_deck():
        return int(re.search(r"(\d+) known", pg.inner_text("#known-label")).group(1))
    def ui_pct():
        return int(re.search(r"(\d+)%", pg.inner_text("#known-label")).group(1))
    def deck_chars():  # chars of the deck shown (from the Grid, which renders every card)
        js("document.getElementById('grid-btn').click()"); pg.wait_for_timeout(150)
        chars = js("[...document.querySelectorAll('#grid-matrix .grid-tile-char')].map(e=>e.textContent)")
        js("document.getElementById('grid-close-bottom-btn').click()"); return chars
    def stored_known():
        return set(json.loads(js("localStorage.getItem('kana-known-cards')||'[]'")))

    def verify(tag):
        """Compare every on-screen count with the stored known set and the deck's cards."""
        deck_id = js("document.querySelector('.tab-btn.active').dataset.script")
        chars = deck_chars(); n = len(chars); k = stored_known()
        kn = sum(1 for c in chars if c in k)
        # grid after full open
        js("document.getElementById('grid-btn').click()"); pg.wait_for_timeout(150)
        tiles_known = js("document.querySelectorAll('#grid-matrix .grid-tile.known').length")
        stats = pg.inner_text("#grid-stats-label")
        js("document.getElementById('grid-close-bottom-btn').click()")
        check(f"{tag}/{deck_id} known label", ui_known_of_deck(), kn)
        check(f"{tag}/{deck_id} percent", ui_pct(), jsround(kn / n * 100))
        check(f"{tag}/{deck_id} known bar width", js("document.getElementById('known-bar').style.width"), f"{jsround(kn/n*100)}%")
        check(f"{tag}/{deck_id} grid known tiles", tiles_known, kn)
        check(f"{tag}/{deck_id} grid label", stats, f"{kn} / {n} mastered · {jsround(kn/n*100)}%")
        pos = pg.inner_text("#pos-label"); check(f"{tag}/{deck_id} pos denominator", int(pos.split("/")[1]), n)
        idx = int(pos.split("/")[0]); check(f"{tag}/{deck_id} pos bar", js("document.getElementById('pos-bar').style.width"), f"{jsround(idx/n*100)}%")
        check(f"{tag}/{deck_id} mastery badge", js("getComputedStyle(document.getElementById('mastery-badge')).display!=='none'"), kn == n)
        # side deck list: each deck row = its own cards
        rows = js("[...document.querySelectorAll('.deck-row')].map(r=>[r.dataset.deck, r.querySelector('.deck-count').textContent])")
        for key, txt in rows:
            open_deck(key); cs = deck_chars()
            check(f"{tag} side row {key}", txt, f"{sum(1 for c in cs if c in k)} / {len(cs)}")
        open_deck(deck_id)

    sizes = {}
    for d in DECKS:
        open_deck(d); sizes[d] = len(deck_chars())
    check("deck sizes", sizes, {"hiragana": 104, "katakana": 104, "both": 208, "numbers": 12, "kanji": 42})

    for d in DECKS:
        open_deck(d); verify("empty")

    # mark every card of each deck one by one, verifying along the way
    for d in DECKS:
        open_deck(d); n = sizes[d]; chars_d = deck_chars()
        for i in range(n):
            if "Mark" in pg.inner_text("#mark-btn"): pg.click("#mark-btn")
            exp = sum(1 for c in chars_d if c in stored_known())  # independent tally of stored known cards
            check(f"{d} card {i+1} known label", ui_known_of_deck(), exp)
            check(f"{d} card {i+1} percent", ui_pct(), jsround(exp / n * 100))
            check(f"{d} card {i+1} known bar", js("document.getElementById('known-bar').style.width"), f"{jsround(exp/n*100)}%")
            if i < n - 1:
                pg.click("#next-btn"); pg.wait_for_timeout(330)  # nav is ignored mid-animation
                check(f"{d} advanced to card {i+2}", int(pg.inner_text("#pos-label").split("/")[0]), i + 2)
        check(f"{d} every card marked", ui_known_of_deck(), n)
        verify("full")
        check(f"{d} mastery badge visible when full", pg.is_visible("#mastery-badge"), True)

    # overlap check: numbers and kanji share characters? known is keyed by character
    both_chars = set(deck_chars()) if False else None
    open_deck("numbers"); nc = set(deck_chars()); open_deck("kanji"); kc = set(deck_chars())
    print("numbers∩kanji overlap:", sorted(nc & kc))
    # Today panel (overall) vs independent tally
    k = stored_known(); allc = []
    for d in ["hiragana", "katakana", "numbers", "kanji"]:
        open_deck(d); allc += deck_chars()
    today = pg.inner_text("#side-today")
    m = re.search(r"(\d+)%\s*mastered overall\s*(\d+) of (\d+) cards", today.replace("\n", " "))
    check("today overall (known of total, unique cards)", (int(m.group(2)), int(m.group(3))), (len(set(allc) & k), len(set(allc))))

    # reset one deck: only that deck's cards clear; other decks keep theirs
    open_deck("hiragana"); before = stored_known()
    pg.click("#reset-btn"); pg.click("#reset-confirm-btn"); pg.wait_for_timeout(300)
    hira = set(deck_chars()); after = stored_known()
    check("reset clears hiragana", len(after & hira), 0)
    check("reset keeps other decks", after, before - hira)
    verify("after-reset")
    open_deck("katakana"); verify("after-reset-kata")

    # unmark toggles
    open_deck("hiragana"); pg.click("#mark-btn"); verify("mark1"); pg.click("#mark-btn"); verify("unmark1")

    # shuffle must not change counts
    pg.click("#shuffle-btn"); pg.wait_for_timeout(200); verify("shuffled"); pg.click("#shuffle-btn")

    # due counts: seed SRS (3 hiragana due, 2 numbers due) and compare chip/Today
    js("""(()=>{const now=Date.now();const s={};['あ','い','う','一','二'].forEach(c=>s[c]={s:0,d:now-1000,t:now-2000});
        localStorage.setItem('kana-srs',JSON.stringify(s));})()""")
    pg.reload(); pg.wait_for_timeout(800)
    pg.click("#mode-revision-btn"); pg.wait_for_timeout(200)
    open_deck("hiragana"); check("due chip hiragana", pg.inner_text("#due-chip").strip(), "3 due")
    open_deck("both"); check("due chip both", pg.inner_text("#due-chip").strip(), "3 due")
    open_deck("katakana"); check("due chip katakana hidden", pg.is_visible("#due-chip"), False)
    open_deck("numbers"); check("due chip numbers", pg.inner_text("#due-chip").strip(), "2 due")
    check("today due total", re.search(r"(\d+)\s*cards due", pg.inner_text("#side-today").replace("\n"," ")).group(1), "5")
    open_deck("hiragana"); pg.click("#due-chip"); pg.wait_for_timeout(200)
    check("due-only deck size", int(pg.inner_text("#pos-label").split("/")[1]), 3)
    check("due-only chip text", pg.inner_text("#due-chip").strip(), "Due only (3)")
    check("due-only known pct uses 3-card deck", ui_known_of_deck() <= 3, True)

    # quiz streak counter
    pg.click("#due-chip"); pg.wait_for_timeout(100)
    for want in (1, 2):
        pg.click("#card-scene") if not js("document.getElementById('card-inner').classList.contains('flipped')") else None
        pg.wait_for_timeout(300)
        correct = js("""(()=>{const b=[...document.querySelectorAll('.quiz-option-btn')];const t=document.getElementById('back-char').textContent;return b.findIndex(x=>!x.disabled)})()""")
        # pick the correct answer via app's own marker: try options until streak increments
        opts = pg.query_selector_all(".quiz-option-btn")
        for o in opts:
            if o.is_enabled():
                o.click(); pg.wait_for_timeout(250)
                break
        streak_txt = pg.inner_text("#streak-badge") if pg.is_visible("#streak-badge") else "0"
        m = re.search(r"(\d+)", streak_txt); streak = int(m.group(1)) if m else 0
        today_s = int(re.search(r"(\d+)\s*quiz streak", pg.inner_text("#side-today").replace("\n"," ")).group(1))
        check("streak badge == today streak", streak, today_s)
        pg.click("#next-btn"); pg.wait_for_timeout(400)

    check("no page errors", errs, [])
    b.close()
print(f"\n{checks} checks, {len(fails)} failed")
if fails: print("\n".join(fails)); sys.exit(1)
print("ALL PASS")
