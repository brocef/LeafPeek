# Implement round 2

The rest of the plan, on the same branch. **A player can now add a picture to a problem.** Nothing was deployed, and nothing touched the live site or its database.

## What was done

1. **The table and its store** (`database/migrations/0005-feedback-pictures.sql`, `shared/picture-store.ts`).
2. **Old pictures go by themselves:** `/health` deletes them, and Vercel asks it once a day (`vercel.json`). The firewall's rule `Bodies` lets the new address have larger bodies.
3. **The operator's command** saves a picture as a file, and deletes the file with a later call.
4. **The addresses** `/feedback/picture` and `/feedback/picture/delete`, the form, the profile, the notice and the documents, in one commit.
5. **Main was merged twice,** for `owner-answers` and for what came after it.

## Tests, run on the final code

| Command | Result |
|---|---|
| `npm test` in `official-web-app` | 873 passed |
| Its projects `database` and `browser`, whole | 553 passed |
| Its project `build` | 102 passed |
| `npm test` at the root, after merging main | 1,044 and 14 passed |
| `pytest -n 3 -rs` on 26 files near the change | 1,983 passed, 94 skipped |
| `pytest tests/test_showable.py` with the owner's pictures | 86 passed, none skipped |
| `check-rules leafpeek/`, `tcw validate` | nothing found; 0 errors, 0 warnings |

The 94 were skipped mostly because that run had an empty data folder. **Not run:** the full Python suite, and anything on Windows.

**Rules taken away once:** 13 of the store, 22 of the page and the addresses, and the dropping when the page is covered. Two of the 22 were not noticed at first and got tests: a picture beside an idea, and a request other than POST with a long body.

**In the browser** the file that arrives at the server, and the one in the database, have the very pixels that the page showed, with a frame and a cover by hand. Before Send no request held a picture.

## The promises, searched by hand

These said that no picture is sent, or did not name one, and are changed: `README.md` (3 places), `docs/privacy.md` (6), `docs/design.md` (2), `official-web-app/README.md` (2), `official-web-app/docs/design.md` (3), the notice, the sentences before a share and in the form, and the capability `share-screen`. `docs/displays.md` and `docs/for-developers.md` speak of the reader for other people's pages, which still sends nothing. An older release note for the same release said it too, and is changed.

## Not tried

- A real shared window, a real sound, Edge and Windows. They stay in the QA plan.
- Vercel's daily call. It begins with the deployment.

## Before the first version with pictures goes up

The migration, and the firewall's rule `Bodies`, which has to be set before: `official-web-app/docs/official-site.md` has both.

## Records

The capabilities `feedback`, `read-feedback`, `profile` and `share-screen` and the term `feedback` are changed. `feedback` keeps one new gap: an item's description over a player's shop stays covered in part. No package was added, no older migration changed, and nothing in `web/library/src/share/` or `leafpeek/platform/`.
