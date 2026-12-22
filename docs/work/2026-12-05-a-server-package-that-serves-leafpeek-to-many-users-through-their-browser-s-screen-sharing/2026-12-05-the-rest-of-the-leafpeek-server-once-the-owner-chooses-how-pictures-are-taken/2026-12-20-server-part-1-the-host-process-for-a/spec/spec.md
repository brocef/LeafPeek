# Spec: server part 1, the host process for a server

This spec makes the parent's design exact for part 1. "The parent" is the parent item's spec (`../spec/spec.md` from this item's folder).
Its message table, its criteria 1 to 7 and its decisions stand. Where today's code made a point of it wrong or impossible, the smallest
change was taken; **Assumptions** lists each one.

Lines are those of commit 7c7e73b0. "Measured" means tried on 2026-12-22 on the owner's Mac with this branch, by scripts outside the
repository.

## Capability changes

Changed: `host/process`. A program that drives `leafpeek host-process` can also:

- say "the last picture again" without sending its bytes;
- start in **checking mode** (pictures are read and no plugin runs) and start the plugins later;
- ask for an answer to each display message;
- learn which kind of message a problem is about.

A player's logs no longer say anything about the operator's computer.

Changed taxonomy: the term `host-process`, whose description lists what goes in and out. No new term. A player sees nothing new yet.

## Problem

The server (parts 3 and 4) will run one `leafpeek host-process` for each player. Today:

- **No "again".** The kinds taken are `P`, `M` and `G`; any other ends the process with code 2 (`leafpeek/host/process.py:162-186`).
  `PushInput.submit` already takes `again` (`leafpeek/engine/inputs.py:183`), but no message reaches it.
- **Plugins start at once.** A plugin whose saved `started` is on is on from the moment it is made (`leafpeek/host/plugins.py:552`), and
  the host's first step starts it (`plugins.py:700-709`).
- **No answers.** An `M` that was taken gets no answer, and one refused gets an `E` that names nothing (`process.py:168-172`).
- **The logs describe the operator's computer.** The first two lines of `core.log` are Python's version, the system's version and
  processor, and two full paths (`leafpeek/host/logs.py:61-66`, `leafpeek/host/host.py:167`, `181-184`). Section "Logs" has the rest.
- **The operator gets less than the player.** Only warnings and errors go to standard error (`process.py:283-284`), so the line with the
  versions is in the player's log and nowhere else.

## Goals

1. The parent's criteria 1 to 7 hold, made exact below.
2. A program that drives `host-process` today, and knows nothing of this, goes on working without a change.
3. Nothing sent in, whatever it holds, ends the process or stops it answering, except what already ends it today.
4. No text LeafPeek writes for a player tells about the operator's computer, and the operator loses nothing.
5. The later parts add kinds of messages without changing any of this.

## Non-goals

- Everything in Node; areas and halved pictures (part 6a); kept pictures (part 9); the message `B` (the font-set item).
- Limits on how much is sent, and time limits on answers: the session service's (parts 4 and 5).
- What a plugin itself writes or draws. The operator chooses the plugins. "Logs" says what is still replaced in it.
- The logs of `leafpeek run`, `browser-app` and `overlay`: they are the player's own computer's, and stay as they are.
- Any change in `leafpeek/platform/` or to the dependencies. None is needed.

## Design

### 1. The messages

Framing is unchanged: 4 bytes of length, 1 byte of kind, the content; at most 64 MB (`process.py:34`, `48-61`).

**An `ask` number** is a JSON whole number from 0 to 9007199254740991 (2^53 − 1, the largest that JavaScript holds exactly). `true`,
`5.0`, `1e3`, `-1` and `"5"` are not `ask` numbers.

**Coming in**

| Kind | Content | Taken when | Answer when taken | Otherwise |
|---|---|---|---|---|
| `P` | a PNG, as today | always | none | `E` about `P` |
| `R` | nothing: 0 bytes | the last `P` was taken | none | `E` about `R` |
| `M`, plain | a JSON object as today | the host takes it | none | `E` about `M` |
| `M`, asked | `{"ask": n, "message": …}`, exactly these keys | always | `D`, whether the host takes the message or refuses it | `E` about `M` |
| `S` | `{"ask": n}`, exactly this key | while checking | `D`, `taken: true` | `E` about `S`; nothing changes |
| `G` | as today | always | `G`, as today | `G` with a `problem`, as today |

**Going out**

| Kind | Content |
|---|---|
| `D` (new) | `{"ask": n, "taken": true}` or `{"ask": n, "taken": false, "reason": text}` |
| `E` (two new keys) | `{"problem": text}` as today, with `"about": "P"`, `"R"`, `"M"` or `"S"`, and `"ask": n` when the refused message had a valid one |
| `V`, `G` | as today |

**Telling an asked `M` from a plain one.** An object that has the key `type` is plain, whatever else it has. One without `type` that has
`ask` or `message` is asked. Every display message the host takes today has a `type` (`host.py:293-305`), so no message that works today
changes its meaning. That includes a click that carries an `ask` of its own, which is taken today, without an answer (measured).

**What is wrong with an asked message, and which answer it gets**

- `message` is there but the host refuses it, whatever it is (`null`, a list, an unknown plugin): `D`, `taken: false`, the host's reason.
- `message` is missing, or there is another key: `E` with the `ask`.
- `ask` is missing or not an `ask` number: `E` without an `ask`.
- The content is not JSON, or is nested more than 100 deep: `E` without an `ask`.

The same rules hold for `S`, which has no `message`.

**Long reasons.** The host's refusals quote what was sent (`host.py:305`, `318`), which can be megabytes from a browser. The `problem` of an
`E` and the `reason` of a `D` are cut after 1,000 letters, ending in ` … (cut)`.

**What ends the process** is unchanged: a length of 0 or over 64 MB, input that closes in the middle of a message, an unknown kind. The `E` written just
before has no `about`, since no known kind was read.

**Early, late and repeated messages**

- Before the first picture: `R` gets `E`; `M`, `S` and `G` are taken.
- After the host began to stop: dropped without an answer, as today (`process.py:213-217`).
- A second `S`, or an `S` to a process started without `--checking`: `E` with its `ask`, and nothing changes.
- The same `ask` twice: each message gets its own answer. The process remembers no `ask`.

### 2. A program that drives it today

- It sends no `R`, `S` or asked `M`, so it never gets a `D`.
- Its messages are taken and refused exactly as before. An `E` has one more key, `about`; `problem` is where it was.
- Without `--checking`, plugins start as today.
- What it may notice: the log texts of section 6, three more lines on standard error at the start, a refusal's text cut after 1,000
  letters, and a time zone that cannot be used now stops it at the start (section 7).

Kept by the existing `tests/test_host_process.py`, which must pass without an edit to any existing test, and by criterion 7.

### 3. Checking mode

`leafpeek host-process --checking FOLDER`; in Python, `Host(checking=True)`.

**What runs:** the engine, the readers and helpers, the host's own thread, the core's log, the settings files, and the views.

**What does not:** no plugin is started or subscribed to events. A plugin is **held**: its `on` is false whatever its saved `started` says,
and `turn` leaves it so. So no plugin gets an event, a click or a state, and none writes anything: the folders `plugin-data/` and
`logs/plugins/` do not exist yet in a new player's folder. (A plugin's data folder is made when it starts, `plugins.py:217`; its log at
its first line, `logs.py:141-145`.)

