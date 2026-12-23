"""Render annotated LinkedIn posters (1080x1350, EN + JA) from clean phone screenshots.

Usage (repo root):  python -m http.server 8791  (other terminal), then
    python -X utf8 -I scripts/create_annotated_shots.py
Outputs: recordings/mobile_demo/posters/{en,ja}/NN_name.png and carousel_{en,ja}.pdf
Requires: playwright (+chromium), Pillow, Windows fonts (Yu Gothic / Segoe UI).
"""
import os
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

BASE = os.environ.get("BASE", "http://localhost:8791/")
ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "recordings", "mobile_demo")
RAW = os.path.join(ROOT, "clean")
os.makedirs(RAW, exist_ok=True)
CW, CH = 1080, 1350
FONT_EN = "C:/Windows/Fonts/segoeuib.ttf"
FONT_JA = "C:/Windows/Fonts/YuGothB.ttc"
FONT_SUB = "C:/Windows/Fonts/segoeui.ttf"

# poster definitions: name, bg gradient, headline/sub (en, ja), callouts (selector, en, ja, side, target-x-fraction)
POSTERS = [
    ("01_decks", ("#c0392b", "#ff7a59"),
     ("Learn Japanese, one card at a time", "Kana, numbers & N5 kanji. Free, no ads."),
     ("カードで楽しく日本語を学ぼう", "かな・数字・N5漢字。無料・広告なし"),
     [("#card-scene", "Tap a card to flip it", "タップでカードをめくる", "L", 0.0),
      (".tabs", "4 decks: hiragana, katakana, numbers, kanji", "4つのデッキ:ひらがな・カタカナ・数字・漢字", "R", 1.0),
      ("#mode-revision-btn", "Learn or Revision mode", "「学習」と「復習」モード", "L", 0.0),
      ("#auth-bar", "Sign in to sync devices", "ログインして端末間で同期", "R", 1.0)]),
    ("02_flip", ("#c0392b", "#ff7a59"),
     ("Hear it. See it. Remember it.", "Reading, emoji hint and audio on every card"),
     ("聞いて、見て、覚える", "どのカードにも読み・絵文字・音声つき"),
     [("#speaker-back", "Tap to hear the sound", "タップで発音を聞く", "L", 0.0),
      ("#romaji-pill", "Romaji reading", "ローマ字の読み", "R", 1.0),
      ("#mark-btn", "Mark it as known", "「覚えた」を記録", "L", 0.0),
      ("#known-label", "Progress updates live", "進捗がリアルタイムで更新", "R", 1.0)]),
    ("03_quiz", ("#1a2a44", "#2c4a7a"),
     ("Quiz yourself. Smartly.", "Spaced repetition brings missed cards back"),
     ("賢く復習する", "間違えたカードは間隔をあけて再出題"),
     [("#due-chip", "Cards due for review", "復習の時期のカード", "L", 0.0),
      ("#streak-badge", "Build a streak", "連続正解を伸ばそう", "R", 1.0),
      (".quiz-option-btn", "Pick the right reading", "正しい読みを選ぶ", "L", 0.0),
      ("#mode-revision-btn", "Revision mode", "復習モード", "R", 1.0)]),
    ("04_dark", ("#0c1420", "#26364f"),
     ("Easy on the eyes", "A polished dark mode for night study"),
     ("夜も目にやさしい", "夜の学習に最適なダークモード"),
     [("#theme-toggle-btn", "Switch light / dark", "ライト/ダークを切替", "L", 0.0),
      ("#card-scene", "Cards stay crisp and readable", "カードも見やすいまま", "R", 1.0),
      ("#grid-btn", "Progress chart", "進捗チャート", "L", 0.0)]),
    ("05_sync", ("#c0392b", "#ff7a59"),
     ("Your progress follows you", "Sync across phone and laptop"),
     ("進捗はどの端末でも", "スマホとPCで同期"),
     [("#google-login-btn", "Sign in with Google to sync", "Googleでログインして同期", "R", 1.0),
      ("#lp-skip-btn", "Or skip: works without an account", "スキップも可(登録不要)", "L", 0.0)]),
]


