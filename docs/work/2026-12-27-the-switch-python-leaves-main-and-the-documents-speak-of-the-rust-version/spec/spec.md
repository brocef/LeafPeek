# The switch: spec

What becomes of each Python file, what takes the place of the tools and checks, and in which order Rust comes and Python goes.

**Decided on 27 December 2026, after the first review:** in three parts, each a merge of its own.

| Part | What happens | What a player sees |
|---|---|---|
| **A** | The Rust code comes to `main`, beside Python | Nothing |
| **B** | 0.4.0 is released, in Rust. Python stays on `main`, frozen | A program to download; the site with the reader in Rust |
| **C** | 0.4.1, some weeks later: Python is deleted from `main` | Nothing with 0.4. Whoever still runs 0.3 may no longer run `git pull` |

So a player switches once, with 0.4.0. An old folder with 0.3 goes on working all the while, as long as nobody runs `git pull` in it after part C.

## Capability changes

None for a player. The epic's `capabilities.yaml` names what the whole rewrite changes. Three records name Python files and are reworded with part C: `tools/browser-reader-files`, `tools/check-rules` and
`tools/writes-stay-in-own-tree`. (The last one was reworded before 0.4.0 already.)

## What was tried

On 27 December 2026, in a copy of `rust-next` (07c37286e) with every `.py` file deleted and a `python` and `python3` first on the PATH that only note who calls them, on the Mac:

