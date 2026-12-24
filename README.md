# Japanese Flash Cards

Learn hiragana, katakana, numbers and N5 kanji with flash cards, quizzes and spaced repetition.
Works offline once loaded and can be installed to a phone's home screen.

**Live:** https://japanese-flash-cards.web.app (also on https://sanjaybp02.github.io/japanese_flashcards.io/)

## Features

- Five decks: Hiragana, Katakana, Both, Numbers, Kanji. The kana decks include voiced (が), semi-voiced (ぱ) and combo (きゃ) kana, and the Grid shows the real gojūon chart
- **Learn mode**: flip cards, hear pronunciation, mark cards as known
- **Revision mode**: 3-choice or typed quiz (settings: Choices / Typing / Mixed). Wrong options are look-alike characters
  (さ/ち, シ/ツ). A wrong answer turns red and you can keep trying; only the first attempt is graded.
  Two quick correct answers promote a card to Known automatically.
- **Spaced repetition** (Leitner boxes: 10 min, 1, 3, 7, 14, 30 days): a fast correct answer jumps two boxes, a slow one holds its
  box; the "Review pace" setting (Intensive / Standard / Relaxed) stretches the intervals. A "due" chip filters the deck to cards that need review
- **Mistakes**: cards you miss are tracked; a "Mistakes" chip reviews only those, and the Progress dialog lists your five most-confused cards
- **Daily goal** (10 / 20 / 50 cards) with a progress ring, a "Done for today" screen and a day streak (stored on the device)
- **Writing practice**: stroke-order animation and a trace pad for every kana, number and N5 kanji (press `W`)
- English / 日本語 interface
- Progress grid, light and dark themes, keyboard shortcuts (press `?`), swipe navigation on touch devices
- Optional Google sign-in syncs progress across devices via Firestore (per-card timestamps, so resets and un-marks
  propagate correctly); works fully offline, and even if Firebase fails to load
- Installable PWA with offline support

## Project layout

| File | Purpose |
| --- | --- |
| `index.html` | Markup |
| `styles.css` | All styling and themes |
| `app.js` | Card data, app logic, Firebase sync |
| `sw.js`, `manifest.webmanifest`, `icons/` | PWA offline support and install metadata |
| `strokes.json`, `scripts/build_strokes.py` | Stroke-order paths for writing practice, generated from [KanjiVG](https://kanjivg.tagaini.net/) (CC BY-SA 3.0, (c) Ulrich Apel); regenerate with `python -X utf8 -I scripts/build_strokes.py` |
| `scripts/make_icons.py` | Regenerates the PNG app icons (needs Pillow + the Zen Maru Gothic Black font) |
| `firestore.rules` | Per-user Firestore access rules |
| `tests/app.test.mjs` | Unit tests |
| `tests/e2e/sync_e2e.py` | Two-device sync test (Playwright, fake Firestore) |
| `tests/e2e/counts_e2e.py` | Every on-screen count versus an independent tally, across all decks |
| `tests/e2e/mobile_e2e.py` | Touch, swipe, layout, landscape, PWA and offline checks on six emulated devices |
| `tests/e2e/study_e2e.py` | Wrong-answer retry, typing quiz, daily goal, mistakes, gojūon chart, writing practice |

## Credits

Stroke-order data: KanjiVG, (c) Ulrich Apel, licensed [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/). `strokes.json` is derived from it and shares that licence.

## Development

No build step. Serve the folder with any static server and open it:

```
python -m http.server 8000
```

Run the unit tests (Node 18+):

```
node --test tests/app.test.mjs
```

## Deploy

- GitHub Pages deploys automatically on push to `main` (`.github/workflows/static.yml`).
- Firebase Hosting: `npx firebase-tools deploy --only hosting`. Firestore rules: `npx firebase-tools deploy --only firestore:rules`.

When changing cached files (`index.html`, `styles.css`, `app.js`), bump `CACHE` in `sw.js` only if you add or
rename files; the service worker fetches network-first, so normal edits show up on the next load.
