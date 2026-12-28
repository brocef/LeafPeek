# The switch: spec

What becomes of each Python file, what takes the place of the tools and checks, and in which order the switch goes. Nothing is deleted by this item's preparation.

## Capability changes

None for a player. The epic's `capabilities.yaml` names what the whole rewrite changes. Three records name Python files and are reworded with the switch: `tools/browser-reader-files`, `tools/check-rules` and
`tools/writes-stay-in-own-tree`.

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

1. **The browser's reader cannot be built without Python:** `wasm_archive.py`, `build_reader.py` and `rust_reader.py`. The site's own scripts call `build_reader.py` too (`official-web-app/scripts/reader.ts`, `scripts/site/deploy.ts`).
2. **The tests in a real browser are in Python:** 11 files with about 1,800 lines, among them those of the player's files in the browser (`test_store_in_browser.py`, `test_hold_in_browser.py`). Their pages, in `tests/reader_page/`, are
   JavaScript already. Only what starts the browser and asks the pages is Python (`tools/browser_reading/chromium.py`).
3. **No list accounts for the status bar and the NPC shop,** the two readers of the trial: about 105 test functions. Their made pictures are read alike (2,999 of 2,999), but nothing asks that again. See "Tests without a counterpart".
4. **Nothing keeps a Rust test away from the player's files,** as `tests/conftest.py` does in Python. The network is half guarded: `check-rules` fails on any file, tests too, that uses it and is not named in `approved.toml`.
5. **The scripts that wrote the books are not under the tag v0.3.0.** They came later. So the switch needs a tag of its own, `last-python`, on the last commit that has both.
6. **`tools/learn_pictures.py` has no successor,** and is needed after a patch of the game that brings new items.

## Every group of Python files

