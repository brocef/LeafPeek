# Implement round 1

Branch `show-docs`, worktree `.claude/worktrees/show-docs`. Only documents changed.

## What was done

1. **The examples** were tried first, and again as they stand on the page (below).
2. **`docs/bundled-plugins.md`** has the README's text about the Progression Tracker and the Market Analyzer, word for word (compared by a script).
3. **`docs/privacy.md`** and **`docs/for-developers.md`** are new.
4. **`README.md`** begins with "Your game stays with you" and "Build on it". It went from 502 to about 455 lines. The chart of a server that reads moved to `docs/for-developers.md`.
5. **Corrected in the README:** it said that no web app is available and that the official one is not open yet.
6. **First lines** of `docs/plugins.md`, `docs/displays.md`, `docs/browser-reader.md`, `CONTRIBUTING.md` and `official-web-app/README.md`.

## Claims, and where each is shown

| Claim | Where |
|---|---|
| `leafpeek run`'s page answers on that computer alone | `leafpeek/host/web_page.py:185`, `tests/test_web_page.py:821` |
| It saves recordings and pictures by itself, and both can be turned off | `leafpeek/host/settings.yaml:27` and `32` |
| It contacts one site, for icons, and that can be turned off | `leafpeek/host/item_icons.py:37`, `settings.yaml:67`, design section 2 (`docs/design.md:132`) |
| LeafPeek's own logs hold no pictures, chat or other players' names, but for an error's message | `docs/plugins.md:620` to `628` |
| Web app: no picture is sent, and nothing that is read but a report's details | `Notice.tsx:16` and `67`; the live notice said the same on 2026-12-24 |
| What a report's details hold | `official-web-app/shared/feedback.ts:38` |
| The site keeps the Discord identity, sign-ins with the internet address, and reports | `Notice.tsx:56` to `67` |
| Vercel and Supabase log requests; Supabase the account and username too | `Notice.tsx:94` to `99` |
| No e-mail address, password, advertising or statistics | `Notice.tsx:46` and `47` |
| The browser keeps settings, shops with sellers, sessions, and others in that browser can read them | `Notice.tsx:26` to `28` |
| The page's scripts reach no other site | `official-web-app/shared/policy.ts:15`; seen in the live site's answer on 2026-12-24 |
| The reader loads only its own files | `official-web-app/shared/reader-files.ts:32`, `tests/test_reader_page_in_browser.py:81` |
| The library's reader sends nothing | its one request is for its own file, `web/library/src/reader/worker.ts:162`; the share kit: `web/library/test/share/promises.test.ts:30` |
| An open page asks every few minutes whether the player is signed in | `official-web-app/app/(player)/follow-news.ts:8` |
| 5,386 items, 397 maps, 1,240 pieces of equipment, 218 scrolls | counted in `leafpeek/tables/` on 2026-12-24 |
| What does not read is missing, with a reason; an odd change waits for a later picture | `leafpeek/extend.py:113`, `docs/design.md:1206` |
| 1,701 of 2,493 shop rows, no wrong reading found | `docs/compatibility.md:220` |
| 545 pictures, 8,752 values, the same in the browser and on the desktop | the table in `docs/browser-reader.md`, "Browser and desktop compared" |
| About 20 MB for a first visit | `docs/browser-reader.md:24` |
| Limits of a browser's pictures; no Firefox or Safari | `docs/compatibility.md`, "Readers" and line 236 |
| A plugin that crashes is started again | `docs/plugins.md:559` |
| `leafpeek run` loads no extension | `docs/design.md:2858` |
| Whole pictures are about 5 MB | `docs/displays.md:545` |
| Neither package is published | `web/library/package.json:4` (`private`); npm and PyPI both answered 404 on 2026-12-24 |

## The examples

Each was cut out of `docs/for-developers.md` by a script and run, with a kept recording or a made picture in place of the game, writing only into a scratch folder.

| Example | What it gave |
|---|---|
| Python program, with a recording | the EXP, line by line |
| Plugin | "1 maps, now in Land of Wild Boar" |
| Page of one's own, built with Vite, in a Chromium without a window; a canvas stood in for the window | "Level 41" |
| Host in Python, and the display | `{'value': 41, 'age': None}`, and the plugins with the Debugger turned off by a message added for the trial |
| `host-process` from Node | "41 Land of Wild Boar", and the process ended by itself |

`npm pack -w @leafpeek/web` was run as a trial (`--dry-run`) in a copy.

## Checks

- The tests that read documents: 582 passed, 7 skipped.
- `check-rules leafpeek/`: no forbidden names. `tcw validate`: no errors.
- Links and anchors of all documents outside `docs/work/`: 225 looked up, none bad.

## What the plan or spec got wrong

- The spec had the README's ways to run LeafPeek changed only in words. The chart there showed the server alone, so a table took its place.

## Not checked, and left open

- The examples with the running game, and `examples/web_page.py`, which takes pictures of the screen.
- Installing the packed web library in a project of its own; the page was built against a copy of the library.
- `docs/compatibility.md` still says that the owner's check of the in-browser reader with the game is to come, so the new page says no more than that.
- The project's list of documents (`.tcw/tcw-config.yaml`) names none of the three new pages. Without an entry nobody is reminded to keep them true.
- The QA plan stands in the spec. It was not posted as a comment, since agents here post none.
- No record changed. No release note: nothing in LeafPeek itself changed.
