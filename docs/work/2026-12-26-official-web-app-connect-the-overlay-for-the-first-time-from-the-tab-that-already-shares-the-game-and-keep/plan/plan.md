# Plan: joining the overlay from the browser that shares the game

Paths without a folder are in `official-web-app/app/`. The numbers in brackets are those of the spec's criteria. In each step the tests come first and are seen to fail.

## Steps

1. **What was pasted** (2, 3). `Overlay` in `(player)/overlay.ts` gets `connectWith(pasted)`. It leaves out spaces and line breaks, and refuses what is another site's address or none at all.
   The two sentences stand in `(player)/overlay-words.ts`. Tests: `test/plain/overlay.test.ts`.
2. **From the field to the connection** (6, 7). `overlay-code.ts` gets `put`, and `connectWith` puts the code into the page's memory and connects in the same press.
   `Overlay` also remembers that the overlay has refused this browser's key (`refused`), until the key joins or is another one. The connection's own word on it is lost as soon as the overlay is closed, which is
   what the page asks for. Tests: `test/plain/overlay.test.ts`, with the made-up overlay. One that is too old answers as one that does not know the code: `stranger`.
3. **When field and button show, and the sentences** (4, 7, 10). `overlaySays` in `(player)/overlay-words.ts` gives `field` too, and the new sentences. Tests: one for each row of the table in Design 3.
4. **The field on the page** (1, 5, 8, 9, 11). `(player)/OverlayPage.tsx`, and `site.css` if it needs a style. The browser holds the text and React does not, since React would write it into the page's HTML.
   The field has no name, so no form can send it. Tests: `test/browser/overlay.test.ts`; the look for the code covers cookies, IndexedDB, the console and the server's output too.
5. **Where the code cannot be used** (12, 13). `OverlayWaits.tsx`. Tests: `test/browser/overlay.test.ts`, `test/browser/agreement.test.ts`.
6. **Documents and records.** `official-web-app/docs/design.md`; `README.md`, "Beside the official web app", step 2; `docs/capabilities/official-web-app/overlay/description.md`;
   `docs/release-notes/upcoming/<this item's folder name>.md`.

## Documentation Sync

- `README.md` [Public-API]: step 6. The command itself does not change, so [Public-CLI-API] does not fire.
- `docs/release-notes/upcoming/` [User-Visible]: step 6.
- `docs/privacy.md` and the site's Privacy Policy [Privacy]: read against the change. The spec expects no change.
- `docs/displays.md` [Public-Display-API], `docs/compatibility.md` [Compatibility], `docs/screenshots/` [Screenshots]: not touched. The messages, the systems and the pictures stay.
- `docs/design.md` [Design-Decision]: the site's decisions stand in `official-web-app/docs/design.md`.

## Verification

- The page is looked at in pictures of the headless browser, at narrow and normal width. The site has one look, a dark one.
- `npm test` and `npm run test:full` in `official-web-app/`, `tests/test_official_web_app_apart.py`, `tcw validate`.
- (14) `git diff main` names no file under `leafpeek/` or `web/`.
- **What no test shows** is in the QA plan, a comment on this item: Chrome's real question, copying from PowerShell, and the game.
