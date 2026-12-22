# Plan: scroll bars that fit the dark page

1. **Test first:** `web/library/test/scroll-bars.test.ts` reads the rules, since the tests' browser stand-in draws no scroll bar.
2. **`web/library/src/styles.css`** and **`web/local-app/src/page.css`:** the rules.
3. `npm run build:app`, committed alone.

## Documentation Sync

- `docs/look.md`: where scroll bars get their colours.
- `docs/release-notes/upcoming/`: a note.

## Verification

Pictures from Chromium with scroll bars that take up room, in the app and in a page of another site.