def capture():
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True,
                            has_touch=True, service_workers="block")
        pg = ctx.new_page()
        pg.add_init_script("localStorage.setItem('kana-skip-sync','true');"
                           "if(!localStorage.getItem('kana-srs'))localStorage.setItem('kana-srs',JSON.stringify("
                           "{'か':{s:1,d:1,t:1},'き':{s:1,d:1,t:1},'く':{s:1,d:1,t:1}}))")
        pg.goto(BASE); pg.wait_for_timeout(1200)
        rects = {}

        def grab(name, sels):
            pg.wait_for_timeout(500)
            pg.screenshot(path=os.path.join(RAW, name + ".png"))
            r = {}
            for s in sels:
                r[s] = pg.evaluate("s=>{const e=document.querySelector(s);if(!e)return null;const b=e.getBoundingClientRect();"
                                   "return [b.left,b.top,b.width,b.height]}", s)
            rects[name] = r

        sels = lambda n: [c[0] for c in next(x for x in POSTERS if x[0] == n)[4]]
        grab("01_decks", sels("01_decks"))
        pg.click("#card-scene"); pg.wait_for_timeout(900)
        pg.click("#mark-btn"); pg.wait_for_timeout(500)
        grab("02_flip", sels("02_flip"))
        pg.click("#next-btn"); pg.wait_for_timeout(600)  # move on: a known card's quiz is locked
        pg.click("#mode-revision-btn"); pg.wait_for_timeout(700)
        pg.click("#card-scene"); pg.wait_for_timeout(800)
        # answer one correctly so a streak shows
        import re
        ch = pg.inner_text("#front-char").strip()
        want = {"あ": "A", "い": "I", "う": "U", "え": "E", "お": "O"}.get(ch)
        opts = pg.query_selector_all(".quiz-option-btn")
        pick = next((o for o in opts if want and re.sub(r"^\d+\s*", "", o.inner_text().strip()).upper() == want), opts[0])
        pick.click(); pg.wait_for_timeout(900)
        pg.click("#next-btn"); pg.wait_for_timeout(500)
        pg.click("#card-scene"); pg.wait_for_timeout(900)
        grab("03_quiz", sels("03_quiz"))
        pg.click("#theme-toggle-btn"); pg.wait_for_timeout(900)
        grab("04_dark", sels("04_dark"))
        pg.click("#theme-toggle-btn"); pg.wait_for_timeout(500)
        pg.click("#auth-bar button"); pg.wait_for_timeout(1000)
        grab("05_sync", sels("05_sync"))
        b.close()
        return rects


def hexrgb(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def gradient(c1, c2):
    a, b = hexrgb(c1), hexrgb(c2)
    im = Image.new("RGB", (CW, CH)); d = ImageDraw.Draw(im)
    for y in range(CH):
        t = y / (CH - 1)
        d.line([(0, y), (CW, y)], fill=tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3)))
    return im


def wrap(draw, text, font, maxw, ja):
    lines, cur = [], ""
    tokens = list(text) if ja else text.split(" ")
    for t in tokens:
        trial = cur + t if ja else (cur + " " + t).strip()
        if draw.textlength(trial, font=font) <= maxw or (ja and t in "」』、。)・:"):
            cur = trial
        else:
            lines.append(cur); cur = t
    lines.append(cur)
    return lines