**What the view says:** what it says today for plugins that are off: `on` false, `problem` empty, nothing drawn, with `started` and
`shown` as saved. No new key: the parent keeps `V` as it is, and the session service knows from `D` whether it is checking.

**What is sent before Start**

| Message | While checking |
|---|---|
| `setting`, `text_size` | saved and in the view at once, as today |
| `turn`, or `setting` of `started` | saved; the plugin stays held; Start goes by what is saved then |
| `click`, `input`, `page` | taken and dropped, as today for a plugin that is off (`plugins.py:664-667`) |

**Start.** `S` puts "start" in the same queue as the display messages (`host.py:306`), then `D` is written. So a `turn` sent before `S`
counts. `D` means "taken, and in order", as for `M`; the plugins show as on in a view soon after.

When the host's thread reaches it, every held plugin is let go, and those whose saved `started` is on are turned on. All of them are
subscribed to events there, together, before the first program is started (starting one takes time, and the others would miss events
meanwhile). So each gets every event from Start on and none from before.

**A click sent right after `S` can be lost.** It is handled in the same step, before the plugin's program was started, and a click for a
plugin with no program is dropped, as today (`plugins.py:664-667`). A page has nothing to click until the plugin has drawn.

**What a plugin knows of the time before Start:** its first state holds the values as they are then, the same as for a plugin turned on in
the middle of play today. It gets no event for them, so no EXP or sale from the check step is counted.

