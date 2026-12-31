# Plan: the page tells a player when their overlay is out of date

One branch and one merge. All paths without a folder in front lie in `official-web-app/`. Nothing in `rust/` or `web/` changes, so no person has to review the overlay's connection.

**It begins after step 13 of the browser-only item is in `main`,** since both change `app/(player)/overlay-words.ts` and its tests. That step may have reworded `UPDATE_IT` and the links; its words stay, and this plan only adds to them.

## Steps

### 1. Which version is older

- **New: `app/(player)/overlay-age.ts`.** `NEWEST`, the last release at that time, and `isOlder(version, newest = NEWEST)` by the spec's table. Above `NEWEST` a comment says when it is set, and names `../CONTRIBUTING.md`.
- **New: `test/plain/overlay-age.test.ts`.** Criteria 1 and 5. For 5 it reads `../docs/release-notes/`, and fails when it finds no notes there.
- **Proof:** the new test passes, and fails when `NEWEST` is set to another version.

### 2. What the page says

- **`app/(player)/overlay-words.ts`:** the sentence, and the link `DOWNLOAD` with its words. `overlaySays` gets `newest` as a last parameter with `NEWEST` as its usual value, so that tests can give a made-up one. Only the plain "joined" case changes.
- **`app/(player)/OverlayPage.tsx`:** the second link in the passage that `updates` shows.
- **`test/overlay-program.ts`:** the made-up overlay's version becomes a field, 9.8.7 at first.
- **`test/plain/overlay.test.ts`:** criteria 2 and 3. The tests that are there stay as they are.
- **`test/browser/overlay.test.ts`:** criterion 4.
- **Proof:** these tests. Planted faults, each of which a test must notice: the versions compared as text (0.10.0 before 0.9.0); the sentence shown for `0.5.0-dev`; the link left out of the page.

### 3. The steps of a release

- **`../CONTRIBUTING.md`,** "Making a version":
  - Step 2: set `NEWEST` in the same commit as the notes.
  - Step 4: `npm test` in `official-web-app/` is one of the checks.
  - Step 10: at its end, open `https://github.com/brocef/LeafPeek/releases/tag/v<version>` in a private window. When it shows the downloads, bring the site online, and not before.
  - Where it speaks of a bad download: write `**Withdrawn on <day>.**` and the reason into its notes, here and on GitHub, set `NEWEST` back, and bring the site online.
- **`docs/official-site.md`,** "Bringing a new version": not between a version's notes and its release.
- **Proof:** criterion 6, read by the reviewer; no test can.

### 4. Documentation Sync

| Document | What |
|---|---|
| `docs/design.md` (the site's), "The overlay on the game" | where the newest version stands, and why it is asked of nobody |
| `../CONTRIBUTING.md` [Development-Workflow] | step 3 above |
| `../docs/release-notes/upcoming/2026-12-30-the-page-tells-a-player-when-their-overlay-is-out-of-date.md` [User-Visible] | under "New": the site says when a newer overlay is out |
| `../docs/capabilities/` | `official-web-app/overlay`, by the `capabilities-create` skill |
| Not touched | `../docs/displays.md`: the connection is the same. `../docs/privacy.md`: nothing more is read, kept or sent. `../README.md`, unless its part on updating says that nobody tells of a new version |

## Every criterion

| Criterion | Step |
|---|---|
| 1, 5 | 1 |
| 2, 3, 4 | 2 |
| 6 | 3 |
| 7 | before the merge: `git diff --stat main -- rust web`, and the two tests named there |

## Verification

- **At the end, once:** `npm test` and `npm run test:full` in `official-web-app/`, and `tcw validate`.
- **By the owner, on the real site:** the QA plan's scenarios, once a release newer than 0.4.0 is out. No overlay is older than the newest one before that, but for 0.2.0 and 0.3.0.
- **Not checked by anything:** that the site goes online only after the download is there.
