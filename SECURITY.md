# Security Policy

## Reporting a vulnerability

Please report security issues privately through GitHub's
[private vulnerability reporting](https://github.com/sanjaybp02/japanese_flashcards.io/security/advisories/new)
rather than opening a public issue. You can expect an initial reply within a few days.

## Scope notes

- The app is a static site. User progress is stored in the browser (`localStorage`) and, for signed-in
  users, in Firestore under `users/{uid}/progress/*`.
- Firestore Security Rules (`firestore.rules`) restrict that data to the authenticated owner. Changes to
  those rules should be reviewed carefully.
- The Firebase web API key in `app.js` is a public client identifier, not a secret. It is restricted by
  HTTP referrer in Google Cloud Console.