740 files at the time of writing. "Goes" means: deleted at the switch, and still under the tag `last-python`.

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
| `platform/win/` | `rust/windows/`. The overlay's part (`overlay`, `drawing`, `controls`, `stacking`, `_own_windows`) is on `rust-windows-canvas` and waits for its trial with real windows | **Needed until** that is joined |
| `plugins/` | `rust/debugger/`, `rust/market/`, `rust/quester/`, `rust/tracker/` | Goes |
| `plugin.py`, `ui_parts.py` | `rust/plugin/`, for our own plugins | **The owner decides** (the epic's decision 2): stays as a small kit for plugins that others write in Python, or goes |
| `extend.py` | `rust/reader/src/panels.rs` | Goes, and with it extensions in Python (decision 2) |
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
| `*_in_browser.py`, `test_rust_reader_after_a_fault.py`, `browser_reading/` | **Needed until** they run under Node (gap 2) |
| `platform_contract/` | Replaced by `rust/mac/tests/live.rs`, `rust/windows/tests/own_window.rs`, and `own_overlay.rs` on the branch above |
| `fixtures/`, `data/`, `ui_parts/`, `web_cases/`, `overlay_link/`, `reader_page/`, `osms/` | Stay: the tests in Rust and TypeScript read them. What nobody reads any more goes in a later commit |

### The rest

| Python | Fate |
|---|---|
| `examples/*.py` (7) | Go, since they run an engine inside a Python program (decision 2). In their place: one small plugin, and a program that drives `leafpeek host-process`. The second is written in `docs/for-developers.md` already, in JavaScript |
| `conftest.py` at the top | Goes. A worktree's cargo builds that worktree |
| `rust/web/measure/*.py` (3) | Go. They compared Rust with Python in the browser. The numbers are in the epic |
| `docs/work/**/*.py` (36) | **Stay, as records** of finished work that nothing runs. Criterion 1 of the epic has to say so |
| `guides/` | Holds no Python |

## Adding a case to a book

**The books are closed, and a new case is a test in Rust.** Without Python nobody can say what Python would have answered, so a new line in a book would be Rust's own answer under Python's name.

- **A change that is wanted** makes some cases differ. Each is named with its reason in the comparison's list, as `OTHERWISE` in `rust/dev/src/evenings.rs` does today, and the new answer gets a test. A list in the code is
  reviewed with the change. A packed book that was rewritten cannot be read in a review.
- **Not every comparison has such a list yet.** It is added where the first wanted change needs it.
- **When most of a book is on such a list,** what still matters becomes tests, and the book is deleted.
- **A book can still be made again** for a mend of 0.3 itself, from the tag `last-python`.
- **Turned down:** that `leafpeek-dev` writes Rust's new answer into a book. It is quick, and that is the fault: a hundred changed answers would be accepted by one command.

## Tools

| Tool | What becomes of it |
|---|---|
| `test.py` | **Done:** `cargo dev test` |
| `leafpeek.look.build` | **Done:** `cargo dev look`, with `--check` |
| `build_program.py` | `cargo dev build-program`. Belongs to `release-build` |
| `build_reader.py`, `rust_reader.py` | **Done for the reader in Rust:** `node tools/build-reader.mjs`, with the same bytes. It is Node and not `cargo dev`, since Node has checksums and regular expressions built in, and the site's scripts can call it without building `leafpeek-dev` first. Licences and the search for this computer's names are `tools/program-parts.mjs`, for the successor of `build_program.py` too. The site's scripts still call `build_reader.py` |
| `wasm_archive.py` | **Done:** `tools/wasm-archive.mjs`, which `rust/.cargo/config.toml` names now |
| `reader_page.py` | `cargo dev reader-page`, which gives the built page out with the server of `rust/server/` |
| `learn_pictures.py` | `cargo dev learn-pictures`. **Before the switch, or before the next patch of the game** |
| `cut_pointer_hand.py` | `cargo dev cut-pointer-hand`, when the game draws its pointer otherwise. Until then the tag |
| `readme_pictures.py`, `readme_game.py` | A Node script, `npm run pictures`: it starts `leafpeek` with made-up pictures and takes pictures of the page. The overlay's pictures need a command that draws a view into a PNG. **Before the README's pictures change next** |
| `browser_reading/` | A Node module that starts a Chromium and waits for a page's answers, for gap 2. The site's tests use Playwright; for the library it would be a new package, which the owner approves |
| `compare_reader.py` | `cargo dev books` over the kept pictures, with the browser started by the Node module |
| `rust_faults.py` | `cargo dev faults`. It works on text and starts cargo; useful as long as books are the proof. After the switch, not before |
| `unicode_tables.py` | Not needed. It wrote down what Python 3.14 knows, and that stays as it is |
| `build_letters.py` | Not needed. The shared letters are drawn; new ones are learned from pictures by `cargo dev minimap-font` and `description-font` |
| `check_share_page.py` | Not needed as a tool. What it asks of a page in a browser goes to the browser tests (gap 2) |
| `count_hovers.py`, `count_remembered.py`, `read_equipment_numbers.py` | Not needed. They measured finished work. For a report from a player, `count_hovers.py` is missed first: then a command of `cargo dev` |
| `measure_*.py` (10), `investigate/` | Not needed. Their numbers are in the documents |
| `answers*.py`, `answer_*.py`, `answers_overlay_parts/` | Go, under the tag `last-python` |

### What was written

- **`cargo dev`**, in `rust/`, runs `leafpeek-dev`, built with the profile `books`. It has a build folder of its own, so the tests' build never replaces a running program, which Windows refuses.
- **`cargo dev test`** runs the test programs side by side, with the books beside them, then alone the tests with `timing_` in their names. It stops when a book is in the folder and not on its list, or the other way round. With
  packages named it runs theirs alone. Shown: a failing test, a changed book, a book that is not listed and a failing timing test each end it with an error.
- **`cargo dev look`** writes the six files that `leafpeek/look/build.py` writes, and the same bytes.

## Checks without Python

All are tests in `rust/dev/tests/repository/`, run by `cargo test` and `cargo dev test`. Each also has to find a planted fault, but for the two marked with *.

| Rule | State |
|---|---|
| `leafpeek check-rules rust/` finds nothing; a forbidden call and a package that is not approved are found | Written |
| `unsafe` only in `mac`, `windows` and the two files that a web page calls * | Written |
| No tracked `.untracked.png`, and `.gitignore` leaves them out | Written |
| Every value and field of a reader is sorted into own and withheld; a report withholds the seller and the title. A new field does not compile until it is sorted | Written |
| The site's app is apart from the library, which now includes `rust/` | Written |
| No test in Rust waits for a fixed time | Written. It reads lines, and sees three usual forms |
| The built web app and the worker are as their sources are now, asked without Node | Written |
| The look's files are current, and its texts can be read on what lies behind them | Written |
| `panels.json` names every reader; no colour in hex under `web/`; the npm files | Written |
| One version everywhere | Written. It asks only of a version without `-dev` |
| Every table names its source, and nothing given out names the site whose data was removed * | Written |
| Windows' window-changing calls only in one place | On `rust-windows-canvas` (`own_only.rs`) |
| System calls only in `mac` and `windows` | **Half:** `unsafe` is asked. `cfg(windows)` outside them stands in several files, some rightly. Each needs a look before there is a list |
| Only the files named in `approved.toml` use the network, tests too | Written, as part of `check-rules`. Python also stopped a test at the connection itself |
| No test writes into the home folder or the data folder | **Missing** (gap 4). Proposed: `cargo dev test` gives every test program a home folder and `LEAFPEEK_DATA` of its own, and fails when something was written there |
| Every capture that the repository names has a category | Goes: it needs the owner's data folder |

## Tests without a counterpart

The lists together leave these open. Tests of Python's own surface (its kit, its guards, its tools) are left out.

**Whole files on no list.** That a list is missing does not say that the behaviour is.

| Files | What is known |
|---|---|
| `test_status_bar.py`, `test_shop.py`, `test_shop_capital_i.py`, `test_shop_in_stock_rows.py`, `test_shop_selected_row.py`, `test_shop_recording.py`, `test_status_bar_recordings.py`, `test_sizes_recording.py`, `test_browser_names.py`, `test_browser_gains.py`, `test_browser_recordings.py`, `test_windows_fonts.py` | **Tried on 27 December:** the 2,999 different pictures that these tests, and five other files of this table, draw and hand to the readers as a whole were read by both. **Rust answers every one as Python does.** (One differed at first: the test had put another item table in place, and Python without the test answers as Rust.) Left out: tests of recordings, and those that call a part of a reader alone. To do: write their list, and keep a small choice of these pictures as a book, since otherwise nothing asks this again |
| `test_glyphs.py`, `test_find.py`, `test_halved_pieces.py`, `test_panel_search_speed.py`, `test_colours.py` (67) | Steps inside the reader. Rust has tests and cases of its own for each (`functions.jsonl`, `rust/picture/`) |
| `test_web_panel.py`, `test_overview_parts.py`, `test_groups.py`, `test_handed.py` (50) | The books `ground`, `host-plugins` and `host-loop` have such cases; nobody compared them test by test |
| `test_needed.py`, `test_start_set.py` (49) | The books `engine`, `host-loop` and `commands` have cases of both; not compared test by test |
| `test_ports.py`, `test_settings_window_tools.py`, `test_hidden_drawings.py` | Small; not compared test by test |
| `test_check_strip.py` (23) | `tools/answers_engine_runs.py` plays its strips; not on a list |
| `test_overview_in_browser.py`, `test_opened_row_in_browser.py`, `test_share_page_in_browser.py`, `test_overlay_page_in_browser.py`, `test_store_in_browser.py`, `test_hold_in_browser.py`, `test_deleting_in_browser.py` (23) | They try pages, not Python: gap 2 |

**Named as open by the lists, and a player could meet them:**

| What | Where |
|---|---|
| Two LeafPeeks that store one icon at the same time; an icon's file that another program holds | tests-server.md |
| An overlay whose port fails leaves the page that is there as it was | tests-server.md |
| A plugin that could not be started whole is ended with its programs | tests-host-plugins.md |
| A plugin whose folder cannot be opened is left out, and the log says why | tests-host-plugins.md |
| The time zone that `host-process` is given for a player, and one that is not known | tests-host-plugins.md |
| Windows: the overlay finds the game's window class exactly; its walk past windows that go away; `WM_QUIT` is put back; the words for a Windows that is too old; 31 in all | tests-windows.md, on its branch |
| Limits of time: about 30 Python tests, 2 in Rust | Measured once for each part and never asked again. Proposed: `timing_` tests for one whole picture, one step of the host, and the overlay's layout |

## The order of the switch

Before it, the epic's criteria 2 to 11 hold and the owner has tried both programs.

| | Step | Its check |
|---|---|---|
| 1 | Close the gaps 1 to 4 and 6. Join `rust-windows-canvas` | A copy without any `.py` builds and tests everything, the web page's reader too, on both computers, and nobody calls Python |
| 2 | The owner decides on Python plugins (decision 2) and on signing | Both answers stand in the epic |
| 3 | Tag the last commit with both, `last-python`, and push the tag. The owner is asked first, as for every tag | A fresh clone of the tag passes `tools/test.py`, and `tools/answers.py check` |
| 4 | On a branch: delete the `.py` files, `pyproject.toml` and what only they read. Leave `docs/work/` | `git ls-files '*.py'` shows only `docs/work/`, and the kit if it stays |
| 5 | The generated files name the new command: `COMMAND` in `rust/look/src/source.rs`, the marker line in `docs/look.md`, then `cargo dev look`. The book `overlay` has the old words in its cases, which are listed as wanted changes | `cargo dev look --check`, and `git diff` shows only those words |
| 6 | The manifests' commands. Take the exception for the Python test's own file out of `apart.rs`, and Python's worker out of `web/library/reader/` | `cargo dev test`, `npm run build:app`, `npm test` |
| 7 | Join `rust-next-switch-docs`, `release-build`'s README, and the owner's changes to AGENTS.md and CLAUDE.md | No document outside `docs/work/`, the findings and the review history names a `.py` file, `pytest` or `.venv`, but for links to the tag |
| 8 | Version 0.4.0 in `rust/Cargo.toml`, its notes | `cargo dev test`: the version's test asks README and notes from now on |
| 9 | All tests on both computers, and a fresh review of the whole branch | Both reports |
| 10 | Merge into `main`, release and site in one go | A download on a computer without Python, Rust and Git runs; the site reads a picture |

Between the steps 4 and 10 nothing reaches `main`, so players never see half of it.

### What somebody notices who pulls

A clone of 0.3 with its `.venv` that runs `git pull` after step 10 has no program any more: `leafpeek` in `.venv/bin` stops with `ModuleNotFoundError`. The release notes and the README say so in their first lines: download the program,
or stay on 0.3 with `git checkout v0.3.0`. The data folder needs nothing.

### The way back

- **A player:** starts 0.3 again from its old folder, or `git checkout v0.3.0`. 0.3 opens a data folder that 0.4 used (the epic's criterion 6).
- **The site:** `vercel rollback` to the deployment before. What a browser kept stays readable by both.
- **`main`:** `git revert -m 1 <the merge>` brings every file back in one commit. Nothing is rewritten, and the tags stay.
- **Until when:** 0.4.1. A mend of 0.3 meanwhile is made on a branch from `last-python`.

## Proposed lines for AGENTS.md and CLAUDE.md

Both files are the owner's, and hold the same text. Everything that is not named here stays.

- **First paragraph:** "LeafPeek is an open-source framework, written in Rust, for building read-only analysis tools for MapleStory Classic World."
- **Pictures with names:** in place of "A test that uses one gets it through `untracked_picture` …": "A test that uses one says that it was left out where the picture is absent."
- **The overlay's connection:** `rust/server/src/page_link.rs` and `rust/server/src/page_link/` in place of `leafpeek/host/page_link.py`.
- **The README's pictures:** the name of the new tool in place of `tools/readme_pictures.py`.
- **The look:** "After editing it, run `cargo dev look` in `rust/`."
- **"Development" becomes:**

```markdown
- Run every cargo command in `rust/`: only there do the compiler's version and the options count. Run `cargo dev test` after every change, `cargo dev test <package>` as the quicker check. Never start more than
  two full runs at once.
- Before each commit: `cargo fmt --all --check` and `cargo clippy --workspace --all-targets`. After a change to what runs in a browser also `cargo build -p leafpeek-web --target wasm32-unknown-unknown`.
- `unwrap`, `expect`, `panic` and `[]` that can fail are errors in LeafPeek's code. `unsafe` is only for `rust/mac` and `rust/windows`, where each use says why it is sound.
- Clock, time zone, disk and network are handed in, never asked for in the middle.
- Never add a fixed wait to a test: wait for a channel, a condition or a program's end (`rust/dev/tests/repository/waits.rs` looks for it). Mark a test of a time with `timing_` in its name.
- A test writes only into a folder of its own below the system's temporary folder, and never opens LeafPeek's data folder. Nothing guards this: look for it in every review. It reaches no other computer; a test that opens a port of this one is named in `rust/approved.toml`.
- The books in `rust/books/` say what version 0.3 answered. Never change a line of one. A new case is a test in Rust; a wanted change is named in the comparison with its reason (CONTRIBUTING.md, "Answer books").
- A package from outside needs the owner's approval before it goes into `rust/Cargo.toml` and `rust/approved.toml`.
- Tests that need the running game, and the project owner at the computer, are left out unless asked for (CONTRIBUTING.md, "Live tests"). Only run them when the project owner says the game is open.
```

- **Gone from "Development":** the lines about `.venv`, `tools/test.py`, worktrees and `conftest.py`, the main tree's Python, the tests' temporary folder on Windows and `CTRL_C_EVENT`, `tests/conftest.py`'s guards (two),
  `tests/test_reader_in_browser.py`, and `check-rules leafpeek/`.
- **`leafpeek/host/web/app/`:** "a test of `leafpeek-dev` fails until then" in place of `tests/test_built_app.py`. **The site's app:** `rust/` joins the list of folders that may not name it.
- **Development mode:** `LEAFPEEK_DEVELOPMENT=1 cargo run --release -p leafpeek -- run --overlay`.

## The documents

On the branch `rust-next-switch-docs`, not to be joined before the owner's trials: CONTRIBUTING.md, docs/look.md, docs/recordings.md, docs/items.md, docs/game-data.md, docs/screenshots/README.md, the links of docs/compatibility.md, and of
docs/design.md the sections 1, 2 (checks), 4, 5, 14.4 and 15, with the file names everywhere.

**Still to write there,** each waiting for something:

- **docs/design.md 12.2, 12.3, 12.6 and 13, docs/plugins.md and docs/for-developers.md:** decision 2. About 100 lines of the design still name Python.
- **docs/browser-reader.md, docs/displays.md ("in a page of your own"), docs/privacy.md:** the commands of `build-reader`.
- **README.md:** the part for players is `release-build`'s; "Using LeafPeek from Python" goes with decision 2.
- They already name `cargo dev learn-pictures` and `npm run pictures`, which do not exist yet.

## Acceptance criteria

1. Every group of Python files has its fate above, and no tool that is still used needs Python.
2. `cargo dev test` passes on the Mac and on Windows in a copy without any `.py` file, and nobody calls Python there.
3. The reader for web pages is built in such a copy, on the Mac.
4. Each check in "Checks without Python" is written, or its row says why it goes.
5. Every Python test function is on a list in `rust/books/`.
6. The documents pass the check of step 7.
