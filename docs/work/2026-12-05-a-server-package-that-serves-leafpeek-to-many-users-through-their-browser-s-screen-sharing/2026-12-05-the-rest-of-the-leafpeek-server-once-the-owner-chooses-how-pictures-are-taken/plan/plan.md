# Plan: the official web app, with the game read in the player's browser

Written on 2026-12-22 for the spec of the same day; it replaces the plan of 2026-12-20. **This item writes no code.** It is built by 22 children. Each has its own request, spec, plan,
review and qa, and names the exact files that it changes. Before a child is planned, the points that the spec's last section leaves to it are settled in its own spec.

## Step 1: the children and their blockers

**Item** says which existing item becomes the child: "part 4" is the folder `2026-12-20-server-part-4-…` inside this item's folder. The numbers of criteria are the spec's.

| | Child | Item | Criteria | Blocked by |
|---|---|---|---|---|
| 1 | The repair of `Finder.near` for browsers (commit ecf590b7) | new | its own test | none |
| 2 | Host and shipped plugins without threads or programs | new | 2 | none |
| 3 | The reader's files, with exact versions | new | 1 | 1 |
| 4 | The reader in a worker, and a small page for it | new | 7, 8, 29; 26 for the reader | 2, 3 |
| 5 | The site gives out the reader, and changes pages by itself | new | 24, in part | none |
| 6 | The share kit | new | 10, in part | none |
| 7 | "Share the game" on the site | part 4 | 3, 4, 6, 9; 5, 10, 24 in part | 4, 5, 6 |
| 8 | One way to keep data: the design alone | `2026-12-22-one-way-for-plugins-to-keep-data` | none: a reviewed design | none |
| 9 | Saving in the browser, one page at a time | new | 11, 12, 13; 14, 24 in part | 7, 8 |
| | **Stop: the owner plays with it, also on an ordinary laptop** (QA plan, steps 1 to 3) | | | |
| 10 | Data to a file and back; "Save this picture" (question 1) | new | 15, 30; 14 in part | 9 |
| 11 | Settings with the account (question 2) | new | 16; 5 for the settings' address | 9 |
| 12 | Limits on requests and connections | part 5 | 23; 19 for dead connections | none |
| 13 | Places and the line | new | 17, 18, 19, 20 | 9, 12 |
| 14 | The record of use | new | 21 | 13 |
| 15 | Deleting the account and the browser's data | part 8 | 22 | 10, 11, 14 |
| 16 | Privacy notice, licences, guide for operators | part 10 | 25 | 15 |
| | **The site can open to the public** (public server item) | | | |
| 17 | Our own OpenCV build | new | 1 and 25 again; numbers of its own | 3 |
| 18 | Values and records for plugins | new | its own spec | 9 |
| 19 | A player's own plugins in the closed frame | new | 27; 26 for the frame | 5, 18 |
| 20 | `browser-share`'s page on the share kit | part 7 | its own spec | 6 |
| 21 | The service worker | new | 28 | 3, 5 |
| 22 | The overlay beside the site | new | its own spec | 7; and see "Outside this item" |

**Done when** `tcw work show` on each child shows these blockers and no others, and `tcw validate` reports no error.

- **Blockers that fall away:** part 3, the browser's letters (done) and plugin-architecture part A on part 4; part 4 on parts 5 and 8; part 6b on part 7; parts 5, 6b, 7 and 9 on part 10.
- **Given to a child here, since the spec names none:** the server's question every 20 seconds whether the browser is still there goes to child 12, which counts connections. The
  pages' own policy (section 10) goes to child 7, and the policy of the reader's files to child 5.

## Step 2: the other items

| Item | What happens |
|---|---|
| Part 3 (launcher and pool), part 6b (sending less, browser) | dropped. 6b's note on the wait after a loading screen goes to part 6a, its limits on pushed pictures to the PNG item |
| Part 9 (kept pictures) | **stays until the owner has answered question 1.** With a yes it is dropped, and with a no it is designed anew after the opening |
| Two items on checks of a pushed PNG | joined into `2026-12-22-host-process-a-whole-picture-p-from-a`, low priority, moved up to the server epic; the other is closed |
| Public server item | loses its blocker part 9 and keeps part 10 (child 16). Gets measuring on the rented machine and the owner's tools, from parts 5 and 10 |
| The server's pages item | waits for children 7, 13 and 15, which meet it |

**Done when** each of these items shows its comment and its new blockers.

