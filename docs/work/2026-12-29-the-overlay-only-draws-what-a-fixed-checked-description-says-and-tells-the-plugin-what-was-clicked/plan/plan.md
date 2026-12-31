# Plan: the overlay draws only what a fixed description allows

The spec beside this says what and why. Here is in which order, in which files, and what proves each step.

**Names used here.** "B 9" is step 9 in the plan of `2026-12-29-players-run-leafpeek-only-in-the-browser-the-overlay-is-the-one-program-on-their-computer`. "The kit" is the item `2026-12-29-leafpeek-s-own-plugins-are-written-with-the-same-kit-…`. "The Python branch" is `rust-next-without-python`, which is finished and waits for the owner's word.

**One item with steps, no child items.** Each step has its own branch, `overlay-checked-<step>`, and is merged into `main` by itself.

**For every step:** the tests near it while building, then the project's full run once before its merge, on the Mac and on the Windows PC; `check-rules rust/`; `tcw validate`; and the project's usual review. `web/library/src/share/` is changed by none.

## Order

The spec's four steps are 1 to 4 here. Their parts have letters.

| Step | What | After | Can begin now? | A person reviews |
|---|---|---|---|---|
| R | Keep what 0.4.0 sends, draws and stores | – | **yes** | – |
| 1a | The description, the command, and what it writes | – | **yes** | – |
| 1b | A case for each element, field, word and limit | 1a | **yes** | – |
| 1c | The overlay's check as a function that nobody calls yet | 1a | **yes** | – |
| 2 | `follows` for every plugin | – | **yes** | – |
| 3a | What a plugin's element can do has one kind | B 5 | no | – |
| 3b | The overlay checks each view | R, 1b, 1c, 3a, 4a, B 9 | no | **connection code** |
| 3c | Both ends say their number, and a newer page sends less | 3a | no | **connection code** |
| 4a | The core says where a plugin comes from | 3c | no | – |
| 4b | The overlay shows it | 3b | no | – |

**The order of release** (decided 2026-12-30, after the reviews of 3a and 3c):

- **No release between 3c and 4a.** From 3c on a view says `elements`, and the overlay's check refuses a view that says it and not where a plugin comes from (`from`), which 4a adds. A page released between the two would be refused by every later overlay.
- **3b not before 4a,** for the same reason: 3b puts that check into the overlay, which would then draw nothing of LeafPeek's own page.

### Why these can begin now

**The browser-only plan moves none of their files,** but for two constants. B 5 puts the limits `MOST_BUTTONS` and `SHORT_TITLE` in one place in `rust/screen`. After 1a their one place is `rust/types/src/ui/check/words.rs`. Whoever comes second lets `rust/screen` hand on the names from there.

**The Python branch changes few of the same lines.** They are `rust/dev/src/main.rs` (its help text and list of commands), `rust/dev/tests/repository/main.rs` (its list of modules), and `docs/plugins.md` in other sections. A merge there is small, in either order.

**Python's own tests still run while Python is there.** They read `tests/ui_parts/valid.json` and `refused.json` too. So a case that 1b adds has to hold for Python's check as well. For step 2 this means: `follows` gets its cases in Rust's own tests as long as Python is in `main`, since Python's check knows nothing of it.

### Which run side by side

| At the same time | Who | They share |
|---|---|---|
| R, 1a and 2 | Mac; Mac; Windows | nothing |
| 1b and 1c | Mac; Windows | nothing: 1b writes cases, 1c a new file |
| 3a, beside B 9 | Windows; Mac | nothing |
| 3c, 4a, 3b, 4b | one after the other | they build on each other |

In 4b the Mac and the Windows PC look at the drawing at the same time, each on its own canvas.

## What can begin now

### R. Keep what 0.4.0 sends, draws and stores

This comes before any change, so that the old behaviour is on record. The kit's item uses the folder that it makes.