def render(rects):
    for lang in ("en", "ja"):
        out = os.path.join(ROOT, "posters", lang); os.makedirs(out, exist_ok=True)
        fb = FONT_JA if lang == "ja" else FONT_EN
        ft = ImageFont.truetype(fb, 62 if lang == "en" else 56)
        fs = ImageFont.truetype(FONT_JA if lang == "ja" else FONT_SUB, 30)
        fl = ImageFont.truetype(fb, 27)
        fn = ImageFont.truetype(FONT_EN, 26)
        pages = []
        for name, (c1, c2), en, ja, calls in POSTERS:
            head, sub = en if lang == "en" else ja
            im = gradient(c1, c2); d = ImageDraw.Draw(im)
            y = 56
            size = 62
            while size > 36:
                ft = ImageFont.truetype(fb, size)
                if d.textlength(head, font=ft) <= CW - 100: break
                size -= 2
            d.text((CW / 2, y), head, font=ft, fill="white", anchor="ma"); y += size + 18
            d.text((CW / 2, y + 4), sub, font=fs, fill=(255, 255, 255, 230), anchor="ma")
            # phone
            shot = Image.open(os.path.join(RAW, name + ".png")).convert("RGB")
            ph = 1010; sc = ph / 844; pw = int(390 * sc)
            shot = shot.resize((pw, ph), Image.LANCZOS)
            px, py = (CW - pw) // 2, CH - ph - 34
            bz = 14
            d.rounded_rectangle([px - bz, py - bz, px + pw + bz, py + ph + bz], radius=58, fill=(14, 14, 20))
            mask = Image.new("L", (pw, ph), 0)
            ImageDraw.Draw(mask).rounded_rectangle([0, 0, pw, ph], radius=46, fill=255)
            im.paste(shot, (px, py), mask)
            # callouts: side chosen by target x, label aligned to target y, pushed apart to avoid overlap
            items = []
            for n, (sel, t_en, t_ja, _, fx) in enumerate(calls, 1):
                r = rects[name].get(sel)
                if not r: continue
                tcx = r[0] + r[2] / 2
                side = "L" if tcx < 195 else "R"
                small = r[2] < 120
                cx = px + (r[0] + r[2] * (0.5 if small else (0.15 if side == "L" else 0.85))) * sc
                cy = py + (r[1] + r[3] / 2) * sc
                label = t_en if lang == "en" else t_ja
                boxw = 270
                lines = wrap(d, label, fl, boxw - 28, lang == "ja")
                items.append(dict(n=n, side=side, cx=cx, cy=cy, lines=lines, bh=20 + 33 * len(lines), boxw=boxw))
            # two targets on the same row on one side -> send the rightmost one to the other side
            for side in ("L", "R"):
                grp = sorted([i for i in items if i["side"] == side], key=lambda i: i["cy"])
                for a_, b_ in zip(grp, grp[1:]):
                    if abs(a_["cy"] - b_["cy"]) < 45:
                        mv = max(a_, b_, key=lambda i: i["cx"]) if side == "L" else min(a_, b_, key=lambda i: i["cx"])
                        mv["side"] = "R" if side == "L" else "L"
            for k_, it_ in enumerate(sorted(items, key=lambda i: i["cy"]), 1):
                it_["n"] = k_
            for side in ("L", "R"):
                grp = sorted([i for i in items if i["side"] == side], key=lambda i: i["cy"])
                prev_bottom = 200
                for it in grp:
                    it["by"] = max(it["cy"] - it["bh"] / 2, prev_bottom + 16)
                    prev_bottom = it["by"] + it["bh"]
            for it in items:
                bx = 14 if it["side"] == "L" else CW - it["boxw"] - 14
                by, bh = it["by"], it["bh"]
                ex = bx + it["boxw"] if it["side"] == "L" else bx
                d.line([(ex, by + bh / 2), (it["cx"], it["cy"])], fill=(255, 213, 74), width=4)
                d.ellipse([it["cx"] - 9, it["cy"] - 9, it["cx"] + 9, it["cy"] + 9], fill=(255, 213, 74), outline="white", width=3)
                d.rounded_rectangle([bx, by, bx + it["boxw"], by + bh], radius=18, fill=(255, 255, 255))
                d.ellipse([bx - 6, by - 10, bx + 30, by + 26], fill=(255, 193, 7))
                d.text((bx + 12, by + 8), str(it["n"]), font=fn, fill=(40, 30, 0), anchor="mm")
                for k, ln in enumerate(it["lines"]):
                    d.text((bx + 14 + (14 if k == 0 else 0), by + 10 + 33 * k), ln, font=fl, fill=(30, 30, 45))
            fp = os.path.join(out, name + ".png"); im.save(fp); pages.append(im)
        pages[0].save(os.path.join(ROOT, f"carousel_{lang}.pdf"), save_all=True, append_images=pages[1:])
        print("wrote", lang, len(pages))


if __name__ == "__main__":
    render(capture())
