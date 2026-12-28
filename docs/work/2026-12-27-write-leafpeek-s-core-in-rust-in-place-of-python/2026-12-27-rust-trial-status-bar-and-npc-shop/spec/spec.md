# Rust trial: status bar and NPC shop

## Capability changes

None. Nothing of it reaches a player.

## Problem

The epic's spec rests on three things that nobody has tried: that Rust can give Python's answers bit for bit where it matters, that it is fast enough in the browser, and how long such work takes.

## Goals

One call in Rust that does what `leafpeek.engine.analysis.analyse` does with the extensions of the status bar and the NPC shop alone: decide the interface's size, halve the picture where needed, find both panels, read every value, and give the same values, reasons, areas and unread parts.

## Non-goals

- The engine around it: state, events, learning, other panels, pictures in parts.
- Replacing anything in LeafPeek 0.3. The Python code is not changed.

## Design

### Packages in `rust/`

| Package | In the trial |
|---|---|
| `types` | What a reading, an area and an unread part are, as the answer book writes them. No more yet |
| `picture` | Pixels, colours, search, letters, resizing, matching |
| `reader` | Tables, size decision, status bar, NPC shop, pointer, remembered answers |
| `web` | One entry point for a worker: pixels in, JSON out |
| `dev` | The runner of the answer books, and the timing |

- `rust/rust-toolchain.toml` names 1.101.0. `Cargo.lock` is in the repository. `rust/target` is ignored.
- **Packages from outside:** `png` (only in `dev` and for the templates while building), `serde`, `serde_json`. No other one. `wasm-bindgen`, though approved, is not needed: three exported functions and about 50 lines of JavaScript pass bytes and JSON (`rust/web`).
- **Data** (letters, templates, tables) is read from where Python has it, at build time, and never copied.
- **A plain value** carries what Python hides in context: browser or not, letters of which system, the current picture, remembered answers. No global state.
- **No `unsafe`,** but for vector instructions if plain code is not fast enough, in one module of `picture`, with the plain form beside it and a test that both are equal.
- **Readers return errors.** `unwrap`, `expect` and indexing that can fail are not allowed in `picture`, `reader` and `web`, by clippy's own checks.

### The answer book

`tools/answers.py` writes it from Python. JSON, one line each, UTF-8.

- **First line:** `{"book": "analyse", "format": 1, "leafpeek": "0.3.0", "python": …, "numpy": …, "opencv": …}`.
- **Then for each picture:** `{"picture": <path below the root of the pictures>, "sha256": <of the file>, "browser": true|false, "letters": "crossover"|"windows", "scale": 1|2, "readings": {<reader>: {"value": …, "reason": …}}, "areas": {<name>: {…}}, "unread": […]}`.
- **Values:** objects by field name, lists for tuples, names for kinds. A float is written as `{"f64": "<16 hexadecimal digits>"}` of its bits, so that equal means equal.
- **Two books:** `made.jsonl`, over pictures that lie in the repository or are made by a script from its fixtures, goes into `rust/books/`. `kept.jsonl`, over the pictures of the data folder, stays there, below `rust-books/`, since it holds names. The list of the 120 pictures for the timing lies beside it.
- **A second kind,** `functions.jsonl`: for the hard functions (grey, halving, smooth resize, blur, normalised matching, percentile, brightness, `near`, `snapped`) inputs as base64 and outputs, with made cases at the limits.

The runner says for each picture what differs, by reader. For pictures of the data folder it prints counts and picture numbers only, never a value.

**How sharp the books are** is asked by two tools for developers. Neither is part of the tests, and both end with 0 whatever they find.

- **`tools/answers_strength.py`** changes one number or comparison of Python's source at a time and says which changes the books do not notice. With `--search` it looks for pictures that do.
- **`tools/rust_faults.py`** does the like in Rust's own source: numbers, uses of named numbers, comparisons, `Some(…)` given as `None`, and conditions left out. It plants all faults in a copy, each behind a number, builds once and runs the program once for each. A place that no case comes to is told apart from one whose fault is not noticed. `python tools/rust_faults.py shop scale:95` tries one file, or one line.

### Where OpenCV differs from itself