| Tried | Result |
|---|---|
| Building all packages, tests included | Works |
| `cargo dev test`: 603 tests, and all 35 answer books | All passed, in 94 seconds. (With Python's files in place and later work joined, c340659d6: 678 tests, all passed) |
| The reader for web pages (`--features page`) | **Fails:** `rust/.cargo/config.toml` names `tools/wasm_archive.py` as the archiver for SQLite |
| Who called Python | One comparison: `leafpeek-dev host-books` starts the plugins by the `command: [python, main.py]` of their manifests. **It passes though none of them starts,** so it does not ask what it seems to ask |

Not tried: Windows.

## The biggest gaps

| | Gap | Closed before |
|---|---|---|
| 1 | **The browser's reader** can be built without Python now (`tools/build-reader.mjs`), and the site's own scripts call it for the reader in Rust. **Closed** on `rust-next-browser-node` | C |
| 2 | **The tests in a real browser are started by Python:** 11 files, about 1,800 lines. Their pages in `tests/reader_page/` are JavaScript already | C. **Before B** those of the player's files have to run against the reader in Rust. **They do** (`rust/books/tests-browser.md`): 55 tests on 27 December, and the overlay in Rust with a page has its own, `test_rust_overlay_in_browser.py`. **Closed** on `rust-next-browser-node`: `npm run test:browser` runs them all in Node (`tests/browser/`), without a package from outside |
| 3 | **No list accounts for the status bar and the NPC shop,** about 105 test functions. See "Tests without a counterpart" | C, since it needs Python to ask |
| 4 | **Nothing keeps a Rust test away from the player's files,** as `tests/conftest.py` does in Python | **B.** Done on `rust-next-last-gaps`, not joined yet |
| 5 | **`leafpeek-dev host-books` passes though none of its plugins starts** (above) | **B.** Done on `rust-next-last-gaps`, not joined yet |
| 6 | **0.3 opening a folder that 0.4 used** | Dropped. The owner decided on 28 December 2026 that no version has to open what a later one kept. |
| 7 | **`tools/learn_pictures.py` had no successor.** It is needed after a patch of the game that brings new items | **Done:** `cargo dev learn-pictures`, on `rust-next-last-tools`. Over all 91 recordings it writes the same files as Python's |

## Every group of Python files

740 files at the time of writing. "Goes" means: deleted in part C, and still under the tag `last-python`.

### `leafpeek/` (198 files)

The folder stays, for its data: letters, tables, `look.json`, manifests, `settings.yaml`, `reasons.yaml`, the pages of `browser-share` and `browser-check`, and the built web app. Rust reads them there while it is built. Moving them is a change of its own, later.

| Python | In its place | Fate |
|---|---|---|
| `builtin/` | `rust/reader/`; letters of gain messages and names in `rust/reader/src/names.rs`, `gain_messages/` | Goes |
| `engine/` | `rust/engine/`; `analysis.py`, `kept.py` in `rust/reader/`; `glyphs.py`, `spacing.py`, `colours.py`, `find.py` in `rust/picture/` | Goes |
| `tables/*.py` | `rust/reader/src/tables/`, `rust/engine/src/seen.rs` | Goes |
| `helpers/` | `rust/helpers/` | Goes |
| `frames/` | `rust/frames/` | Goes |
| `host/` | `rust/host/`; `web_page`, `quiet_server`, `page_link`, `item_icons` in `rust/server/`; `logs`, `now`, `readings_file` in `rust/telling/`; layout, `own_controls`, `hide`, `placing`, settings window in `rust/overlay/`; `showable`, `plain_view` in `rust/reader/` | Goes |
| `look/__init__.py`, `look/build.py` | `rust/look/`; `cargo dev look` | Goes |
| `platform/base.py`, `desktop.py`, `overlay.py` | `rust/system/` | Goes |
| `platform/mac/`, `platform/posix.py` | `rust/mac/` | Goes |
| `platform/win/` | `rust/windows/`. The overlay's part (`overlay`, `drawing`, `controls`, `stacking`, `_own_windows`) is on `rust-windows-canvas` and waits for its trial with real windows | Goes. That branch is joined before B |
| `plugins/` | `rust/debugger/`, `rust/market/`, `rust/quester/`, `rust/tracker/` | Goes |
| `plugin.py`, `ui_parts.py` | `rust/plugin/`, for our own plugins | **The owner decides** ("Other people's plugins in Python") |
| `extend.py` | `rust/reader/src/panels.rs` | Goes, and with it extensions in Python (the epic's decision 2) |
| `tools/`, `cli.py`, `__main__.py` | `rust/leafpeek/`; `tables`, `collect`, `label`, `build_templates`, `minimap_font`, `description_font` in `rust/dev/src/making/` | Goes |
| `devtools/development/` | `rust/leafpeek/src/development/` | Goes |
| `devtools/canvas_sample.py` | Nothing. It drew every shape with a system's canvas, to be compared by eye | Goes. Drawings are compared by the books `mac` and `windows` |
| `held.py`, `own_tree.py` | `rust/host/src/held.rs`, `rust/dev/src/making/repository.rs` | Goes |

`command: [python, main.py]` in the four manifests becomes `command: [leafpeek, plugin, <name>]` or is left out. `leafpeek` itself starts its own plugins without it (`own_plugins.rs`), so only the comparison above notices.

### `tools/`

See "Tools". `tools/reader-packages.json`, `reader-licences/` and `program-parts/` stay, less what is about Python, NumPy, OpenCV and PyYAML's code.

### `tests/` (390 files)

| Python | Fate |
|---|---|
| `test_*.py`, `plugins/*.py`, helpers without `test_` | Go. The lists `rust/books/tests-*.md` say what stands for each; Windows' list is on `rust-windows-canvas` |
| `test_answers*.py` | Go with the scripts that they test |
| `*_in_browser.py`, `test_rust_reader_after_a_fault.py`, `browser_reading/` | Go. They run under Node now (gap 2); `rust/books/tests-browser.md` says which test stands for each |
| `platform_contract/` | Replaced by `rust/mac/tests/live.rs`, `rust/windows/tests/own_window.rs`, and `own_overlay.rs` on the branch above |
| `fixtures/`, `data/`, `ui_parts/`, `web_cases/`, `overlay_link/`, `reader_page/`, `osms/` | Stay: the tests in Rust and TypeScript read them. What nobody reads any more goes in a later commit |

### The rest

| Python | Fate |
|---|---|
| `examples/*.py` (7) | Go, since they run an engine inside a Python program (decision 2). In their place: one small plugin, and a program that drives `leafpeek host-process`. The second is written in `docs/for-developers.md` already, in JavaScript |
| `conftest.py` at the top | Goes. A worktree's cargo builds that worktree |
| `rust/web/measure/*.py` (3) | Go. They compared Rust with Python in the browser. The numbers are in the epic. `book.mjs` beside them goes too: `tools/compare-reader.mjs` does more |
| `docs/work/**/*.py` (36) | **Stay, as records** of finished work that nothing runs |
| `guides/` | Holds no Python |

### Files that are not Python and name it

Found by the review and by a search after it. All change in part C, but for what "Part B" names.

| File | What changes |
|---|---|
| `.tcw/tcw-config.yaml` | The implement stage's prompt (`tools/test.py`, `.venv`); the triggers for the Python names, `examples/web_page.py` and `tools/readme_pictures.py` |
| `tasks/shop-hovers-browser-windows.yaml`, `shop-selected-row-browser.yaml` | Commands with `.venv` |
| `package.json`, `web/local-app/package.json` | Their descriptions; the script `build:reader`, which builds both workers |
| `web/library/src/reader/python.ts`, `web/library/reader/`, `web/local-app/reader/worker.config.ts` | The worker for the reader in Python goes |
| Comments under `web/` and `official-web-app/` | Most of about 50 files name a `.py` file as the other half: the Rust file in its place |
| `official-web-app/scripts/reader.ts`, `scripts/site/deploy.ts`, `shared/which-reader.ts`, `test/real-reader.ts` | They look for a Python and call `tools/build_reader.py`; the choice between two readers goes |
| `official-web-app/test/plain/feedback.test.ts`, `firewall.test.ts` | They **read** `.py` files (`status_bar.py`, `driven.py`, `base.py`, `glyphs.py`, `reading_status.py`, `build_reader.py`, `rust_reader.py`) and fail without them: the same facts from Rust |
| `official-web-app/README.md`, `reader/README.md`, `docs/design.md`, `docs/development.md`, `docs/official-site.md` | What is needed to build; "Going back to the reader in Python" |
| `docs/taxonomy/` (`app-connection`, `embedding-application`, `engine-embedding`), `docs/capabilities/apps/` (`connect`, `drive-host`), `host/isolation` | Their words on Python. **Part B,** since 0.4.0 changes what they promise |
| `.github/dependabot.yml` | Could watch the packages of Rust. Not part of the switch |

## Adding a case to a book

**Until part C** the books change only for a mend of 0.3: Python gets the mend, and its script writes the new case.

**After it they are closed, and a new case is a test in Rust.** Without Python a new line would be Rust's own answer under Python's name.

- **A change that is wanted** makes some cases differ. Each is named with its reason in the comparison's list, as `OTHERWISE` in `rust/dev/src/evenings.rs` does, and the new answer gets a test. A comparison without such a list gets one when it first needs it.
- **When most of a book is on such a list,** what still matters becomes tests, and the book is deleted.
- **Turned down:** that `leafpeek-dev` writes Rust's new answer into a book. One command would then accept a hundred changed answers.

## Tools

Since Python stays through 0.4.0, its tools go on doing their work until part C. **None of the new ones holds up 0.4.0.**

| Tool | What becomes of it | By |
|---|---|---|
| `test.py` | `cargo dev test` | Done |
| `leafpeek.look.build` | `cargo dev look`, with `--check` | Done |
| `build_program.py` | **Written:** `node tools/build-program.mjs`, the same files in the zip. The zip itself is packed by Node, which makes it a little larger. Tried on the Mac; Windows is still to be tried | C |
| `build_reader.py`, `rust_reader.py` | **Written:** `node tools/build-reader.mjs`, the same bytes. Node has checksums and regular expressions built in, and the site's scripts can call it without building `leafpeek-dev` first. Licences, and the search for this computer's names, are in `tools/program-parts.mjs`, for the successor of `build_program.py` too. The site's scripts call it for the reader in Rust | C |
| `wasm_archive.py` | **Written:** `tools/wasm-archive.mjs`, which `rust/.cargo/config.toml` names already | C |
| `reader_page.py` | **Written:** `node tools/reader-page.mjs`, with the reader in Rust. The browser tests use its server | C |
| `browser_reading/` | **Written:** `tools/browser.mjs` finds and starts a Chromium, and `tests/browser/page.mjs` waits for a page's answers. No package from outside. `reading.py`, `page.html` and `worker.js` there only served the comparison of two Pythons and go | C |
| `check_share_page.py` | What it asks of a page goes to those browser tests. **Still open:** `tests/browser/share-page.test.mjs` has what `test_share_page_in_browser.py` asks, not more | C |
| `compare_reader.py` | **Written:** `node tools/compare-reader.mjs`. It asks the program for web pages for every picture and case of the books, in Node, whose V8 is Chrome's. A browser is not needed for it: there are no two versions of OpenCV any more | C |
| `readme_pictures.py`, `readme_game.py` | **Written:** `cargo dev readme-pictures`. It is no Node script, since the overlay is drawn by the same program. The browser is started by `tools/browser.mjs`. It gives no picture of the game out unless every listed box lies in it and is full black. The five pictures of the overlay are pixel for pixel Python's; those of the web page differ in the version number, in times ("4 s ago"), and in the rates per hour, for which Python let the real clock run on after the hunt | C |
| `learn_pictures.py` | **Written:** `cargo dev learn-pictures`, held to Python's answers by the book `cutting.jsonl.gz` | C |
| `cut_pointer_hand.py` | **Written:** `cargo dev cut-pointer-hand`, held by the same book | C |
| `rust_faults.py` | **Written:** `cargo dev faults`. It finds the same places in every package, about 25,000. New: `--tests <package>` asks a package's own tests in place of the books, for the time when a book has been deleted | C |
| `count_hovers.py` | **Not needed for a single report,** which since 2026-12-26 says itself why there was no check. Nothing else counts the reasons over a whole folder of pictures, so of these tools it is missed first: then a command of `cargo dev`, and until then the tag. `docs/recordings.md` names it | C |
| `count_remembered.py` | **Not needed any more.** It answered one question of a finished work item: how many covered rows the page still shows | C |
| `read_equipment_numbers.py` | **Not needed any more.** It measured a reader before the reader was accepted; the books hold what it reads now | C |
| `unicode_tables.py` | **Not needed any more.** It copied Python's knowledge of letters into `rust/python/src/unicode.rs`, which from then on is a source file like any other | C |
| `build_letters.py` | **Not needed any more.** The letters are drawn and stored; new ones come from pictures of the game, by `cargo dev minimap-font` and `description-font` | C |
| `measure_browser_descriptions.py`, `measure_browser_gains.py`, `measure_browser_player_shops.py`, `measure_tolerant_reading.py`, `measure_shop_bar.py`, `measure_cash_shop.py` | **Not needed any more.** Each measured how well one new reader reads, to choose its limits. The limits are chosen, and the books hold the answers | C |
| `measure_picture_rate.py` | **Not needed any more.** What it found is in `docs/displays.md`, and the page now says how many pictures are read each second | C |
| `measure_reasons.py` | **Not needed any more.** It compared Python's speed with an earlier commit of Python; `leafpeek-dev time` times the reader in Rust | C |
| `measure_silences.py` | **Not needed any more.** It served to choose after how long a player counts as away, which is chosen | C |
| `measure_breakaway.py` | **Not needed any more.** It looked into how Windows ends a plugin's programs; `docs/plugins.md` and the design say what came of it | C |
| `investigate/` | **Not needed any more.** `docs/findings-m0.md` has the results | C |
| `answers*.py`, `answer_*.py`, `answers_overlay_parts/` | Go, under the tag | |

**A patch of the game between B and C** that brings new items: `tools/learn_pictures.py` and `cargo dev learn-pictures` both work, and both versions read the table that they write.

**`cargo dev`**, in `rust/`, runs `leafpeek-dev`, built with the profile `books` in a build folder of its own, so that the tests' build never replaces a running program, which Windows refuses. `cargo dev test` runs the test programs side by side with the books, then alone the tests with `timing_` in
their names. It was shown to fail for a failing test, a changed book, a book that is not listed and a failing timing test.

## Checks without Python

All are tests in `rust/dev/tests/repository/`, run by `cargo test` and `cargo dev test`. Each also has to find a planted fault, but for the two marked with *.

**Written:** `check-rules rust/`; `unsafe` only in `mac`, `windows` and the two files that a web page calls *; no tracked `.untracked.png`; every value of a reader sorted into own and withheld; the site's app apart from the library and `rust/`;
no fixed wait in a test (three usual forms); the built web app, the worker and the look's files as their sources are now; readable texts on the overlay; `panels.json`, colours and npm files; one version everywhere (only without `-dev`); every table names its source *.

**Not written, or only in part:**

| Rule | State |
|---|---|
| Windows' window-changing calls only in one place | On `rust-windows-canvas` (`own_only.rs`) |
| System calls only in `mac` and `windows` | **Half:** `unsafe` is asked. `cfg(windows)` outside them stands in several files, some rightly. Each needs a look before there is a list |
| Only the files named in `approved.toml` use the network, tests too | Written, as part of `check-rules`. Python also stopped a test at the connection itself |
| No test writes into the home folder or the data folder | **Written on `rust-next-last-gaps`** (gap 4). Not covered: `std::fs` in a test itself under plain `cargo test`, or on Windows with a path that is not asked from the home folder; tests built with `--release` |
| Every capture that the repository names has a category | Goes: it needs the owner's data folder |

## Tests without a counterpart

The lists together leave these open. The first table is closed before part C, the second before part B. Tests of Python's own surface (its kit, its guards, its tools) are left out.

**Whole files on no list.** That a list is missing does not say that the behaviour is.

| Files | What is known |
|---|---|
| `test_status_bar.py`, `test_shop.py`, `test_shop_capital_i.py`, `test_shop_in_stock_rows.py`, `test_shop_selected_row.py`, `test_shop_recording.py`, `test_status_bar_recordings.py`, `test_sizes_recording.py`, `test_browser_names.py`, `test_browser_gains.py`, `test_browser_recordings.py`, `test_windows_fonts.py` | **Tried on 27 December:** the 2,999 different pictures that these tests, and five other files of this table, draw and hand to the readers as a whole were read by both. **Rust answers every one as Python does.** (One differed at first: the test had put another item table in place, and Python without the test answers as Rust.) Left out: tests of recordings, and those that call a part of a reader alone. **Before part C,** since it needs Python: write their list, and keep a small choice of these pictures as a book. The full trial is done once more on the commit that gets the tag, and its count written here |
| `test_glyphs.py`, `test_find.py`, `test_halved_pieces.py`, `test_panel_search_speed.py`, `test_colours.py` (67) | Steps inside the reader. Rust has tests and cases of its own for each (`functions.jsonl`, `rust/picture/`) |
| `test_web_panel.py`, `test_overview_parts.py`, `test_groups.py`, `test_handed.py` (50), `test_needed.py`, `test_start_set.py` (49), `test_ports.py`, `test_settings_window_tools.py`, `test_hidden_drawings.py` | The books `ground`, `engine`, `commands`, `host-plugins` and `host-loop` have such cases; not compared test by test |
| `test_check_strip.py` (23) | `tools/answers_engine_runs.py` plays its strips; not on a list |
| `test_overview_in_browser.py`, `test_opened_row_in_browser.py`, `test_share_page_in_browser.py`, `test_overlay_page_in_browser.py`, `test_store_in_browser.py`, `test_hold_in_browser.py`, `test_deleting_in_browser.py` (23) | They try pages, not Python: gap 2 |

**Named as open by the lists, and a player could meet them.** Those of the server and of `host-process` and plugins are written or found on `rust-next-last-gaps`; Windows' and the limits of time are open:

| What | Where |
|---|---|
| Two LeafPeeks that store one icon at the same time; an icon's file that another program holds | tests-server.md |
| An overlay whose port fails leaves the page that is there as it was | tests-server.md |
| A plugin that could not be started whole is ended with its programs | tests-host-plugins.md |
| A plugin whose folder cannot be opened is left out, and the log says why | tests-host-plugins.md |
| The time zone that `host-process` is given for a player, and one that is not known | tests-host-plugins.md |
| Windows: the overlay finds the game's window class exactly; its walk past windows that go away; `WM_QUIT` is put back; the words for a Windows that is too old; 31 in all | tests-windows.md, on its branch |
| Limits of time: about 30 Python tests, 2 in Rust | Measured once for each part and never asked again. Proposed: `timing_` tests for one whole picture, one step of the host, and the overlay's layout. May wait until C |

## The order of the steps

**Owner** marks what waits for the owner's own yes or hand. "Agent" is whoever `main` gives it to; "PC" is the Windows session.

### Part A: Rust joins `main`, beside Python

| | Step | Who | Its check | Way back |
|---|---|---|---|---|
| A1 | **The site keeps the reader in Python:** `"python"` in `official-web-app/shared/which-reader.ts`. `rust-next` has `"rust"` there, so any deployment from `main` would switch the players | Agent | The site's `npm test` and `test:full` with that word | |
| A2 | **A person reads `rust/server/src/page_link.rs` and `page_link/`,** the overlay's connection with a page. The review of 27 December names ten places | **Owner** | Their word, in the epic | |
| A3 | **The packages:** `rust/approved.toml` names each with its reason. The owner approved them by name; what they bring is listed under them | Agent; **Owner** for one that is new | `check-rules rust/` | |
| A4 | **All tests** on the commit to be merged: `tools/test.py`, `cargo dev test`, `npm test`, `check-rules` for `leafpeek/` and `rust/`, `tcw validate`. The site's tests on the Mac | Agent, PC | Both reports | |
| A5 | **A fresh review** of what lies outside `rust/`. The parts inside had theirs | Agent | Its report | |
| A6 | **Merge into `main`** and push | Agent; the owner is told | A clone of v0.3.0 pulls, and `leafpeek --version` and a replayed recording answer as before | `git revert -m 1`. To join again, that revert is reverted first |

**What a clone that pulls notices: nothing in play.** Of `leafpeek/` `check-rules` changes, which now reads Rust too and one file that records what the web app was built from, and the built web app: what is typed into a field stays when something above it comes or goes. The one pull fetches about 50 MB, and `rust/` takes 64 MB on the disk (measured on 27 December).

**Neither the share kit nor `leafpeek/host/page_link.py` changes,** so those two rules of the project ask for nothing else.

### Part B: 0.4.0

| | Step | Who | Its check | Way back |
|---|---|---|---|---|
| B1 | **Join `rust-windows-canvas`,** the overlay's drawing on Windows. **Join `rust-next-last-gaps`,** which closes the gaps 4, 5 and 6 and the tests that a player would feel, but for those of Windows | Agent, PC | `cargo dev test` on both; each new check finds a planted fault | |
| B2 | (Dropped: The owner decided on 28 December 2026 that no version has to open what a later one kept.) | | | |
| B3 | **The trial:** programs of `-dev` on a draft of the release, downloaded with a browser, tried with a copy of the data, then with the real one after a backup | **Owner**, on both systems | The QA plan of the item "Build and give out" | Start 0.3 again |
| B4 | **Two decisions:** signing, and plugins in Python. And the list of wanted differences (the epic's `wanted-differences.md`) is shown to the owner | **Owner** | All three stand in the epic | |
| B5 | **On a branch:** version 0.4.0 in `rust/Cargo.toml`; its notes; the README; `rust-next-switch-docs-b`; the site's words on starting and updating the overlay (`overlay-words.ts`); `"rust"` in `which-reader.ts`; the owner's lines for AGENTS.md and CLAUDE.md. `tests/test_version.py` asks the README no longer, since Python stays at 0.3.0 | Agent; **Owner** for the two files | All tests on both computers, the site's too, and a fresh review | Nothing is public yet |
| B6 | **Merge into `main`, and build** both programs from that commit (`tools/build_program.py`) | Agent, PC | The files, with `SHA256SUMS.txt`, on the draft; a download runs on a computer without Python, Rust and Git | `git revert -m 1`; Python and Rust both stay |
| B7 | **The tag and the release:** `git tag -a v0.4.0 -m "LeafPeek 0.4.0" <commit>`, `git push origin v0.4.0`, then publish the draft | **Owner** says yes | The links of the README work | **A published download cannot be called back.** A bad one is taken off the page, 0.3.0 is marked as the latest again, and 0.4.1 mends it. The tag is never moved |
| B8 | **The site, on the same day as B7,** right after the release: its words name the download, and the release notes speak of the site as already changed. It takes all that `main` holds: look first what else would go online | **Owner** says yes | A picture is read in a browser that has data from before, and nothing of it is lost | The two ways below |
| B9 | **Friends are told:** 0.4.0 is out, and what `git pull` will do after 0.4.1 | **Owner** | | |

Between B6 and B7 the README names a download that is not public yet. So both happen on one day, B8 right after them, and the trial of B3 comes before.

**The site's two ways back,** both in `official-web-app/docs/official-site.md` and both kept until part C:

1. **At once:** the line with `vercel rollback` that the deployment printed. It holds back every other mend of the site too.
2. **To stay on the reader in Python and go on with the site:** `"python"` in `which-reader.ts`, a commit on `main`, and a new deployment.

What a browser kept stays readable by both, as long as `KEPT_FORMAT` is the same (1 in both). **No version before part C raises it.**

### Part C: 0.4.1, Python goes

**It begins when all of this is true:**

- 0.4.0 has been out for four weeks, and for the last two nobody met a fault that loses records or keeps LeafPeek from starting.
- The owner has played with it on both systems, and the site has not gone back to the reader in Python.
- The friends who still run 0.3 are known, and were told what comes.
- The owner says yes.

| | Step | Who | Its check | Way back |
|---|---|---|---|---|
| C1 | **Close the gaps 1, 2, 3 and 7,** and the lists of tests. Repeat what only Python can answer: the 2,999 pictures, and step B2 | Agent, PC | A copy without any `.py` builds and tests everything, the web page's reader too, on both computers, and nobody calls Python | |
| C2 | **Write down what Python needs:** for each computer a file with every package and its exact version and checksum (NumPy, OpenCV, PyYAML, PyObjC and pytest are not pinned today), the version of Python and of the system. The packages' own files, and the browser's 20 MB, are kept outside the repository on both | Agent, PC | A new environment made from them alone passes `tools/test.py` and `tools/answers.py check` | |
| C3 | **Tag that commit `last-python`** and push the tag by name | **Owner** says yes | A fresh clone of the tag passes the same | The tag stays, whatever comes |
| C4 | **On a branch,** in commits of their own: the `.py` files, `pyproject.toml` and what only they read; the files of the table "that are not Python and name it"; the manifests' `command`; the exception for Python in `apart.rs`; the new command's name in `rust/look/src/source.rs` and `docs/look.md`, then `cargo dev look` (the book `overlay` holds the old words: listed as wanted) | Agent | `git ls-files '*.py'` shows only `docs/work/`, and the kit if it stays; `cargo dev test`, `npm run build:app`, `npm test`, **and the site's `npm test` and `test:full`** | |
| C5 | **The documents:** `rust-next-switch-docs-c`, and the lines about Python out of AGENTS.md and CLAUDE.md | Agent; **Owner** for the two files | No document outside `docs/work/`, the findings, the release notes and the review history names a `.py` file, `pytest` or `.venv`, but for links to the tag | |
| C6 | **All tests on both computers, and a fresh review** | Agent, PC | Both reports | |
| C7 | **Merge, tag v0.4.1, release, site,** as B6 to B8 | **Owner** says yes to release and site | As there | `git revert -m 1` brings back Python alone, since Rust came with another merge. The site: `vercel rollback` only |

### What `git pull` does to somebody who still runs 0.3

- **Until C7:** nothing bad. It brings the frozen 0.3, with its mends.
- **After C7:** the program is gone from their folder. `leafpeek` stops with `ModuleNotFoundError`, and `pip install` finds nothing to install. **The way out:** `git checkout v0.3.0` in that folder, then the `pip install` line again if it still does not start. Settings, sessions and prices lie in another folder and are not touched.
- **To stay on 0.3 on purpose:** `git fetch --tags` and `git checkout v0.3.0` once. From then on `git pull` changes nothing and says that one is on no branch.
- **Turned down:** a small `leafpeek/cli.py` that stays behind and explains it. It would be the one Python program left, for the few who read none of the words below.

**The words that say it beforehand,** in 0.4.0's release notes, near the top, and in the README under "If you come from 0.3". They name no version, since a mend may take the number 0.4.1 first:

> **Your old folder with LeafPeek 0.3 goes on working. Do not run `git pull` in it any more.** In some weeks the old LeafPeek leaves the repository, and `git pull` would then remove it from your folder too. To keep it as it is, run these two lines there once:
>
> ```sh
> git fetch --tags
> git checkout v0.3.0
> ```
>
> If LeafPeek is already gone from that folder, the same two lines bring it back. Your settings, sessions and prices are in another folder and stay.

The words need no change if there is a v0.3.1, but for the number.

## A mend of 0.3

**Only for a fault that loses or falsifies records, or a change of the game that stops LeafPeek** (the epic, "Python is frozen"). Each goes into Rust as well, with its case in the book.

| When | Where it is made | How it reaches a player |
|---|---|---|
| **Until B** | On `main`; Python and Rust in one change | As always: v0.3.1, `git pull` and the `pip install` line. The site by a deployment, with the reader in Python |
| **B to C** | On `main`, in both | A player of 0.4 gets 0.4.1, and the switch's part C becomes 0.4.2. One who stays on 0.3 gets the tag v0.3.1: `git fetch --tags`, `git checkout v0.3.1`. Its release is not marked as the latest (`--latest=false`), or the page would offer 0.3 to everybody |
| **After C** | On a branch from `last-python`, or from the last v0.3 tag. Only if the owner knows somebody who cannot use 0.4 | The same two lines, with the new number |

The owner tells the friends each time; the release page alone reaches nobody who does not look.

## Other people's plugins in Python

**What is lost, and when:** with the step from 0.3 to 0.4.0, not with 0.4.1.

- **A plugin that somebody wrote in Python with our kit** (`from leafpeek.plugin import …`) **stops working in 0.4.** The kit was a part of LeafPeek's Python program, and that is not there any more. LeafPeek tries it five times, turns it off, and the plugin's log says `No module named 'leafpeek'`.
- **What it had saved stays** in its folder. In 0.3 it goes on working.
- **A plugin that speaks the protocol itself,** in any language, goes on. One in Python then needs a Python of the player's own.
- **A program that uses LeafPeek as a Python package,** and a reader added in Python, have no successor.

**A bridge that costs nothing,** for whoever keeps the old folder: in the plugin's `plugin.yaml`, the full path of that folder's Python in place of the word `python` (`command: [/Users/me/LeafPeek/.venv/bin/python, main.py]`). The kit is then found there. Not tried yet; B1 tries it, and the notes name it only if it works.

**The question for the owner:** may plugins that use our Python kit stop with 0.4.0?

**Recommended: yes,** with the bridge and plain words in the notes, and without a new kit. Ask the friends once whether anybody has such a plugin. If somebody does, `plugin.py`, `ui_parts.py` and the little that they need stay as a small kit of their own, made before part C deletes them. If nobody does, they go.

## Proposed lines for AGENTS.md and CLAUDE.md

Both files are the owner's, and hold the same text. Everything that is not named here stays. **Part B** adds the lines about Rust and says that `leafpeek/*.py` is version 0.3, frozen; the lines about Python stay beside them, since its tools and browser tests are still used. **Part C** takes out what is listed under "Gone", and the README's pictures get their new tool.

- **First paragraph:** "LeafPeek is an open-source framework, written in Rust, for building read-only analysis tools for MapleStory Classic World."
- **Pictures with names:** in place of "A test that uses one gets it through `untracked_picture` …": "A test that uses one says that it was left out where the picture is absent."
- **The overlay's connection:** `rust/server/src/page_link.rs` and `rust/server/src/page_link/` in place of `leafpeek/host/page_link.py`.
- **The README's pictures:** `cargo dev readme-pictures` in place of `tools/readme_pictures.py`, also in `docs/screenshots/README.md`, whose list `SCENES` is then in `rust/dev/src/making/readme/scenes.rs`.
- **The look:** "After editing it, run `cargo dev look` in `rust/`."
- **"Development" becomes:**

```markdown
- Run every cargo command in `rust/`: only there do the compiler's version and the options count. Run `cargo dev test` after every change, `cargo dev test <package>` as the quicker check. Never start more than
  two full runs at once.
- Before each commit: `cargo fmt --all --check` and `cargo clippy --workspace --all-targets`. After a change to what runs in a browser also `cargo build -p leafpeek-web --target wasm32-unknown-unknown`.
- `unwrap`, `expect`, `panic` and `[]` that can fail are errors in LeafPeek's code. `unsafe` is only for `rust/mac` and `rust/windows`, where each use says why it is sound.
- Clock, time zone, disk and network are handed in, never asked for in the middle.
- Never add a fixed wait to a test: wait for a channel, a condition or a program's end (`rust/dev/tests/repository/waits.rs` looks for it). Mark a test of a time with `timing_` in its name.
- A test writes only into a folder of its own below the system's temporary folder, and never opens LeafPeek's data folder (LeafPeek's own code refuses it in a test, and `cargo dev test` more; CONTRIBUTING.md, "Rules for tests", says what is not covered). It reaches no other computer; a test that opens a port of this one is named in `rust/approved.toml`.
- The books in `rust/books/` say what version 0.3 answered. Never change a line of one. A new case is a test in Rust; a wanted change is named in the comparison with its reason (CONTRIBUTING.md, "Answer books").
- A package from outside needs the owner's approval before it goes into `rust/Cargo.toml` and `rust/approved.toml`.
- Tests that need the running game, and the project owner at the computer, are left out unless asked for (CONTRIBUTING.md, "Live tests"). Only run them when the project owner says the game is open.
```

- **Gone from "Development", with part C:** the lines about `.venv`, `tools/test.py`, worktrees and `conftest.py`, the main tree's Python, the tests' temporary folder on Windows and `CTRL_C_EVENT`, `tests/conftest.py`'s guards (two),
  `tests/test_reader_in_browser.py`, and `check-rules leafpeek/`.
- **`leafpeek/host/web/app/`:** "a test of `leafpeek-dev` fails until then" in place of `tests/test_built_app.py`. **The site's app:** `rust/` joins the list of folders that may not name it.
- **Development mode:** `LEAFPEEK_DEVELOPMENT=1 cargo run --release -p leafpeek -- run --overlay`.

## The documents

The branch `rust-next-switch-docs` is split in two, neither joined yet. The second stands on the first and ends with the same texts as the undivided branch. **The rule:** what is true of 0.4.0 belongs to B; what is only true once the Python files are gone, or names a tool that does not exist yet, belongs to C.

| Document | `rust-next-switch-docs-b` | `rust-next-switch-docs-c` |
|---|---|---|
| CONTRIBUTING.md | Setting up, tests, answer books and versions in Rust, and a short part on the Python that stays | That part goes; the books are closed |
| docs/design.md | Sections 1, 2, 4, 5 and 14.4, and file names everywhere | Section 15 (the repository's folders, packages from outside, the browser), and the line that Python was there |
| docs/recordings.md, docs/items.md, docs/game-data.md | The commands of the program and of `cargo dev` | `cargo dev learn-pictures`, and where a Python test or tool is named |
| docs/look.md, docs/displays.md, docs/plugins.md | All of it | |
| docs/compatibility.md | What a link to a Python test is worth | Those links lead to the tag |
| docs/screenshots/README.md | | `npm run pictures` |

**Still to write:**

- **For B:** README.md and the notes (with "Build and give out"); docs/design.md 12.2, 12.3, 12.6 and 13, docs/plugins.md and docs/for-developers.md, which wait for the decision on plugins; docs/browser-reader.md and docs/privacy.md for the reader in Rust. The branch put Rust file names into some sentences of 12 and 13 that
  still speak of Python, such as "The Python kit (`rust/plugin/src/lib.rs`)": they are written anew with these.
- **For C:** the commands of `build-reader` in docs/browser-reader.md and docs/displays.md ("in a page of your own").

## Acceptance criteria

**Before 0.4.0 (part B):**

1. `main` holds both versions, and a clone of 0.3 that pulls it plays as before.
2. The gaps 4, 5 and 6 are closed, and every row of "Named as open by the lists" has a test or a reason.
3. The release notes and the README tell a player of 0.3 what `git pull` will do, and what happens to plugins in Python.
4. The site was built and tried once with each of the two readers from the commit that goes online.

**Before 0.4.1 (part C):**

5. Every group of Python files has its fate above, and no tool that is still used needs Python.
6. `cargo dev test` passes on the Mac and on Windows in a copy without any `.py` file, the reader for web pages is built there on the Mac, and nobody calls Python.
7. Each check in "Checks without Python" is written, or its row says why it goes. Every Python test function is on a list in `rust/books/`.
8. The tag `last-python` can be set up from its own lists and passes its tests.
9. The site's `npm test` and `test:full` pass without a `.py` file, and the documents pass the check of C5.

## Added 31 December 2026: how it went otherwise than above

Written after the work, from the comments, the merges and the repository.

- **Part C came at once, not after four weeks.** The owner said on 28 December that nobody uses LeafPeek yet, and on 29 December yes to Python's removal and to the tag. It was merged on 30 December (d94293e47), together with other work.
- **There is no 0.4.1.** Step C7's tag, release and site were not done with this merge. They belong to the next release, which the owner decides.
- **Plugins in Python:** there are none of friends, so the kit went without a successor in Python.
- **The words on `git pull`** that the README and the notes of 0.4.0 were to carry went into neither. Since 31 December `docs/for-developers.md`, "Getting it", says what a pull does to a clone with 0.3, and the way back.
- **Criterion 2** asks for gap 6, which was dropped (see the table of gaps).
- **More records changed** than the three named under "Capability changes": four more spoke of Python, and two terms of the taxonomy. `capabilities.yaml` has them all.

**What the usual headings of a spec would hold.** Problem and goals: the head of this page and "The biggest gaps". Non-goals: moving the folder `leafpeek/`, a new kit for Python, changing a book. Risks: what only Python could answer is gone from `main` (the tag and the kept packages are the way to ask again); and fewer protections in the
tests on Windows, listed in `resources/lines-for-agents-md.md`.
