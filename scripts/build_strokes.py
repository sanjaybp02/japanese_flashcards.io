"""Build strokes.json (stroke-order paths for every card glyph) from KanjiVG.

KanjiVG is (c) Ulrich Apel, licensed CC BY-SA 3.0: https://kanjivg.tagaini.net/
The generated strokes.json is derived data and carries the same licence.

Usage: python -X utf8 -I scripts/build_strokes.py
"""
import json, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://raw.githubusercontent.com/KanjiVG/kanjivg/master/kanji/{:05x}.svg"

src = (ROOT / "app.js").read_text(encoding="utf-8")
chars = sorted({ch for m in re.finditer(r'\{c:"([^"]+)"', src) for ch in m.group(1)})

def fetch(ch):
    # curl is used instead of urllib: Python's resolver can stall ~20s per request on some Windows setups.
    url = BASE.format(ord(ch))
    r = subprocess.run(["curl", "-sfL", "--max-time", "30", url], capture_output=True)
    if r.returncode != 0:
        return ch, None, f"curl exit {r.returncode}"
    paths = re.findall(r'<path[^>]*\sd="([^"]+)"', r.stdout.decode("utf-8"))
    return ch, paths, None

out, bad = {}, []
with ThreadPoolExecutor(12) as ex:
    for ch, paths, err in ex.map(fetch, chars):
        if paths: out[ch] = [re.sub(r"\s+", " ", p).strip() for p in paths]
        else: bad.append((ch, err))
(ROOT / "strokes.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print(f"{len(out)}/{len(chars)} glyphs written; missing: {bad}")
sys.exit(1 if bad else 0)