The books are written on the PC. On 2026-12-27 the Mac's Python repeated them: all 566 whole answers were equal, and so were 256 of the 357 single ones. The other 101 differ although both have OpenCV 5.1.0, since it calculates with other instructions on each processor. So nobody can equal both.

| Function | Largest difference between the two computers, for the same input |
|---|---|
| `resized` | 1 of 255 |
| `drawn_badge` | 3 of 255 |
| `matched` | 0.00006 |
| `correlated` | 0.000031 |
| `blurred` | 0.00002 |

- **`correlated`: the book's number, rounded, must be Rust's.** It counts fitting pixels, so the true answer is a whole number.
- **For `resized` and `drawn_badge`** Rust may differ from the book by as much as the two computers do, and no more. The runner has the limits in one table.
- **`matched`: up to 0.00012.** Checked on 2026-12-27 against a calculation in 64 bits: over a nearly flat picture OpenCV itself is 0.00011 from the true value, on both computers, since it goes by way of a Fourier transform in 32 bits. Rust adds whole numbers. Where a badge is found (scores over 0.9), OpenCV was at most 0.0000003 from the true value.
- **`blurred`: up to 0.00005 of 255,** about three of the smallest steps of a 32-bit number there. Rust equals the browser's OpenCV 4.11.0 in 96 of 100 cases; the two computers' 5.1.0 differ from it by this much.
- **All others** must be equal to the last bit, and every whole answer too.
- **A score right at a limit** can fall on the other side in Rust, as it can between two computers with OpenCV. The review of 2026-12-27 made such pictures: a badge at 0.97 within 0.0000002, and an enlarged one at 0.79 within 0.00005. The reason then differs (`unreadable`, `another_scale`, `display_mode_unknown`); a wrong value was not seen. So "every whole answer" means every one whose score is not that near.
- **How near the owner's pictures come:** `rust/web/measure/measure.py limits` prints the smallest distance. In 1,305 kept pictures of the Mac it was 0.0025 at 0.97 and 0.0030 at 0.79.
- **Two places with the same score:** Rust takes the first, from the top. Python takes the one that OpenCV's rounding favours. This needs two equal badges in one picture.
- **A picture with no height or width:** Python fails on a division by 0 and says `failed`; Rust says `display_mode_unknown`. No such picture reaches a reader.

### Remembered answers

Python's rule counts Python's object sizes. The trial does not repeat it: it compares answers without remembering, and times both ways, with a simple rule of its own (by the pixels' bytes, up to a number of bytes).

### Timing

- **Pictures:** the 120 of the measurement of 2026-12-27, in runs that follow each other.
- **Four ways:** desktop and browser, each with and without remembered answers; whole pictures, and the steps size, search, status bar, shop.
- **Python and Rust alternate** in one run on the same computer, one thread, five rounds, median of the rounds. On the Mac and on the PC.
- **The WebAssembly file's size** as sent, compressed like the site's files.

## Acceptance criteria

1. `made.jsonl` passes on the Mac, on the PC and in the browser, with no difference. `functions.jsonl` passes there too: with no difference, but for the five functions under "Where OpenCV differs from itself". Rust itself gives the same answers in all three places.
2. `kept.jsonl` passes with no difference on both computers. Each computer has its own pictures.
3. Without remembered answers a whole picture takes in the browser at most half of Python's time, on both computers.
4. Without remembered answers a whole picture takes on the desktop no more than Python's time, on both computers.
5. The size of the WebAssembly file is known, and of what it consists.
6. Six faults planted in the Rust code, one in each of size, search, status bar, shop, pointer and letters, each make a book fail.
7. `leafpeek check-rules` reads `rust/`: it fails on a planted call that reads another program's memory, on a planted network call, and on a package that is not on the approved list.
8. The time that the work took, by agents and by the clock, is written down for each reader, and from it an estimate for the epic with its assumptions.
9. The PC's virus scanner as it is lets the program run, or what it said is written down.

## Risks

- **Pictures kept on the two computers differ,** so a fault can show on one alone. Both run.
- **The shop pulls in much:** pointer, slots, letters and names, about 2,500 lines. That is wanted; the base serves all later readers.
- **Equality at a limit:** a score that is only nearly equal can decide differently on a picture that nobody has. The margin over all pictures says how near that is.
