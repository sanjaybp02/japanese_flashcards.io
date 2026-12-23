# Japanese Flash Cards

Learn hiragana, katakana, numbers and N5 kanji with flash cards, quizzes and spaced repetition.
Works offline once loaded and can be installed to a phone's home screen.

**Live:** https://japanese-flash-cards.web.app (also on https://sanjaybp02.github.io/japanese_flashcards.io/)

## Features

- Five decks: Hiragana, Katakana, Both, Numbers, Kanji
- **Learn mode**: flip cards, hear pronunciation, mark cards as known
- **Revision mode**: 3-choice quiz with streaks; answers feed a spaced-repetition schedule
  (Leitner boxes: 10 min, 1, 3, 7, 14, 30 days) and a "due" chip filters the deck to cards that need review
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
| `scripts/make_icons.py` | Regenerates the PNG app icons (needs Pillow + the Zen Maru Gothic Black font) |
| `firestore.rules` | Per-user Firestore access rules |
| `tests/app.test.mjs` | Unit tests |
| `tests/e2e/sync_e2e.py` | Two-device sync test (Playwright, fake Firestore) |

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