"Start" cannot come from a player: `Host.send` refuses any `type` it does not know, and the queue's entry for it is not a message.

### 4. `R`, the last picture again

- **Which picture:** the pixels of the last `P`, if it was taken.
- **How:** `PushInput.submit` returns the pixels it took (today it returns nothing). The process keeps them, and `R` gives them to
  `submit(pixels, again=True)`. The picture is not unpacked again: for a 6.1 MB picture of 2560 × 1440 that is 41 ms saved each time; the
  copy that `submit` makes took 0.2 ms (measured).
- **Memory:** one unpacked picture for each player: 11 MB at 2560 × 1440, 48 MB at the largest size accepted.
- **Its time** is the moment `R` arrives (`inputs.py:189`). So the values shown stay current, and "no pictures" is not reported while an
  `R` comes at least every 3 seconds (`LOST`, `inputs.py:24`).
- **When there is none:** `E` about `R`. That is so before the first `P`, and also **after a `P` that was refused, until the next one is
  taken**.

**Why a refused `P` clears it.** The parent says "the last observation handed to the engine". After a refused `P` that is an older picture
than the one the sender means. The code also takes such a repeat for a new look at the game: `submit` counts the refused picture before it
unpacks it (`inputs.py:187-191`), so the repeat's number no longer matches what the engine read (`inputs.py:221`). Measured: `P`, a refused `P`,
then the first picture with `again=True` gives an observation with `again` false, which could confirm a misread. With the `E`, it cannot happen here.

**Why nothing is counted twice.** All of this exists and is tested; `R` only reaches it:

- The engine marks the observation `again` only if it read that very picture; a repeat of one it never read is that picture's first
  reading (`inputs.py:170-174`, `221`).
- A repeat neither confirms nor counts against a held change or a different name (`leafpeek/engine/state.py:244`, `284-285`). An accepted value read again is
  equal, so there is no event (`state.py:301-302`).
- Gain messages: lines equal to the last ones are not new (`leafpeek/helpers/gains.py`, "Exactly the lines of the last picture").
- Plugins get `new_picture_time`, which a repeat does not move (`leafpeek/engine/loop.py:211-212`). The Market Analyzer goes by it for shop visits, sales and
  verdicts (`leafpeek/plugins/market_analyzer/main.py:191`, `339`).

### 5. Matching answers

- **Order.** One thread reads and handles messages one after the other (`process.py:210-217`), so answers come in the order of the
  messages. The `ask` is what to match by: views, and an `E` about a picture, come in between.
- **Nothing waits inside the process.** It keeps no list of questions. `Host.send` and Start only put an entry in a queue, so no answer
  waits for a plugin, a disk or the host's own thread.
- **A slow answer** can only be waiting behind messages sent before it (a large picture took 41 ms to unpack).
- **A lost answer** (the process ended or was stopping) is the asker's to give up on; the parent sets 5 seconds. The next message is
  handled the same whether or not anyone still waits.
- **The one thing that blocks** is as today: a caller that stops reading the output blocks the writes, and closing it ends the process.
- **`taken: true`** means the host took the message, not that a plugin acted on it.
- **The answer to a `G`** whose page cannot be found or read, whatever the reason, quotes the error, which can hold its full path. It is cleaned as section 6 says, and
  the operator gets a warning with the whole error, once until the error changes. A plugin that does not exist is refused with a text of at most 1,000 letters, not
  cleaned: it holds only what was sent.

### 6. Logs

**What a player could be shown today that tells about the operator's computer.** Found by reading every log call in `leafpeek/` that a
host process can reach, and by running one with plugins that fail.

| Where | What it tells | Code |
|---|---|---|
| `core.log`, first line | Python's version; the system's name, version and processor | `logs.py:61-66` |
| `core.log`, second line | full paths of the settings and of the player's folder | `host.py:181-184` |
| `core.log`, each crash and forced end of a plugin | the full path of the plugin's log | `plugins.py:609`, `763` |
| `core.log`, a plugin that cannot be used | the path of the operator's `--plugins` folder | `plugins.py:126`, `131`, `134` |
| `core.log`, the plugin's log, and the view's `problem` | the path of the command that could not start | `plugins.py:712`, `756`, `762` |
| `core.log` and the view's notices | the path in a settings file's error | `leafpeek/host/settings.py:435`, `545`, `579` |
| `core.log` | the path in "the log … cannot be written" | `logs.py:161`, `173` |
| `core.log`, damaged or unreadable learned items | their full path | `leafpeek/tables/seen.py:81-88`, `219` |
| `core.log`, every traceback | paths of LeafPeek, Python and its packages; Python's version inside those paths | `logs.py:84-87` |
| `core.log`, an error from OpenCV | its version, and a path of the computer that built it: `OpenCV(5.1.0) /Users/runner/work/…` | any `log.exception` |
| the view's notice, and the Debugger's panel | the text of the engine's error, with the same paths | `loop.py:314-317`; `host.py:350` |
| a plugin's log, its own lines | paths in the plugin's tracebacks | `plugins.py:478` |
| the `problem` of the answer to a `G` | the full path of a page that cannot be read | `process.py:179` |

