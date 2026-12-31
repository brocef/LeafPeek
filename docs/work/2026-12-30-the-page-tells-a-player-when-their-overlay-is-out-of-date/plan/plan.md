# Plan: the page tells a player when their overlay is out of date

One branch and one merge. All paths without a folder in front lie in `official-web-app/`. Nothing in `rust/` or `web/` changes, so no person has to review the overlay's connection.

**It begins after step 13 of the browser-only item is in `main`,** since both change `app/(player)/overlay-words.ts` and its tests. That step may have reworded `UPDATE_IT` and the links; its words stay, and this plan only adds to them.

## Steps

### 1. Which version is how old

- **New: `app/(player)/overlay-age.ts`.** `GIVEN_OUT` with `newest` and `safeFrom`, and `ageOf(version, givenOut = GIVEN_OUT)`, which gives `"older"`, `"unsafe"` or null by the spec's table. `newest` is the last release at that time. Above the two values a comment says who sets them and when, and names `docs/official-site.md`.
- **New: `test/plain/overlay-age.test.ts`.** Criteria 1 and 6. For 6 it reads the names in `../docs/release-notes/`, and fails when it finds none.
- **Proof:** the new test passes. Set `newest` to another version, and `safeFrom` to one above it: it fails each time.

### 2. What the page says

- **`app/(player)/overlay-words.ts`:** the sentence for an older overlay, the warning, the strip's sentence, and the link `DOWNLOAD` with its words. `overlaySays` and `stripSays` get `givenOut` as a last parameter with `GIVEN_OUT` as its usual value, so that tests can give made-up versions. In `overlaySays` only the plain "joined" case changes; in `stripSays` a joined link whose overlay is unsafe comes first.
- **`app/(player)/OverlayPage.tsx`:** the second link in the passage that `updates` shows.
- **`test/overlay-program.ts`:** the made-up overlay's version becomes a field, 9.8.7 at first.
- **`test/plain/overlay.test.ts`:** criteria 2, 3 and 4. The tests that are there stay as they are.
- **`test/browser/overlay.test.ts`:** criterion 5.
- **Proof:** these tests. Planted faults, each of which a test must notice: the versions compared as text (0.10.0 before 0.9.0); the older one told in the strip too; the warning left out of the strip; the sentence shown for `0.5.0-dev`.

### 3. Who sets the version

- **`docs/official-site.md`,** a new part after "Bringing a new version": "When a new overlay is given out". In this order: the release is there with its downloads; set `newest`; set `safeFrom` to this version if it mends a fault that matters for players' safety; `npm test`; bring the site online.
- **`../CONTRIBUTING.md`,** "Making a version": one line at the end of step 10 that leads there.
- **Proof:** read by the reviewer; no test can.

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
| 1, 6 | 1 |
| 2, 3, 4, 5 | 2 |
| 7 | before the merge: `git diff --stat main -- rust web`, and the two tests named there |

## Verification

- **At the end, once:** `npm test` and `npm run test:full` in `official-web-app/`, and `tcw validate`.
- **By the owner, on the real site:** the QA plan's scenarios, once a release newer than 0.4.0 is out. No overlay is older than the newest one before that, but for 0.2.0 and 0.3.0.
- **Not checked by anything:** that the site goes online only after the download is there.