- **Where it is made:** a throwaway worktree at tag `v0.4.0`, with one test program in `rust/web`. It makes `host::driven::Driven` with a made-up engine behind `MakesSteps`, all four plugins on, and the files in memory. The program is never merged. Its source is kept as a comment on this item.
- **What it plays:** made-up values with made-up names, taken from the plugins' answer books. They show a player's shop, an NPC's shop, the inventory, an item's description, a level-up, and a session of the Progression Tracker that still runs at the end.
- **New files in the repository:**
  - `tests/from_0_4_0/views.jsonl.gz`: each view, whole, as `viewMessage` of 0.4.0 made it
  - `tests/from_0_4_0/drawings.jsonl.gz`: what the overlay of 0.4.0 drew for each, in the lines of the made-up canvas of `rust/leafpeek/tests/overlay.rs` (`played_by_lines`)
  - `tests/from_0_4_0/folder/`: the files that the four plugins and the core kept, with sessions, the running session, settings and `scans.sqlite3`
  - `tests/from_0_4_0/README.md`: how they were made, from which commit
- **Proof:** a second run of the program gives the same bytes, but for the files that hold a time. The privacy test of the repository (`rust/dev/tests/repository/private.rs`) passes with the new files.
- **Meets:** the first half of criteria 14 and 15. The kit's criterion 11 rests on the folder.

### 1a. The description, the command, and what it writes

No behaviour changes.

- **New:**
  - `rust/types/src/ui/elements.json`: the elements, fields, words and limits of the spec's sections 1, 3 and 4, each with `since: 1`
  - `rust/dev/src/elements.rs`: the command `leafpeek-dev elements [--copy] [--check]`, built like `rust/dev/src/look_files.rs`
  - `rust/dev/tests/repository/elements.rs`: fails when a written file differs from the one in the repository
  - `web/plugin-kit/src/elements.d.ts` and `web/library/src/overlay/elements.ts`, both written by the command
- **Written by the command from now on:** `rust/types/src/ui/check/words.rs`, whole; and in `docs/plugins.md` the tables of parts, shapes and limits, between two marks.
- **Changed by hand:**
  - `rust/types/src/ui/check/shapes.rs` and `check/parts.rs`: the lists of fields come from `words.rs`
  - `rust/host/src/plugins/drawing.rs`: its limits come from there; the names stay
  - `rust/dev/src/main.rs`, `rust/dev/tests/repository/main.rs`: the new command and module
  - `CONTRIBUTING.md`, `AGENTS.md`: after changing `elements.json`, run the command, and never edit what it writes. The line for `AGENTS.md` waits for the owner, who sees it in the text for the day when Python leaves
- **The rules between fields** stay in `check/parts.rs` and `check/shapes.rs`. Each gets a sentence and a name in `elements.json`, by which 1b finds its case.
- **Limits that are not used yet** (those of a view) stand in the description from the start. 1c is the first to use them.
- **Left out on purpose:** the least and the most size of a label's letters. The core does not hold to them before 1c, so they come into the description with it.
- **Proof:** all cases of `valid.json` and `refused.json` give the same answers as before. All answer books agree without a change. A changed letter in a written file makes the new test fail.
- **Meets:** criteria 1 and 3.

### 1b. A case for each element, field, word and limit

- **Changed:** `tests/ui_parts/valid.json`, `tests/ui_parts/refused.json`.
- **New:** `rust/types/tests/every_element.rs`. It compares the description with the names and places in the two files, and names what has no case.
- **While Python is in `main`:** its two tests (`tests/test_ui_parts_host.py`, `tests/test_ui_parts_display.py`) and `web/library/test/read.test.ts` read the same files. They run in this step too.
- **If a new case shows that Python and Rust differ,** the case waits in Rust's own test, with a line that says why, and moves over once Python is gone.
- **Proof:** taking any one case out makes `every_element.rs` name it.
- **Meets:** criterion 2, but for `follows`, which step 2 brings.

### 1c. The overlay's check, as a function that nobody calls yet

The largest risk of this item is that the strict check refuses something that was drawn until now. This step finds it out before the check is in any program.