A path can hold the operator's user name (`/Users/name/…`). No line holds the computer's name or a network address: nothing in the host
process asks for them, and it opens no port.

**The rule.** One object, `Hide`, in a file of its own (`leafpeek/host/hide.py`), turns a text into what a player may see. `leafpeek host-process` always uses
it (`Host(hide_computer=True)`); every other host has none and writes what it writes today.

*Step 1, known folders, in every line.* Each known folder, where it stands as a whole folder in a path, is replaced by a name:

| Folder | Written as |
|---|---|
| the player's folder | `<folder>` |
| each `--plugins` folder, in order | `<plugins>`, `<plugins 2>`, … |
| the installed `leafpeek` package | `leafpeek` |
| Python's own folders and its packages' folders, and the Python program | `<python>` |
| the home folder | `~`, as today |

The longest folder is replaced first. Each is looked for in every form it can arrive in:

- as given, and with its links resolved; on a Mac also with `/private` or `/System/Volumes/Data` before it, or without, and with
  `/System/Volumes/Preboot/Cryptexes/OS` or that and `/private`, which macOS names in the error of a library that it cannot load;
- **with the home folder already written as `~`**, since `logs.shown` shortens a path before `Hide` sees it;
- with either kind of slash, and with backslashes doubled (as Python quotes a Windows path in an error);
- in capitals or not, since Macs and Windows do not tell them apart;
- with its letters escaped as Python, JSON or an address writes them, also when the text around it was quoted more than once;
- **right after what only looks like a letter or a longer path**: a line break, tab, space or emoji that quoting wrote out (`\n`, `\x1b`, `\u2028`, `%0A`), a colour code,
  as itself or written out (`ESC[35m`), and a way up (`../..`). One rule in the code says this for steps 1 and 2. Inside a longer path (`/x/data/17`) a folder stays.

Found while building, and added:

- **The person's own folder that a known folder is in** (`/Users/x`, `/home/x`, `C:\Users\x`) counts as a home folder too: the launcher gives the
  process a `HOME` of its own, while Python and LeafPeek may be in the operator's.
- **A folder beside a known one** (`/data/17(1)`, `/data/17-old`) is not taken for it. After a space it cannot be told: `/data/17 old`.
- **Python's version, and the system's name that stands after it**, go from every path in a known folder, in every line: `<python>/lib/python`,
  `<python>/x.cpython` (from `x.cpython-314-darwin.so`), `x.cp`, `config`. Names that packages gave their files otherwise stay, also when they name a system.

