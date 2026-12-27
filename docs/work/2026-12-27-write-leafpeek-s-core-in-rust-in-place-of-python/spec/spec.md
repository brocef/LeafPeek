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

### One switch, no mixture

**The Rust version grows beside the Python one, in the folder `rust/`, and is not handed out before all of it is ready.** Until then `main` holds a working Python LeafPeek 0.3.

- **Why not part by part inside the Python program:** it needs a bridge for every part, which is thrown away afterwards, a compiler at each player's side or ready-made builds from the first part on, and it brings the browser nothing before the last part (finding: the download falls only when reader, host, SQLite and four plugins are ready).
- **Python is frozen** from 0.3.0 on, but for faults that lose or falsify records, or stop LeafPeek after a change of the game. Such a mend goes into both, with its case in the answer books.
- **After the switch** the Python program leaves `main`. It stays under the tag of the last 0.3 version, where the answer books can be made again.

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
- **Every Python test file is accounted for** in a list: covered by a book, written again in Rust, or not needed, with the reason. A script fails when one is missing.
- **A difference** is a fault of the Rust version until somebody shows that Python was wrong. Then it stands in the list of wanted differences, which the owner sees before the switch.

### How equality is reached

- **Whole numbers** where Python's result is a count or a comparison of 8-bit values. Grey and halving have exact formulas (checked, no pixel differed).
- **The same order of adding, 32-bit** where a float decides: brightness, means, percentiles (`engine/colours.py:73-98`, `builtin/gain_messages.py:258-265`).
- **OpenCV's smooth resize** is repeated by its own whole-number rule. Where that does not succeed, the scores are compared with a margin, and the part's spec proves that no stored picture comes near the limit.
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

### Rules

- **The rules check reads Rust before the first Rust code is merged:** source, `Cargo.toml` and `Cargo.lock`. Today it scans `*.py` alone and would pass without looking (`leafpeek/tools/rules.py:219`).
- **`overlay link`** (`page_link.py`) keeps its rule: a person reviews its Rust form before the switch.
- **Packages** are only those that the owner approved, pinned, with their licences in the program and on the page `/licences`.

### Parts and order

**0. Trial.** The NPC shop's reader with what it needs of `picture`, in both forms: a program and WebAssembly. It answers three questions: does equality succeed, how fast is it, how large is it?

- **It goes on** if all answers are equal, and the reader takes at most half of Python's time in the browser.
- **If not,** the numbers go to the owner before anything else is built.

**1. Ground.** `types`, `picture`, the rules check, the answer books from Python, and the build on both computers.

**2. Side by side.**

| Mac | Windows PC |
|---|---|
| Tables, item pictures, inventory, player shop | Status bar, screens before play, channel |
| Descriptions, pointer | Gain messages, minimap |
| Market Analyzer | Tracker, Debugger, Party Quester |
| `mac` | `windows` |
| `web` and the worker | `host`: settings, plugins, protocol |
| Overlay layout and settings window | Web server, overlay link, `host-process` |
| Commands | Recordings, developers' tools |

Each agent has a folder of its own. Letters of Windows are proven on both computers, since both read the same pictures.

**3. Joining.** Engine loop, learning, the program, `run --overlay`, the site with the Rust reader. All books run on both computers.

**4. Trying it.** The owner plays with it on both systems, with a copy of the data folder. Then a second time with the real one, after a backup that LeafPeek makes itself.

**5. Switch.** Python leaves `main`; documents, install steps, site and release 0.4.0.

### Decisions that are the owner's

1. **Packages:** the list in `findings-packages.md`, shortened as the plan says.
2. **Programs in Python that embed LeafPeek, and extensions in Python.** Proposed: they end with 0.3. Plugins of others go on through the protocol, in any language, on a computer. A plugin in Python then needs the player's own Python, and a small kit that speaks the protocol.
3. **How players get it:** a ready-made program, signed or not. Signing costs about 220 dollars a year in all. Without it, Mac and Windows warn, and a Mac may ask for the Screen Recording permission after each update.

## Acceptance criteria

1. `git ls-files '*.py'` shows no file that a player's LeafPeek or the site's build needs. The release and the site load no Python, OpenCV or NumPy.
2. All answer books pass on the Mac, on Windows and, for what runs there, in a browser. Every difference stands in the list of wanted ones, which the owner has seen.
3. The list of the Python test files is complete: each covered, written again, or not needed with a reason.
4. **Speed in the browser:** on the 60 pictures of the measurement of 2026-12-27, at most half of Python's 48 ms on the owner's Mac. On the desktop no reader is slower than Python's.
5. **First visit:** the reader's files are at most 5 MB as sent.
6. A data folder of 0.1, 0.2 and 0.3 opens with all settings, records and sessions. After it was used, 0.3 opens the same folder again.
7. The rules check fails on a planted forbidden call in Rust and on a planted package that is not approved.
8. A fault made on purpose in each reader and each plugin leaves the rest running, on a computer and in the browser.
9. A computer without Python, Rust and Git can install and run LeafPeek by the README's steps, on a Mac and on Windows.
10. Memory after one hour of play is not above Python's.
11. Every trial of the owner's list passes on both systems.

## Risks

1. **Rare differences** that no stored picture shows. Against it: made pictures at each limit, and long random evenings played by both versions.
2. **Everything arrives at the end.** Against it: the trial first, books for each part, and a program that starts and reads by the end of part 2, though not all of it is there.
3. **The game changes** while two versions exist. A mend is then made twice.
4. **The frozen months.** Wishes wait; they are collected as items.
5. **YAML:** PyYAML reads `on` and `yes` as true and quotes in its own way. Files written by 0.3 are in the books, and strange ones written by hand.
6. **macOS** ties the Screen Recording permission to a program's identity. To be tried on a clean Mac before part 5.
7. **The rewrite costs much more than expected.** After part 1 the plan is measured against what was reached, and the owner hears it.