- **New:** `rust/types/src/ui/check/view.rs` with one function. It takes a view as it arrived, and gives either the view with only the known keys, and for each plugin its drawing or "refused", or the place of the mistake that refuses the whole view.
- **It uses** `check_panel` and `check_shape` as they are, and refuses what the core has already turned into new forms or put in its place: rows without a type, `box`, `text`, `follows`.
- **Also in it:** the limits for all plugins together, and what is cut or passed over, by the tables of section 4.
- **Changed:** `rust/types/src/ui/check.rs` (names the module), `rust/types/src/ui/check/shapes.rs` (the least and most size of a label's letters, which holds for the core too), `rust/host/src/plugins/manifest.rs` (a title of at most 40 letters). The limits for groups exist already in `rust/host/src/settings/declare.rs`.
- **New tests:**
  - `rust/types/tests/view_at_the_edges.rs`: makes the four views for each line of the tables from `elements.json`: with the least, with the most, and one step beyond each
  - `rust/dev/tests/books_through_the_overlay.rs`: every drawing in the answer books of all four plugins passes the function, after the core has put it in place
- **The time:** a view at every limit is checked in a release build on the Mac used for development. The number goes into `docs/plugins.md`.
- **If a book's drawing is refused:** the description is wrong or a plugin draws what nobody drew on purpose. The first is mended here. The second goes back to the spec.
- **Meets:** criterion 9, and what criterion 5 says "at the edges", there for the function alone.

### 2. `follows` for every plugin

- **Changed:**
  - `rust/types/src/ui/check.rs`: `Count::own` goes
  - `rust/types/src/ui/check/shapes.rs`: the refusal that depended on it goes
  - `rust/host/src/plugins/drawing.rs`: `checked` and `checked_for` become one function
  - `rust/host/src/plugins/intake.rs`: its callers
  - `rust/host/tests/drawings.rs` and `rust/host/tests/following.rs`: a made-up plugin that is not LeafPeek's uses `follows`, and its shape moves with the row
  - `docs/plugins.md` (UI parts) and `docs/design.md` (section 12.5)
- **No answer book changes.** None holds the text of the old refusal.
- **Shared with 1c:** `check.rs` and `shapes.rs`, in other lines. Whoever comes second merges `main` first.
- **Proof:** `grep -rn "Count::own\|own" rust/types/src/ui` finds neither the field nor a use of it.
- **Meets:** criteria 12 and 13.

## After the overlay is a program of its own

### 3a. What a plugin's element can do has one kind

- **Changed:** `rust/system/src/actions.rs`: a second type, `FromPlugin`, whose one kind is the click with the plugin's name and the element's id. `rust/overlay/src/pieces.rs` and `rust/overlay/src/table.rs` make only this one. `rust/overlay/src/card.rs` and `rust/screen/src/mod.rs` turn it into the message.
- **The settings window's actions** stay in the old type, which only the overlay's own code makes.
- **Tests:** `rust/system/tests/kinds.rs` lists the kinds of `FromPlugin` without a catch-all. `rust/screen/tests/screen.rs` presses each element that a plugin can draw, and gets a click or nothing. It also shows that a shape is never pressed and lies below every card, notice and the dock.
- **After B 5,** since that step moves `screen`.
- **Meets:** criterion 8.

### 3b. The overlay checks each view

**This is the step that can take away what a player sees.** So it does one thing: it puts the function of 1c in the place of `fits`.

- **Changed:**
  - `rust/link/src/page_link.rs`: `fits` goes, and the check stands in its place. An older view that still waits is dropped for a newer one. The connection ends when checks take more than a fifth of the time over 5 seconds
  - `rust/overlay-program/src/page.rs`: a refused view leaves the one before in place; the log gets the place of the mistake
  - `rust/screen/src/drawing.rs`: the lines "This drawing was refused by the overlay" and "Not drawn: too much on the game at once"
  - `rust/overlay/src/keep_out.rs`: at most 200 remembered places
  - `rust/overlay/src/settings.rs`: `take_over` by the table for `earlier`
- **New tests in `rust/link/tests/`:**
  - `refused_views.rs`: criterion 4, one fault for each line of the tables, through a real connection on 127.0.0.1
  - `refused_drawings.rs`: criterion 5, each refused case and each old form beside two good plugins, and the edges once more through the connection
  - `hostile.rs`: criterion 6. The random changes come from a fixed starting number, which the test prints, so that a failure can be repeated
- **New test in `rust/overlay-program/tests/`:** `only_this.rs`: during the messages of `hostile.rs`, a stand-in for opening, writing and sending records nothing beyond the table of section 7. The memory is that of this program, asked of the system before and after.
- **New test:** `rust/overlay-program/tests/from_0_4_0.rs` plays the views of R. The drawing is that of `drawings.jsonl.gz`.
- **Proof on both systems:** all of the above, and `tests/browser/overlay.test.mjs`.
- **Meets:** criteria 4, 5, 6, 7 and 14.

**The person looks at:** `git diff main -- rust/link`. In `page_link/` nothing changes. In `page_link.rs` only what happens after `Some("view")` differs. The first messages, the proofs, the secrets and the largest message of 1 MB are untouched.

### 3c. Both ends say their number, and a newer page sends less

- **Changed:**
  - `rust/link/src/page_link.rs`: `joined` says `elements`
  - `rust/host/src/core/view.rs`: the view says `elements`
  - `web/library/src/overlay/link.ts`: keeps the number from `joined`; none means 0.4.0
  - `web/library/src/overlay/less.ts`: `viewMessage` gets the number and calls the new file
- **New:** `web/library/src/overlay/older.ts`, which reads `elements.ts` and leaves out what is newer. It names no element.
- **Leaving out never changes the meaning of what stays:** `elements.json` says of each newer field and word whether its absence is harmless (`without`). Else its part becomes the notice, or its shape goes. `cargo dev elements` refuses a description that does not say it, a raised limit, and a new word in the frame of a view.
- **Tests:**
  - `tests/node/older-overlay.test.mjs`: a made-up version 2, whose list `cargo dev elements` writes. Each drawing of version 1 with one new thing in it goes through `older.ts` and then through the overlay's check, and none is refused
  - `web/library/test/overlay/older.test.ts`: a host that is newer than the page
  - `web/library/test/overlay/less.test.ts` and `link.test.ts`: with a number, and without
  - `tests/browser/overlay.test.mjs`: a page with the made-up number 2 and the real overlay
- **With the released 0.4.0:** an agent builds the made-up canvas of `rust/leafpeek/tests/overlay.rs` at tag `v0.4.0` and joins it to the new page with the values of R. Its drawing is that of `drawings.jsonl.gz`. This is run by hand once, on both systems, and once more in 4a. The result is a comment on this item.
- **Meets:** criteria 10, 15 and 17.

**The person looks at:** the one new field of `joined`, and `git diff main -- web/library/src/overlay`. `passed` in `less.ts`, which says what may come back from the overlay, is untouched.

## Whose drawing it is

### 4a. The core says where a plugin comes from

- **Changed:**
  - `rust/host/src/plugins/manifest.rs`: a field that says whether the plugin came with LeafPeek or lay in the folder for plugins. A title that is "LeafPeek" or that of a plugin which comes with it is refused, without regard to capitals and spaces
  - `rust/host/src/core/view.rs`: `from` beside the title
  - `rust/leafpeek/src/own_plugins.rs`: sets it for LeafPeek's own
  - `web/library/src/read/view.ts`: reads it, for the pages
  - `web/library/src/overlay/less.ts`: leaves the whole entry of a plugin from a file out for an overlay without a number, and what `now` says of it
  - `web/library/src/pages/PluginPage.tsx`: the sentence about the overlay that is too old
- **Nothing of the kit is needed.** Until the kit's step 7, only `leafpeek run` has plugins from files.
- **Answer books:** a view has a new field. It is added to the wanted differences in `rust/dev/src/host/mod.rs`, for exactly this field and `elements`.
- **Tests:** `rust/host/tests/whose.rs` (both sources; a plugin that sends `from` itself changes nothing; the refused titles), `web/library/test/overlay/less.test.ts`, `web/library/test/pages/plugin-page.test.tsx`.
- **With the released 0.4.0:** the run by hand of 3c, with a stand-in for the Market Analyzer from the folder for plugins.
- **Meets:** criterion 16.

### 4b. The overlay shows it

- **Changed:** `rust/overlay/src/card.rs` and `dock.rs` (the word "file" in the quiet colour), `settings_window.rs` ("Loaded from a file"), `notices.rs` (the line about a problem), `own_controls.rs` (no "Report issue"), `rust/web/src/proof/overlay/` (the same for the answer book).
- **Answer book of the overlay:** nothing changes where a plugin has no `from` or `leafpeek`. The test's own runs get the new cases.
- **Tests:** `rust/overlay-program/tests/whose.rs`: the words on card, chip and settings window, the missing button, and none of it for LeafPeek's own.
- **On both systems** an agent looks at the made-up canvas' picture with a long title, so that the word does not push the title out.
- **Meets:** criterion 11.

## Documentation Sync

Written with the step that brings the change, and looked through once more at the end with the `documentation-sync` skill.

| Document | What | Step |
|---|---|---|
| `docs/plugins.md` [Public-Plugin-API] | written tables; `follows` for all; the least size of a label; the time of a check | 1a, 1c, 2 |
| `docs/displays.md` [Public-Display-API] | `elements` in `joined` and in the view; `from`; what a refused view does | 3b, 3c, 4a |
| `docs/design.md` [Design-Decision] | sections 2 and 12.8 (what the overlay can do), 12.5 (`follows`), and a dated line in the review history | 2, 3b, 4b |
| `docs/privacy.md` | what the overlay's log holds of a view | 3b |
| `docs/compatibility.md` | which overlay goes with which page | 3c |
| `docs/for-developers.md` | an overlay of one's own site: the number and what a newer page leaves out | 3c |
| `CONTRIBUTING.md`, `AGENTS.md` | the command `leafpeek-dev elements` | 1a |
| `docs/screenshots/` | only if a picture shows a changed card | 4b |
| `docs/release-notes/upcoming/<this item>.md` [User-Visible] | the overlay checks by itself; the word "file"; get the new overlay for plugins from files | 3b, 4b |
| Not touched | `README.md`, `examples/`, `docs/bundled-plugins.md`, `docs/recordings.md`, `docs/game-data.md`, `docs/items.md` | |

**Records:** `apps/overlay` and `official-web-app/overlay` in step 4b, and the terms `overlay`, `ui-part` and `drawing-description` in step 1a, by the `capabilities-create` and `taxonomy-create` skills.

## Verification

What tests cannot check. Each result is a comment on this item.

| | Where | One sentence for the owner |
|---|---|---|
| Q1 | Mac and Windows, after 3b | Play as usual with all four plugins, open a shop and your inventory, and say whether anything on the game is missing or says that it was refused. |
| Q2 | Mac or Windows, after 4b | Start LeafPeek with a plugin from the folder for plugins, and say whether you can tell at a glance that it is not LeafPeek's. |
| Q3 | after 4b | Switch "Show on game" off for that plugin, and say whether its labels are gone at once. |

**No recording is needed from the owner,** so there is no collection task.

## Every criterion of the spec

| Criterion | Step |
|---|---|
| 1, 3 | 1a |
| 2 | 1b, 2 |
| 4, 6, 7 | 3b |
| 5 | 1c, 3b |
| 8 | 3a |
| 9 | 1c |
| 10, 17 | 3c |
| 11 | 4b |
| 12, 13 | 2 |
| 14 | R, 3b |
| 15 | R, 3c |
| 16 | 4a |

## Risks that stay

- **The books do not hold everything that our plugins can draw.** "To sell" and "Character Info" came after them. The item for new books closes this. If it is done before 3b, its drawings go through the test of 1c too.
- **The made-up program at tag `v0.4.0` may not reach every kind of drawing.** Its README lists which parts and shapes occur in the views, and what is missing.
- **Between 3b and 4b the overlay is stricter, but shows no sign.** That is no gap: before 4b nobody can load a plugin from a file in the browser.
- **`rust/link`, `rust/screen` and `rust/overlay-program` do not exist yet.** The names are those of the browser-only plan. If they come out otherwise, the files here follow them.
