# Spec: answer books of two plugins, recorded from the Rust version

"The kit's spec" is that of `2026-12-29-leafpeek-s-own-plugins-are-written-with-the-same-kit-that-other-developers-get-apart-from-the-core-and-not`. Its section 13 describes the form of these books. A **book** is a file of
messages and of what was answered to each. A **run** is one evening of play in it: a plugin that starts, gets messages, and ends.

## Capability changes

None. No player notices anything.

## Problem

The Progression Tracker and the Market Analyzer will be written anew in TypeScript. Only answer books can show that they still count and price the same, and two have gaps:

- **Progression Tracker:** `rust/books/tracker.jsonl` has 91 runs of the whole plugin, with 332 events in 2,541 steps. It is in the form for single functions (`rust/web/src/proof/tracker.rs`): states as changes, a click as a word, a drawing cut into its parts. No other program can be handed that as messages.
- **Market Analyzer:** its books were written by the Python version, 0.3.0. They hold no `to_sell`, `dragged_item` or `character_info`. The comparison even leaves out what came later: the tables of shops without a seller's name (`rust/market/src/proof/evening.rs`, `in_form`) and the field `follows` (`rust/dev/src/evenings.rs`, `without_follows`).

## Goals

1. A book of the Progression Tracker: its 91 runs as messages, and made-up evenings with each of the 12 kinds of events that its `plugin.yaml` asks for.
2. A book of the Market Analyzer: "To sell", a dragged item, "Character Info", shops without a seller's name, and shapes that follow a row, with the database's rows that changed.
3. A command that writes both anew, and a comparison in the normal test run.
4. A list of which planted faults the books notice, and which they do not, with the reason.

## Non-goals

- **No plugin changes.** A fault found in one is reported, and its case stays out of the book.
- **The inner books stay:** `market-store`, `market-visits`, `market-held`, and the counting rule in `tracker.jsonl`.
- **Nothing is compared in TypeScript yet.** That is the kit's item.
- **No recording is read.** All names are made up.

## Design

### The form

One JSON object a line, packed with gzip. It is the form of `quester.jsonl` and `debugger.jsonl` (`rust/dev/src/small_plugins.rs`), with more fields.

| Field | When | What |
|---|---|---|
| `book`, `format`, `leafpeek` | first line | "plugin tracker" or "plugin market", 1, and the version that gave the answers |
| `runs`, `messages` | first line | how many follow. Where they do not match, a part is missing, and it is no book |
| `run` | every line | the run's name |
| `web` | a run's first line | whether the plugin runs in a web page |
| `date` | a run's first line, and where it changes | the date and time with its zone, as the Tracker asks for it |
| `clock` | where it is not the message's own `time` | seconds since 1970, as the Market Analyzer asks for it |
| `laid` | before the message | files that somebody else put into the plugin's folder: a text, null for one taken away, `{"folder": true}`, `{"bytes": hexadecimal digits}`, or `{"database": {"schema": [statements], "rows": {table: [rows]}}}` |
| `given` | every line | the message, as the host sends it to this plugin: a state has only the values that its `reads` names |
| `answer` | every line | the drawing that came back, or null when none did |
| `files` | where one changed | each text file whole, null for one that is gone |
| `database` | where it changed | for each table the rows that are `gone` and `new`, each with its number first |
| `log` | where something was said | the lines for the plugin's log |

- **`given` of a state and `answer` may hold changes only,** as in the two books above: `{"~": {name: change}, "-": [names that are gone]}`.
- **Every `hello` starts the plugin anew,** on the folder as it is. So one run can hold LeafPeek being started again.
- **Neither plugin ever sends more than one message back.** Writing fails if one does, so that nothing is lost in silence.
- **`laid` is new** beside what the kit's spec says. There `files` is both what lay there at the start and what changed. At a `hello` both happen, so they need two names.

**What counts as the same:**

- The values, so 1.0 is 1. The order of an object's fields is free.
- Of a `.json` file the value, of a `.jsonl` file the value of each line, of the database its rows, and of any other file the bytes.
- Where a file cannot be written or opened, the notice has the system's own words in it ("Is a directory"). A plugin in another language need not have the same.

### The messages are the host's

They are made by the host's own functions (`rust/types/src/protocol/send.rs`) from the core's own types, so no field can be missing or have another name. The 91 old runs are completed in the same way: what an old message left out gets the value that the host sends for "nothing".

**The engine's own rules make each state and event** (`rust/dev/src/played/seen.rs`): an evening says only what a picture shows. So the world never counts as visible, the channel only while the window "Change Channel"
shows it, and a change of either comes with its event. A test gives every state to a core once more and compares.

**The 91 runs are the exception.** They are those of Python's tests, and some of their messages come from no host. They stay, since their answers are known from before.

**A click has to hit something.** `write-played` refuses a click, a search or a turned page whose place the last drawing does not have, unless the evening says that it is meant.

### What is played

- **Tracker:** hand-written evenings for each kind of event and each way out of a session, and long ones made by chance with a fixed seed: hours of play with fights, deaths, drops, the inventory shown and scrolled, shops, breaks and restarts.
- **Market Analyzer:** the situations of `rust/market/tests`, as messages alone. Prices come from shops that the same run saw before, not from rows written into a database.
- **The older evenings of the market:** 222 of the 223 in `market.jsonl.gz`, as messages of today, 70 of them with the database that they began with. One is left out: its price of 2 to the power of 70 is no number that a reader gives or that Rust holds.
- **What cannot be saved or opened:** a folder in the place of the session's files, or of the database.

### Writing and comparing

- `leafpeek-dev write-played [tracker | market]` writes them into `rust/books/`.
- `leafpeek-dev played <book>` compares, and is one line more in the list of `cargo dev test`.
- **A test writes each book anew in memory** and compares it with the file, so that a run cannot change unnoticed. It takes LeafPeek's version from the file, so a release changes nothing.

### Faults

`leafpeek-dev faults --package tracker --book played:tracker-played.jsonl.gz` and the same for the market's newer files. Where a fault is not noticed, a case is added, or the reason is written down in `rust/books/faults-played.md`.

## Acceptance criteria

1. Each of the 91 runs is in the Tracker's book, and the drawings are those that `tracker.jsonl` has.
2. Each of the 12 kinds of events is in the Tracker's book, and `whereabouts_changed` in the market's.
3. Every message in both books is one that the host can send: each value reads back as the core's own type and is written the same again.
4. The market's book holds `to_sell`, `dragged_item`, `character_info`, a shop with `seller` null whose rows come into `unnamed_rows`, and shapes with `follows` for a row and for a description.
5. Writing twice gives the same bytes, and those of the files in the repository.
6. `cargo dev test` compares both, and fails when one answer in a book is changed.
7. For every planted fault in `rust/tracker/src`, and in the market's files for the newer parts, `faults-played.md` says noticed, or why not.
8. Both files together have less than 4 MB. The limit was 2 MB. Another program cannot play the older evenings of the market in their own form, and only they hold the map, the paging of the newest listings and many prices at once. They are worth 2 MB more.
9. No name in them is a real player's.

## Risks

- **A wrong answer becomes the rule.** The books say what Rust answers, not what is right. So each new evening is read by eye where it decides something, and what looks wrong is reported.
- **A difference between systems.** Whatever takes a sine or a logarithm can differ in its last digit. The books use none beside what the plugins use, and the older books hold those on Windows already.
- **Size.** Whole drawings are large. The changes and gzip keep them small.
