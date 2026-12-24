# Implement round 3: where each part runs

Branch `show-docs`, with `main` merged in at `4e23a7a8`.

## Every place that was changed

| Place | What |
|---|---|
| `README.md`, "Where each part runs" | A table of the three ways with the engine, plugins, web page, saved data, pictures and overlay, and a drawing of the way in which the browser reads |
| `docs/displays.md`, its beginning | The three places where the core and the plugins can run, as a list, and links to the README's table and to the developers' page |
| `docs/design.md`, 1.1 "Parts" | The engine and the host can also be in the player's browser; the host also on a server |
| `docs/design.md`, 12.5, after "Three ways of deploying" | A new paragraph, "A fourth way since then". The decisions of 2026-12-03 and 2026-12-15 stay word for word |
| `official-web-app/README.md`, its beginning | A game can be shared on the official site too, not only with `npm run dev`. The name of the section it points to is right now |

Round 1 had already taken away "None is available yet" and "it is not open yet", and moved the drawing of the server way to `docs/for-developers.md`, where it stands for that way alone.

## The check: what of the overlay works beside a page that reads in the browser

**Nothing, today.** `leafpeek overlay` takes views on its standard input alone (`leafpeek/tools/overlay.py:104`), which no web page can reach. `docs/compatibility.md:243` says "Not supported", and so does the gap in the record `apps/reader-in-browser`.
With a server it works when the developer connects the two (`docs/displays.md`, "The overlay for a host somewhere else").

## Claims, and where each is shown

| Claim | Where |
|---|---|
| The engine, host and plugins run in a worker of the page | `web/library/src/reader/reader.ts:92`, `docs/design.md`, "A host without threads or programs" |
| Saved data lie in the browser | `docs/displays.md:473`; for the official web app `Notice.tsx:26` |
| The official web app works this way, by the owner's decision of 2026-12-22 | `official-web-app/docs/design.md:69` |
| The site gives out the reader's files | `official-web-app/docs/official-site.md:11` |
| The site keeps the account and reports | `Notice.tsx:56` to `67` |

## Searched

"web server", "browser tab", "not open yet", "none is available", "must run" and "runs where", in all documents outside `docs/work/` and the release notes. What is left is right: the server way in `docs/for-developers.md`, and the old decisions in the design.
There is no `docs/web-app.md`.

## Checks

- The tests that read documents, with those of the pictures: 585 passed, 7 skipped (they need Windows). `tcw validate`: no errors. 231 links and anchors, none bad.

## Not checked

- How GitHub draws the new chart. No program for that is at hand here.