**Outside this item**
- **Plugin-architecture part C** (the overlay connects to the server) waits for child 22 in place of part 4. Child 22's spec says what is left of it.
- **Plugin-architecture part A** (the game's place in a browser's picture) should block child 22, though the spec does not name it: without it, everything drawn on the game is too low by
  the height of the window's title bar.

## Step 3: build them

- **At most two at a time,** in the order of the table. Without a blocker are 1, 2, 5, 6, 8 and 12. Before the stop, 1 to 9 come first; 12 may be built beside them.
- **Each is merged by itself,** after its review, a full test run on the Mac and on the Windows PC, and `tcw validate`. The site and `leafpeek run` work after each one.
- **Reviewed by the owner before merging:** 3 and 17 (dependencies), 6 (code that takes pictures), and any other child that adds a package or changes `leafpeek/platform/`.
- **Questions that hold a child back:** question 1 holds "Save this picture" in child 10 and the end of part 9. Question 2 holds child 11 as a whole. With the answer "nothing", child 11
  and criterion 16 fall away, and child 15 waits for 10 and 14 alone. Neither holds back 1 to 9.
- **After the stop** the owner's log answers whether the game's picture moves all the time (child 13) and how slow an ordinary laptop is. If it is too slow, the owner is asked
  whether child 17 moves up.

**Done when** every child is completed.

## Step 4: records and closing

| Record | Written by |
|---|---|
| Capabilities, new | `apps/reader-in-browser` 4; `official-web-app/share-screen` 7, with 10; `kept-between-visits` 9, with 10 and 11; `wait-for-a-place` 13; `self-host` 16; `own-plugins` 19 |
| Capabilities, changed | `official-web-app/plugin-pages` and `host/isolation` 7; `sign-in` 12; `profile` 15; `tools/browser-share` and `tools/browser-check` 20 |
| Terms | `browser-reader` 4; `place` 13; `operator` 16 |

Then the spec's criteria 1 to 30 are held against the children's qa rounds, and this item goes through review and qa.

## Every criterion has a child

- **Before the opening:** 1 (3), 2 (2), 3 (7), 4 (7), 5 (7, 11), 6 (7), 7 (4), 8 (4), 9 (7), 10 (6, 7), 11 to 13 (9), 14 (9, 10), 15 (10), 16 (11), 17 to 20 (13; 12 for a part of 19), 21 (14),
  22 (15), 23 (12), 24 (5, 7, 9), 25 (16), 26 (4), 29 (4), 30 (10).
- **After it:** 26 for the closed frame and 27 (19), 28 (21).
- **Children without a criterion of the spec:** 1, 8, 17, 18, 20 and 22. The spec names only 18, 20 and 22. For 1 its test counts, for 8 the review of its design, for 17 the numbers in its own spec.

## Documentation Sync

Each child changes these in the same change. "App" is `official-web-app/`.

| Document | Children |
|---|---|
| `docs/design.md` [Design-Decision] | 2, 3, 4, 6, 8, 17, 18; 16 looks at the whole |
| `docs/displays.md` [Public-Display-API] | 2, 4, 9, 10, 19, 20, 22 |
| `docs/plugins.md` [Public-Plugin-API] | 2, 9, 11, 18, 19 |
| `docs/compatibility.md` [Compatibility] | 4, 7, 20, 22 |
| `README.md` | 16 [Public-API], 20 [Public-CLI-API], 22 [Public-API]; 2 [Public-Engine-API] only if an exported name changes, and then `examples/` too |
| `CONTRIBUTING.md`, `AGENTS.md` | 3 (making the files), 6 (who reviews the kit), 17, 20 |
| Release note, `docs/release-notes/upcoming/` [User-Visible] | 4, 7, 9, 10, 11, 13, 15, 16, 18, 19, 20, 22; 17 if players notice it |
| App: `docs/design.md` | 5, 7, 9 to 16, 19, 21 |
| App: `README.md` and `.env.example` | 5, 7, 12, 13, 14, 16 |

Not touched: `docs/recordings.md`, `docs/game-data.md`, `docs/items.md`, `examples/web_page.py` (unless child 2 changes what it uses).

## Verification: what tests cannot check

- **On the owner's Windows PC with the real game:** criteria 4 and 6, and the QA plan on this item, steps 1 to 3 at the stop, 4 to 8 before the opening, 9 with child 19.
- **By hand, by whoever brings a new Pyodide or OpenCV:** the 1,305 kept pictures of criterion 1. Criterion 6 is repeated before each release.
- **Never by an agent on the owner's Mac:** a real share. Tests take pictures from files or a canvas.