Not used: a folder that is the whole disk (`/`, `C:\`), and `/usr` or `/usr/local` when Python is installed there, since much else is too.

**It must take time in proportion to the text, whatever the text is**, since a player's words can be quoted in a line. So the text is read
once from left to right, and every search either ends within a fixed number of letters or moves the reading on past what it searched.

**Only the start of a long text is read**, since Python runs no other thread during a search. `Hide` itself sets the limit, so no caller can forget it: 2,000 letters of a
text for a view, an event or an answer, 8,000 of a log's message, 40,000 of a traceback. What is left ends in ` … (cut)`.

- Names are shorter than folders, so the end of what was read can come into view. A little more than the limit is read, as much as the longest known folder can take in its
  longest form, so that a folder that begins before the limit is seen whole. One that goes past the limit is left out.
- Of a plugin's line that was already cut at 8,000 bytes, as much is left out at its end, for the same reason.
- Standard error has the whole text.

*Step 2, anything else, only in LeafPeek's own lines* (all of `core.log`, and the lines in a plugin's log that start with `LeafPeek:`), in
the view's texts, and in the answer to a `G`:

- An absolute path of two parts or more keeps only its last part: `/opt/x/run` becomes `…/run`. Windows drive and network paths count, and
  so does one that starts with `~/`.
- **Where a path starts** is found wherever it stands: after a space, `'`, `"`, `=`, `[`, `(`, `:`, `file://`, or a written-out line break or colour code (step 1). Quotes are never paired from the
  start of the text, since an apostrophe in a plugin's title would then pair with the quote before a path.
- **Where it ends:** with a quote before it, and no space between, at the next quote of that kind that no letter or slash follows (so `"/opt/o'neil/x"` and
  `'/opt/my name/x'` are whole), or at the end of the line when there is none. Without one, at a space or a closing sign.
- A folder that holds a known folder, or a person's own folder (`/Users/x`, `/home/x`), is written `…`: its last part is a name.
- `OpenCV(5.1.0)` becomes `OpenCV`, and `python3.14` in a path becomes `python`.
- Left alone: words with a slash in them (`HP/MP`, `3 / 4`, `settings/core.yaml`), and web addresses (`http://`, `https://`, `ws://`, `wss://`), also right after a written-out line
  break or quote. So a Windows path without a drive that begins like one and goes on with `/` (`\nas/x`) stays too.

**This is a second net, and no promise.** An unquoted path with a space in it, in no known folder, cannot be told from words: `/opt/my name/x`
without quotes becomes `…/my name/x`. The same holds for a path right after a letter (`x/opt/name/run`), which looks like `HP/MP`.
What is promised is step 1: the folders the operator gave, and those LeafPeek and Python are in.

*Step 3.* The first line is only `LeafPeek 0.1.0 started`. The line with the two folders is left out.

LeafPeek's own version stays: a player needs it to report a problem.

**Where in the code.**

- `Lines.format`, the one place where every line of every log becomes text (`logs.py:77-90`). The start of the message is cleaned before it is cut to
  2,000 letters, so that no half of a path is left, and the start of the traceback after it.
- `Host.view()`, for the texts of `notices` and `notice`, and each plugin's `problem`.
- `Running.step`, for the text of a `problem` event on its way to a plugin, since the Debugger draws it (`plugins.py:716-720`).
- `Process.handle`, for the `problem` of the answer to a `G`.

An `E` and a `D` are not cleaned: their texts are LeafPeek's fixed sentences and what the player sent, and never an error of the system.

**A plugin's own lines** get step 1 only. The parent says they are the plugin's own; their words stay, and only folders the operator can look up
are renamed, so a traceback still names file and line.

**The operator still has everything.** Standard error is not cleaned:

- every warning and error, with its whole traceback, as today;
- new, at each start: the full first line, the line with the two folders, and one line that says which folder each name stands for. With
  that, a plugin's own lines can be read back in full.

The formatter must not store a cleaned traceback in the log record: Python keeps the text there and standard error's handler would reuse
it (`record.exc_text`, `logs.py:84-85`).

**How a new leak is found later.**

- *By construction:* a new log call goes through `Lines` like the others, so an unknown path in it is shortened by step 2.
- *A test runs a real host process* whose folders all have a marker in their names, and makes it fail in many ways. It then looks in every
  file under `logs/` and every text of the views for the markers, any absolute path (by a pattern of the test's own), and the versions of
  Python, the system and OpenCV.
- *A test reads the source* for whatever asks about the computer (`system_details`, `sys.version`, `sys.version_info`, `socket.gethostname`, `getpass.getuser`,
  and OpenCV's and NumPy's `__version__`) and compares the places with a list. A new use fails until somebody adds it with a reason.

### 7. The time zone, `TZ`

**What uses local time in a host process today:** the time of every log line (`logs.py:55-58`); the Progression Tracker's `started` and
`ended` (`leafpeek/plugins/progression_tracker/main.py:36`, `255`); the name of a damaged settings file kept as a copy (`settings.py:533`);
when an item was learned (`leafpeek/tables/seen.py:28`). Plugins get the host process's environment (`plugins.py:232`), so also `TZ`.

**What works already.** Python reads `TZ` as it starts. Measured with `TZ=Asia/Tokyo`: the log's lines have `+0900`. So a good value needs a
test and a sentence in the documents, not code.

**Other values** (measured on the Mac):

| `TZ` | Today | From now on |
|---|---|---|
| unknown (`Nowhere/Bad`), empty, `:/etc/passwd`, `../../etc/passwd` | UTC, silently | the same |
| a rule instead of a name (`AAA-14:00`) | used | the same |
| 24 hours or more from UTC (`XXX-24`) | Python raises an error at every use: **no log is written at all** | it does not start: code 2, a sentence on standard error, nothing written in the player's folder |

The check asks Python for the local time now and in each of the next 12 months, before anything else is made. Falling back to UTC inside the
program was not chosen: it needs `time.tzset`, which only `leafpeek/platform/` may use (`tests/test_os_boundary.py:41`).

**What it cannot protect against.** The system reads `TZ` before LeafPeek's code runs, and a value that is a path makes it open that file. So the
program that starts `host-process` must pass only a name it knows, as the parent's session service does. `docs/displays.md` says so.

**On Windows** there is no `time.tzset` in Python. Microsoft's page on `_tzset` (learn.microsoft.com, C runtime library reference, looked up on
2026-12-22) gives the form `tzn[+|-]hh[:mm[:ss]][dzn]`, for example `GST-1GDT`, always with the United States' rules for summer time, and the
system's own time zone when `TZ` is not set. It says nothing of names such as `Asia/Tokyo`: they are not in the documented form, and what
Windows does with one was not tried. So `TZ` with such a name is not supported there: leave it unset. The start check runs there too.

### 8. What later parts build on

- **`B` (font-set item).** One function reads a JSON message with an `ask` and says which keys it must have, and one writes `D` or `E`; `B`
  uses both. Two texts disagree and the font-set item must choose: the parent wants an `ask` in `B`, while part A's comment of
  2026-12-21 makes every key optional and ignores unknown ones. Either fits: a `B` with an `ask` gets a `D`, one without gets none. The host
  process must know `B` before a server sends it, since an unknown kind ends the process.
- **Part 3 (the launcher).** `TMPDIR` inside the account's folder comes out as `<folder>/…`, and `HOME` there as `~`, with nothing to do. Code 2 before the
  first view means a bad argument or `TZ`: starting it again does not help. Standard error must be read all the time; a full pipe there
  stops the threads that log.
- **Part 4.** After a restart, `S` may come before any picture. The first picture of each share must be a `P`: the host process cannot
  know that a share is new, and an `R` would repeat the old share's picture.
  - After a picture that the session service refused itself (too large, too soon), it sends no `R` until a `P` was passed on: the host
    process never saw the refused one, and would repeat an older picture than the page means.
  - After an `E` about `P` or `R`, it asks the page for a whole picture. The parent only logs such an `E`; a game that stands still
    would then show "no pictures" after 3 seconds, since the page goes on saying "again".
- **Part 6a.** The process keeps "what `R` repeats" in one place, set when a picture is taken and emptied when one is refused; 6a puts the
  rebuilt picture and its areas there. Part 9's "the picture read last" can use the same.
- **`web-controls`** (at qa, not on main) does not get in the way. Its `control` message goes to the page's server only, and its own test
  checks that `host-process` refuses it, which stays so. In `logs.py` it changes only `where`, which this part does not touch.
  Both change `docs/displays.md`, in different sections. Whichever is merged second runs both test files.

## Assumptions

For the owner or the orchestrator to correct. The first three matter most.

1. **After a refused `P`, `R` gets `E`** instead of repeating an older picture (section 4). The parent's wording would let a repeat count as a
   new look.
2. **The view, the `problem` event and the answer to a `G` are cleaned too**, not only the logs (section 6). The parent speaks of logs, but
   the same texts, with the same paths, are on the player's page.
3. **A plugin's own log lines have known folders renamed.** The parent says those lines are the plugin's own. Without this, each traceback of a
   plugin shows where the operator installed Python and LeafPeek.
4. **A `TZ` that Python cannot use stops the start** (section 7). Today such a process runs without logs.
5. **An asked `M` without `message` gets `E`.** The parent's table can be read as `D`; its rule "exactly the keys its layout names" says `E`.
6. **`D` for `S` is written once Start is queued**, not once each plugin's program runs. A plugin that cannot start shows it in its `problem`, as today.
7. **The `E` that ends the process has no `about`.**
8. **Hiding has no switch:** every `host-process` hides, as the parent's criterion 3 has no condition. A developer who runs it by hand finds the
   full lines on standard error.

Noticed, and not part of this item:

- A plugin's **panel** can show an error's text, path included (the plugin library draws `TypeError: …` when drawing fails). Panels are the
  plugin's own, so they are not cleaned.
- `PushInput.submit(…, again=True)` after a refused picture is a new look for any Python program that does this (section 4).

## Acceptance criteria

Each is a test unless it says otherwise. "The process" is a real `leafpeek host-process` started by the test.

**`R`** (parent 1)

1. With an engine input read by the test: after `P`, then three `R`, each sent once the one before was taken, the input gives one observation with
   `again` false and three with `again` true, with equal pixels and rising times.
2. `R` before any `P`, `R` with one byte of content, and `R` after a refused `P` each get `E` with `about` `"R"` and no `ask`. After the next good `P`,
   `R` is taken again.
3. With a real engine: a picture whose level rises by one, then five `R`: the level stays held, `hp` stays current, and `new_picture_time` is the
   `P`'s. A picture without a gain message, one with it, then five `R`: that gain is told
   exactly once (measured to hold already with `again=True`).

**Asked messages** (parent 5 and 6)

4. An asked click on a known plugin gets `D` `{"ask": n, "taken": true}`; on an unknown one, and with `message` null, `D` with `taken` false and the host's reason. `n` may be
   0 and 9007199254740991.
5. Each of these gets `E` with `about` `"M"`, and the next message is handled: `ask` `true`, `5.0`, `-1`, `"5"` and 9007199254740992, or missing (no
   `ask` in the `E`); a third key, or no `message` (with the `ask`); broken JSON and JSON nested 101 deep (no `ask`).
6. Two asked messages with the same `ask` get two `D`. A refusal that quotes 2 MB has a `reason` or `problem` of at most 1,010 letters.
7. **Today's programs.** The messages of today (`P`, a good and a bad `M`, a bad `P`, a `G`, a click with an `ask` of its own beside its `type`) get
   answers of today's kinds, in today's order, with today's keys and values; the only other key is `about`, and no `D` comes. The tests in
   `tests/test_host_process.py` on main pass unedited.
8. A length of 0, a message cut short and an unknown kind each still end the process with code 2.

**Checking and Start** (parent 4)

9. Started with `--checking` in a new folder with a test plugin whose `started` is on by default: a picture's level comes in a view; every plugin's
   `on` is false; `plugin-data/` and `logs/plugins/` do not exist; `core.log` has no line that a plugin started. The same after an asked `turn` on,
   which gets `taken: true`.
10. While checking, a `setting` is in the view and in the player's file. A `turn` off, sent before `S`, keeps that plugin off after `S`, while the others start.
11. `S` with an `ask` gets `D` `taken: true`, and the test plugin then shows as on and draws. It gets no event from before `S`. With several
    held plugins, all are subscribed to events before the first program is started.
12. A second `S`, and an `S` without `--checking`, get `E` with `about` `"S"` and the `ask`; the views before and after show the same plugins
    on. While checking, an `S` with another key, without an `ask` or with content that is not JSON gets `E`, and the process is still checking: a
    correct `S` is then taken.
13. Input closed right after `S`, and once a plugin has started and drawn, ends the process with code 0 and leaves no plugin running.
14. A display message `{"type": "start"}` is refused while checking, and nothing starts.

**Logs** (parent 3)

15. `core.log` begins with `LeafPeek <version> started` and nothing after it, and has no line with the two folders. Standard error has Python's version, the system's details, both folders
    and what each name stands for.
16. **The search for leaks.** The process runs with a marker in the name of the player's folder, of two `--plugins` folders (one name with a space) and of the home folder, **with the player's folder
    inside the home folder**; with a plugin **whose title has an apostrophe** and whose command, in a folder with a marker and a space, does not exist, one that fails with a traceback, one with a
    broken `plugin.yaml`, one whose page cannot be read, and a settings file that cannot be read. No file under `logs/`, no notice, no `problem` in any view and **no answer to a `G`** holds a
    marker, an absolute path, or the versions of Python, the system or OpenCV. Standard error holds the full paths of the missing command and of the settings file.
17. With a host in the test whose engine raises, in turn, an OpenCV error and a `FileNotFoundError` for `/srv/a b/c.bin`: the traceback in `core.log` has paths that start at `leafpeek/`, the view's notice
    and the `problem` event a plugin gets have `…/c.bin`, and standard error has the full text.
18. `Hide` by itself, for Mac, Linux and Windows paths (with a drive, a network path, doubled backslashes): each known folder becomes its name, longest first; `/data/17` is not found in
    `/data/170`; texts such as `HP/MP`, `3 / 4`, `https://a.b/c` and `settings/core.yaml` stay as they are; a path that crosses the 2,000th letter
    leaves no unshortened part. The review's texts are clean: `Jo's Tracker could not start: … '/opt/operator/bin/prog'`, the same with a space in the folder's name, `"/opt/o'neil/bin/prog"`,
    `path=/opt/…`, `[/opt/…]`, `file:///opt/…`, and a known folder written with `~`. So are known folders after an escaped line break, tab, carriage return or colour code, quoted once and twice, while ordinary words there stay.
    Hostile texts of 40,000 letters, the most that is ever read (only slashes, only backslashes, `/a`, `'/`, `'/a ` or `"/a'` repeated, and others) each take
    under 1 second for four searches, and twice the text takes no more than about twice the time (a timing test).
    - **The largest messages.** Of each kind at 64 MB, of an error in the logs and of a text of the view, none keeps another thread's views waiting for 2 seconds (a timing test);
      and of a text of 2,000,000 letters at most 40,000 are cleaned (counted). A long text cut at any place leaves no half of a known folder.
19. A host without `hide_computer` writes the same first two lines as today, and the tests in `tests/test_logs.py` on main pass unedited.
20. The places in `leafpeek/` that ask about the computer (section 6) are exactly those on the test's list.

**Time zone** (parent 2)

21. With `TZ=Asia/Tokyo` (not on Windows), the Progression Tracker's session, started by a click, has a `started` that ends in `+09:00`, and the lines of
    `core.log` have `+0900`.
22. With `TZ=Nowhere/Bad` it runs, and its log's times have `+0000`. With `TZ=XXX-24` it ends with code 2, one sentence that names `TZ` on standard error, and
    the player's folder is not made. (Not on Windows.)

**Documents** (parent 7)

23. `docs/displays.md` lists `R`, `S`, the asked `M`, `D` and `E`'s `about` and `ask`; it says what `--checking` does, what a server passes with `--browser` and `--checking`, what `TZ` may be, and that a player's logs
    hide the computer while standard error does not. Checked by the reviewer.
24. The test files of this change pass; `leafpeek check-rules leafpeek/` exits 0; `tcw validate` has no errors; nothing under `leafpeek/platform/` and no dependency changed.

## Risks

- **A path in a form nobody thought of** gets through: with spaces and no quotes, or written by a plugin on purpose. Known folders are found in any form, so
  what is left is an unknown path in an odd form. Criterion 16 is where a new case is added.
- **A user name outside a path** is not looked for: a name like `max` would match ordinary words.
- **Hiding too much.** A player's own text that looks like a path is shortened in LeafPeek's lines. The cost is a less clear line; standard error has the full one.
- **Cleaning costs time** at every log line and every view. The patterns are made once and empty texts are skipped; an
  ordinary text took 8 microseconds in the trial. Criterion 18 keeps a hostile one from taking long.
- **Memory:** 11 to 48 MB more for each player, to be counted in part 3's limit and the parent's criterion 50.
- **Start and stop at the same moment.** Handled by the queue, which `stop` empties before it closes the plugins (`host.py:196-198`); criterion 13 tests it.
- **Windows** is not tried by this part: its log and path rules are tested as text only, and `TZ` is documented as not supported.

## QA plan

*For the orchestrator to post as the item's `QA plan` comment; the worker's rules do not allow it to post comments.*

QA plan

No product change that a player sees. Nothing for the owner to test in the game. QA confirms on a Mac, without the game:

1. **Unchanged:** `leafpeek run` and `leafpeek browser-app` start, their plugins run, and `core.log` still begins with the versions and the folders. A driver that knows
   only today's messages behaves as before (criterion 7).
2. **Checking, then Start:** start `leafpeek host-process --checking FOLDER` from a small script and send it one generated picture. Expected: views with the
   level read, every plugin off, no `plugin-data/` folder. Send `S`: a `D` comes back and the plugins turn on.
3. **Again:** send `R` for ten seconds. Expected: the values stay current and nothing is counted twice.
4. **Logs:** read `logs/core.log` and the plugins' logs of that run as a stranger would. Expected: nothing says whose computer it is, where LeafPeek is
   installed or which system runs it. The script's standard error has all of it.
5. **Time zone:** the same with `TZ=Asia/Tokyo`. Expected: the log's times are Tokyo's.

Needed: a Mac with the repository, no accounts. Not tested: Windows, Linux (part 3 runs it in a container), a real browser share (part 4), many players at once (part 10).
