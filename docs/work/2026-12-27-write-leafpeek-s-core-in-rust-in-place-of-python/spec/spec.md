# LeafPeek in Rust: spec of the epic

Version 0.4.0 of LeafPeek is written in Rust. This spec says what the whole must be, how equality with the Python version is proven, and how the work is cut. Each part gets an item with a spec of its own.

Findings beside this file: [the reader](findings-reader.md), [host, plugins, systems and tests](findings-host.md), [packages, building, shipping](findings-packages.md).

## Capability changes

A player can do the same as with 0.3.0. What changes: how LeafPeek is installed, how fast it reads, how much the site downloads, and what other people's programs can build on. `capabilities.yaml` names the entries.

## Problem

- **In the browser** Python is interpreted inside WebAssembly. A picture shared by Chrome takes 48 ms there against 19 on the desktop (owner's Mac, 2026-12-27), and OpenCV has no vector instructions there.
- **A first visit** downloads about 20 MB, nearly all of it Python, OpenCV and NumPy.
- **On a computer** a player needs Python 3.13, Git and a terminal.

## Goals

1. Nothing that a player runs is Python: neither on a computer nor in the browser.
2. The same answers as Python 0.3: values, areas, reasons, events, drawings, files and database contents.
3. Faster reading in the browser, and a much smaller first download.
4. A player's settings, records and sessions of 0.3 go on without a step of theirs.
5. The work is cut so that both computers work side by side.

## Non-goals

- New features, and changes to what is read. Faults found on the way are written down. A fault is copied, and mended after the switch, unless it loses or falsifies a player's records.
- The site's server and the pages' look. Only what touches the reader changes there: the worker, the build scripts, and the check of a problem report's log lines.
- A Linux desktop program. `host-process`, which other people's servers run, is built for Linux.
- Publishing to a package registry.

## Design

### One switch for players, a mixture for us

**The Rust version grows beside the Python one, in the folder `rust/`, and players get it when all of it is ready.** Until then `main` holds a working Python LeafPeek 0.3. The Rust code comes to `main` beside it first, and Python leaves `main` some weeks after players have switched.

- **Why players get no mixture:** they would need ready-made builds from the first part on, and the browser gains nothing before the last one, since Python goes from there only when reader, host, SQLite and all four plugins are ready (`host/driven.py:80`).
- **On our two computers the mixture is used as early as possible.** A plugin's manifest may name any program (`host/plugins.py:113`), and `leafpeek overlay` takes its views on standard input (`tools/overlay.py:3`). So each Rust plugin and the overlay runs under the Python host as soon as it is built. `tests/both_ways.py`, which starts plugins from manifests, then compares both directly, and the owner can try them on real evenings.
- **Python is frozen** from 0.3.0 on, but for faults that lose or falsify records, or stop LeafPeek after a change of the game. Such a mend goes into both, with its case in the answer books.
- **After the switch** Python stays on `main`, frozen, through 0.4.0, and is deleted with 0.4.1. It then stays under the tag `last-python`, where the answer books can be made again. The steps are in the spec of the item "The switch".

### The proof: answer books

The Python tests cannot check a Rust program: 269 of 291 files import `leafpeek`. So Python writes down what it answers, and Rust must answer the same.

| Book | What it holds | Where it lies |
|---|---|---|
| **Functions** | Inputs and outputs of single functions, among them made cases at each limit | Repository |
| **Pictures** | For each stored picture, in order: values, reasons, areas, accepted values, events, unread parts; also with learning, learned pictures and pictures in parts, which today's comparison leaves out | Repository for made and cropped pictures; the data folder for recordings, which show names |
| **Evenings** | Sequences of values for each plugin, and after each step its drawings, files and database contents, as `tests/both_ways.py` compares them | Repository |
| **Surfaces** | Requests and answers of the web page, plugin protocol, overlay link, `host-process` and command line | Repository |
| **Old files** | Settings, databases and sessions as 0.1, 0.2 and 0.3 wrote them, made up | Repository |

- **Format:** JSON, a line for each step. Floats are written so that every bit comes back.
- **A picture's book in the repository holds no name of a player,** by the rules of design section 14.5.
- **Every Python test function is accounted for** in a list, not only every file: covered by a named case of a book, written again in Rust, or not needed, with the reason. A script fails when one is missing.
- **Books cannot hold everything.** Written again in Rust by hand: two programs on one database and locks (`test_market_two_writers.py`), a write that fails, files that Windows holds (`test_held_files.py`), crashes and process groups (`test_plugins.py`, `test_processes.py`), threads and load, the overlay's windows and the mouse (`test_mac_overlay.py`, `platform_contract/`), permissions, and the rules on source code (`test_win_act_only.py`, `test_os_boundary.py`).
- **The Market Analyzer's evenings also hold what truly sold.** Python makes up sales in known rare cases. So a copied fault shows as one in the book, and its later mend has a measure.
- **The generators are kept, not only their evenings:** Python writes random evenings, with glances, any order of looks and rows taken out, from a simple random generator of our own, and Rust replays them. New evenings can be made at any time.
- **Clock and time zone are handed in** everywhere in Rust, never asked for in the middle. Python's evenings move the clock by a trick that only Python has (`tests/moved_clock/sitecustomize.py`).
- **The books are tested too:** faults planted in the Rust code must make them fail, some in each part.
- **A difference** is a fault of the Rust version until somebody shows that Python was wrong. Then it stands in the list of wanted differences, which the owner sees before the switch.

### How equality is reached

- **Whole numbers** where Python's result is a count or a comparison of 8-bit values. Grey and halving have exact formulas (checked, no pixel differed).
- **The same order of adding, 32-bit** where a float decides: brightness, means, percentiles (`engine/colours.py:73-98`, `builtin/gain_messages.py:258-265`).
- **OpenCV's smooth resize** is repeated by its own whole-number rule. Where that does not succeed, the scores are compared with a margin, and the part's spec proves that no stored picture comes near the limit.
- **Remembered answers** (`engine/kept.py`) are forgotten by Python's own object sizes today (`:64-73`), and one looser search can change a reason. Both versions get one rule by the pictures' bytes, first in Python, before the books are made.
- **Order** is part of an answer: the first of equal maxima, stable sorting, the order of the readers. Where Python walks a set (`engine/glyphs.py:274`, `:308`), the part's spec fixes an order, first in Python, before the books are made.
- **No relaxed vector instructions,** since their results differ by processor.

### Layout

| Package in `rust/` | Holds | Runs in the browser |
|---|---|---|
| `types` | Values, events, drawings, settings, the messages of all surfaces | yes |
| `picture` | Pixels, colours, search, letters | yes |
| `reader` | Tables, panels, engine, helpers | yes |
| `plugin` | What a plugin builds on, and the two ways to run one | yes |
| `market`, `tracker`, `debugger`, `quester` | The bundled plugins | yes |
| `host` | Settings, plugins, views, web server, overlay link, icons | in part |
| `overlay` | Layout and drawing list, without a system call | no |
| `mac`, `windows` | Capture, windows, drawing, processes | no |
| `frames` | Recordings, captures, the data folder | no |
| `web` | The entry points for the worker | only there |
| `leafpeek` | The program: all commands | no |
| `dev` | The developers' tools, the rules check, the answer books' runner | no |

- **`types` is agreed first and by one person,** because today's packages import each other in circles, which Rust does not allow.
- **What a reader knows beside its input** (browser or not, letters, current picture, kept answers) is passed as one plain value, and no longer hidden.
- **A fault inside a reader or plugin** must not end LeafPeek. On a computer it is caught and becomes `failed`. In the browser a crash ends the WebAssembly program; so readers return errors in place of crashing, and the worker starts anew if one crashes all the same.
- **Bundled plugins** are separate processes on a computer, as today: the program starts itself with another command. In the browser they are called directly.
- **`unsafe` code** only in `mac`, `windows` and the smallest possible place of `picture`.

### Windows and building

- **A running program cannot be overwritten on Windows,** and bundled plugins are the same file started again. So an update waits until all of them have ended. The spec of `windows` says how, and what a player sees meanwhile.
- **Console and stopping are tried in part 1:** plugins start without a console window, in a job, and end by Ctrl+Break. Whether the program is built as a console program decides whether a window flashes and whether that key arrives.
- **Long paths:** the repository already has one of 285 characters, over Windows' old limit of 260. Build folders get a short name on another drive (`CARGO_TARGET_DIR`), and items of this epic get short names.
- **SQLite for the browser** is C and needs Clang with a WebAssembly target. The Mac has one, the PC none. `web` is built on the Mac; the PC tests the built file in its browser.
- **Virus scanners** may take offence at an unsigned program that looks at the screen and draws over other windows. The trial's program is put before the PC's scanner as it is, and nothing in the scanner is changed.

### Rules

- **The rules check reads Rust before the first Rust code is merged:** source, `Cargo.toml` and `Cargo.lock`. Today it scans `*.py` alone and would pass without looking (`leafpeek/tools/rules.py:219`).
- **`overlay link`** (`page_link.py`) keeps its rule: a person reviews its Rust form before the switch.
- **Packages** are only those that the owner approved, pinned, with their licences in the program and on the page `/licences`.

### Parts and order

**0. Trial.** Whole pictures, read from the pixels to the values, for two panels:

- **The status bar,** with the decision on the interface's size and the search for the bar. It holds the hardest kinds of equality: normalised matching, smooth resize and blur (`builtin/status_bar.py:59, 136-138, 155`).
- **The NPC shop,** the costliest reader. It needs `pointer`, `shop_rows`, `slots`, the letter and name functions of `gain_messages`, percentiles (`builtin/gain_messages.py:263`) and the item table (`builtin/shop.py:19-26`).

Both as a program and as WebAssembly, timed for whole pictures and for each step, with and without remembered answers, on both computers and in the browser. The script (`measured/`) and the list of the pictures are kept, so that anybody can repeat it; the list lies in the data folder.

- **It goes on** if all answers are equal, a whole picture without remembered answers takes at most half of Python's time in the browser, and on the desktop no more than Python's.
- **If not,** the numbers go to the owner before anything else is built.
- **It also gives the first estimate:** how long two readers took, by agents and by the clock, and from it how long the rest takes.

**1. Ground.** `types`, `picture`, the rules check, the answer books, the build on both computers. Then what nearly everything needs: tables and `slots`, which import each other, the shared letter and name functions of `gain_messages`, the helpers, state and subscriptions, and the plugin kit with its UI parts.

**2. Side by side.** By then no row waits for another one of its kind.

| Mac | Windows PC |
|---|---|
| Descriptions and pointer | Status bar, screens before play, channel |
| Inventory, player shop | Gain messages, minimap |
| Tracker, Debugger, Party Quester, Development plugin | Market Analyzer |
| `mac` | `windows` |
| `web` and the worker | `host`: settings, plugins, protocol, `host-process` |
| Overlay layout, drawing list and settings window | Recordings |
| Web server, overlay link | Developers' tools |
| Commands | |

The Market Analyzer goes to the PC, whose session knows its rules best. `windows` is nearly three times as large as `mac`, so the web server and the overlay link went to the Mac. What draws on Windows without a call of the system (`drawing`, `controls`, `stacking`) belongs to `overlay` and has books for both computers.

Each agent has a folder of its own. `types` is changed by one person alone, on request. Letters of Windows are proven on both computers, since both read the same pictures.

**3. Joining.** Engine loop, learning, the program, `run --overlay`, the site with the Rust reader. All books run on both computers.

**4. Trying it.** The owner plays with it on both systems, with a copy of the data folder. Then a second time with the real one, after a backup that LeafPeek makes itself.

**5. Switch,** in three parts: Rust joins `main` beside Python; documents, install steps, the plugin guides, the site and release 0.4.0; then Python and `examples/` leave `main` with 0.4.1.

**Going back** is possible until 0.4.1: the site by `vercel rollback`, since the browser's kept files stay readable by both; the program by starting 0.3 from its old folder, or checking out its last tag, on the same data folder.

### Decisions that are the owner's

1. **Packages:** the list in `findings-packages.md`, shortened as the plan says.
2. **Programs in Python that embed LeafPeek, and extensions in Python.** Proposed: they end with 0.3. Plugins of others go on through the protocol, in any language, on a computer. A plugin in Python then needs the player's own Python, and a small kit that speaks the protocol.
3. **How players get it:** a ready-made program, signed or not. Signing costs about 220 dollars a year in all. Without it, Mac and Windows warn, and a Mac may ask for the Screen Recording permission after each update.

## Acceptance criteria

1. With 0.4.1 `git ls-files '*.py'` is empty, but for the records in `docs/work/` and a small kit and examples for plugins that others write in Python, if the owner wants them. The release and the site load no Python, OpenCV or NumPy.
2. All answer books pass on the Mac, on Windows and, for what runs there, in a browser. Every difference stands in the list of wanted ones, which the owner has seen.
3. The list of the Python test functions is complete: each covered by a named case, written again, or not needed with a reason.
4. **Speed:** over the trial's list of pictures, a whole picture takes at most half of Python's time in the browser, with and without remembered answers, and on both desktops no more than Python's. Single readers may be slower.
5. **First visit:** the reader's files are at most 5 MB as sent. The trial says whether that number holds.
6. A data folder of 0.1, 0.2 and 0.3 opens with all settings, records and sessions. After it was used, 0.3 opens the same folder again. The same holds for what a browser keeps (`KEPT_FORMAT`, `host/in_browser.py:23`).
7. The rules check fails on a planted forbidden call in Rust and on a planted package that is not approved.
8. A fault made on purpose in each reader and each plugin leaves the rest running, on a computer and in the browser.
9. A computer without Python, Rust and Git can install and run LeafPeek by the README's steps, on a Mac and on Windows.
10. One fixed recording of an hour, played through both: Rust's memory at the end is not above Python's.
11. Every trial of the owner's list passes on both systems.

## Risks

1. **Rare differences** that no stored picture shows. Against it: made pictures at each limit, and long random evenings played by both versions.
2. **Everything arrives at the end.** Against it: the trial first, books for each part, and a program that starts and reads by the end of part 2, though not all of it is there.
3. **The game changes** while two versions exist. A mend is then made twice.
4. **The frozen months.** Wishes wait; they are collected as items.
5. **YAML:** PyYAML reads `on` and `yes` as true and quotes in its own way. Files written by 0.3 are in the books, and strange ones written by hand.
6. **macOS** ties the Screen Recording permission to a program's identity. To be tried on a clean Mac before part 5.
7. **The rewrite costs much more than expected.** The trial gives the first estimate, and after part 1 it is measured against what was reached. The owner hears both.
