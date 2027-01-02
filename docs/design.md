# LeafPeek — Design

Status: draft, revised after review round 3 and extended for remote frames, analyzers and plugins (see section 19)
Date: 2026-12-01

## 1. What this is

LeafPeek is an open-source framework, written in Rust, for building **read-only analysis tools** for MapleStory Classic
World. It works out what is happening in the game **by looking at pictures of the game's screen only**, and
makes that available to other programs: an EXP-per-hour tracker, a session log, a map-visit history, a mesos
counter, a boss timer, a buff reminder, a web site, or tools nobody has thought of yet.

LeafPeek is **the tool that makes sense of game frames and hands the results to programs**. It does the hard,
shared work that every such tool would otherwise solve again:

1. getting pictures of the game window, on the same machine or sent from another one;
2. working out how large the game draws its interface (normal or double size);
3. finding the interface panels inside those pictures (status bar, minimap, party list and so on);
4. reading values out of those panels without guessing;
5. checking those values, keeping one current picture of the game's state, and following stints;
6. announcing changes as events, to any number of programs at once.

It is built to be **extended and experimented with**:

- a developer who needs something LeafPeek does not read yet can add their own panels, readers and templates,
  through the same interface the built-in readers use (section 12.6);
- **planned, not built** (milestones 1 and 5): the whole way of reading the screen can be swapped or compared: the
  built-in template matching, a general text-recognition library, or an AI model running on the user's machine (section 6.7);
- programs run **as separate processes**, so they can be started and stopped while LeafPeek runs (installing them then is
  **planned, not built**, milestone 3), and one failing program cannot stop another (section 12).

On top of that sits an **optional helper library** for analyses many tools share, such as EXP gained, level-ups,
deaths and rates per hour. An **EXP tracker** ships as the first example program. It is an example of how to use
the framework, not the framework's purpose, and nothing in the framework's core is specific to it.

**What LeafPeek is not.** The framework (this repository without `official-web-app/`) is not a hosted service and has no
users, accounts or storage of its own. Players use it in a browser (12.5). For the framework, where
frames come from, who may connect, what is kept and for how long, and how programs are distributed are the
responsibility of whoever runs LeafPeek: a person on their own computer, or a web application built on it.
LeafPeek provides the pieces (section 5.5, section 12) and works the same whether everything runs on one
computer, across two of the user's own machines, inside a container or virtual machine on one computer, or
behind a hosted web service.

**The official LeafPeek web app** is LeafPeek's own site, in `official-web-app/`. It is built on the library as any developer's program would be, and it
is no part of the library: nothing in the library uses it or depends on it (decided 2026-12-22, by the owner). Its design is in
[its own folder](../official-web-app/README.md), and this document does not describe it.

### 1.1 Parts

| Part | What it does | Runs where |
|---|---|---|
| Frame input (section 5) | finds the game window and takes pictures (platform layer, per operating system), or receives pictures sent from elsewhere | capture: on the game's computer; receiving: wherever the engine runs |
| Capture agent (section 5.5) | **planned, not built** (milestone 4): a small program that takes pictures on the game's computer and sends them to an engine | on the game's computer |
| Engine: screen analysis (section 6) | the interface's size, panels, readers, same-frame checks | anywhere: same computer, another machine, a container, the player's browser (12.5) |
| Engine: state and events (section 7) | accepted values, stints, generic events, delivery | with the engine |
| Helper library (section 8) | EXP progress, level-ups, deaths, rates | with the engine |
| Programs (section 12) | the tools people actually use: **plugins** connecting to an engine, or **applications that embed** an engine | anywhere that can reach the engine |
| Host (section 12.5) | an ordinary program that runs an engine, and starts and stops plugins while it runs (installing them: **planned, not built**, milestone 3) | usually the user's computer; also a server, or the player's browser (12.5) |

Each part is meant to use only the public interface of the parts below it, so anything the helper library does, a
third-party developer can also do. Not so yet: the helpers for level-ups, EXP progress and deaths also use internal modules.

### 1.2 Why not just use the reference project

[Maple-Classic-Exp-Overlay](https://github.com/beanguri/Maple-Classic-Exp-Overlay) (MIT licensed) already reads
the game's screen well and already tracks EXP per hour on Mac. But its reading code lives inside one application
(a single ~390 KB main file) and cannot be used by other programs or extended to read new things. LeafPeek's
reason to exist is **reuse and extension**: one well-tested reading layer that many different programs can build
on and add to.

LeafPeek is written from scratch and uses the reference project only as a source of knowledge about the game
(section 16). No code is copied from it. The design of the host and plugins takes ideas from RuneLite (section
16.2).

### 1.3 Interface stability

The public interfaces (section 12: driving a host through `host-process`, the plugin protocol, the event formats, and, both **planned, not built**, the analyzer interface and the frame stream) are labelled
**unstable, version 0.x** until they have been used for these different jobs (milestones 2 to 5):

1. the EXP tracker example;
2. a plugin that does not use EXP at all;
3. an extension, in its own package outside LeafPeek, that adds a new reader;
4. a second analyzer that reads the screen a different way than the built-in one;
5. an engine running in a container, fed by a capture agent on another computer.

Only then are they reviewed and frozen as 1.0. Until then they may change without notice.

## 2. Rules that cannot be broken

These rules come from the game's Terms of Service. They come before any feature, and any change that weakens
them is rejected.

**How LeafPeek may learn about the game — only these two ways:**

- asking the operating system which windows exist and where they are;
- taking pictures of the screen or of the game window.

**Never allowed, anywhere in the framework:**

- opening, reading or writing the game process's memory, or attaching to the process in any way;
- sending keystrokes, mouse clicks or any other input to the game window;
- changing, adding or removing any game file;
- reading the game's data files while running (they are not needed);
- reading, capturing or sending network traffic to or from the game, or asking the operating system about the
  game's network connections (for example which server or port it is connected to);
- asking the operating system anything about the game process other than its windows.

**Ordinary things the framework does for itself, which are allowed:** drawing its own and programs' windows
(including see-through overlays on top of the game); listening for the user's own global hotkeys (listening only,
never sending); writing its own settings, logs and recordings; running AI models or other analysis on the user's
own machine; and talking to other programs through its own interfaces (sections 5.5 and 12). Reading where the mouse
pointer is on the screen is allowed too, so that the overlay can show a faint card clearly while the mouse is over it
(decided 2026-12-15, the new overlay layout): it only reads the pointer's place (`NSEvent.mouseLocation` on the Mac,
`GetCursorPos` on Windows). The pointer is never moved, nothing is sent to the game or any window, and the game is not
touched.

**Who takes the pictures** (decided by the owner, 2026-12-29). For a player, the browser does, and only after the player has chosen what to share in the browser's own window. LeafPeek reads them inside that page. The one program for a player's
computer is the overlay, which is optional. It holds no code that takes pictures, records, reads the game or contacts the internet, and tests check this in its source and in the finished program. LeafPeek's own capture is for people who develop LeafPeek, on their
own computer, and is not given out.

**Sending pictures and results elsewhere.** **Nothing that LeafPeek gives out sends pictures of the game to another computer.** A web application built on the library is a separate program, and what it sends is for its maker to say. LeafPeek's own code that takes pictures in a browser
is reviewed like the platform layer. For developers, pictures of the game, and the values read from them, may travel
between LeafPeek's own parts (capture agent, engine, plugins) over a network, but **only to addresses that the
user or the hosting application has configured**. The framework never chooses a destination itself and contacts no internet
service on its own, with one exception, item icons (below). The rules about the
game above apply to a web application unchanged. By default everything listens only on the same computer
(`127.0.0.1`). For developers, and until they are taken out (item `2026-12-29-take-out-browser-share-browser-app-and-host-process`), `leafpeek browser-share --network ADDRESS ...` and `leafpeek browser-app --network [ADDRESS ...]` also
listen on the home network, for that run only, and let in only the home-network addresses the user typed (for
`browser-app`, also the computer its `--share` names, which the user typed too); every other computer's connection is
closed before anything of it is read, and the share's page, and the pictures sent to it, are still taken from the same
computer only. That is how "addresses that the user … has configured" holds for them (decided 2026-12-17, the home-network
item). None of this touches the game: what LeafPeek sends is its own copies of pictures it took.

**The one exception: item icons** (decided by the owner, 2026-12-22; OSMS Data Explorer's maker allowed it). While the setting `item_icons`
is on, as it is at first, the host in LeafPeek's program for developers may download the icon of an item that a table shows, keep it, and renew it after 30 days. It asks only
`https://osmsdataexplorer.com/data/current/images/items/<the item's ID in 8 digits>.png`, only for IDs in LeafPeek's own item table, and sends
nothing about the player or the game. That site can see the internet address that asks and which icons it asks for. What arrives is checked and
written again before use. Any other address or use needs a new decision by the owner.

**Nothing in LeafPeek can reach back to the game.** The capture agent accepts only instructions about capture
(start, stop, which areas to send, how often); it has no command that could send input to the game or read
anything but pictures and the window list. Plugins and extensions receive values, events and, when they ask,
pictures; never a window handle or any path back to the game's computer.

**The overlay joined to a page in the browser** (decided 2026-12-23, in the place of an overlay joined to a sign-in on a server). The overlay can be joined to one page that is open in a browser
on the same computer (`leafpeek-overlay`, a program of its own since 2026-12-30, in `rust/overlay-program/`). It listens on 127.0.0.1 alone, receives only views to draw, and sends only display messages. It reads nothing of the game but its window's place, which is
already allowed, and no window's title. It sends no pictures and no values, and opens two addresses alone, both in the player's browser: its own file for joining, and LeafPeek's issues page. Its network code (the package `rust/link`: `src/page_link.rs`, `src/page_link/`, and `src/port.rs`, which takes the port) and the WebSocket package that it needs are
reviewed by a person like the platform layer. How the two know each other is in `docs/displays.md`, "The overlay for a page in your browser".

**How the rules are checked:**

- A test scans the framework's own source and fails if it finds the names of forbidden system functions:
  process-memory functions, functions that ask about another process or its network connections (such as
  `GetWindowThreadProcessId` and `GetExtendedTcpTable` on Windows, the Windows Runtime's `AppDiagnosticInfo`, and the
  `psutil` package with its `process_iter`, `memory_maps` and `net_connections`), and functions that send input or messages,
  such as `CGEventPost`, `CGEventPostToPid` and `CGWarpMouseCursorPosition` on Mac and `SendInput`, `PostMessage`, `PrintWindow`, `GetWindowText` and
  `GetWindowTextLength` on Windows. Windows functions
  that take text have two forms ending in `A` or `W` (`PostMessageW`), and each name is found in both. Functions used only
  to *listen* for hotkeys are not on the list: on Windows that is `RegisterHotKey`, while `SetWindowsHookEx`, which watches
  input meant for the game, is. It also finds packages made to read memory (pymem, frida), send input (pyautogui, pynput)
  or read network traffic (scapy, pydivert), and commands that list processes or connections or capture traffic
  (tasklist, Get-Process, pgrep, wmic, netstat, lsof, nettop, Get-NetTCPConnection, tshark, tcpdump, dumpcap), wherever
  they appear, strings included. Packages and commands with ordinary names are found only where they can mean nothing
  else: keyboard, mouse, wmi and ahk as the module an import line imports (or `__import__` and `import_module` are given),
  and `ps` as the whole first item of a list, as the text given alone to a function that runs a program, or at the start of
  a command written as text (`"ps aux"`). Windows and PowerShell ignore capitals, so the command words (with PowerShell's
  short name `gps`) are found in any capitals (`NETSTAT`, `get-process`); Python names are matched as written. This test is
  an early warning, not proof: it reads only the Rust and Python files in the folder it is given, not packages installed outside that
  folder. A package or command not on the list, a name built at run time, `ps` as the first item of a tuple, or an import
  split over two lines slips past it.
- **The overlay for players is checked by itself** (2026-12-31). `rust/dev/tests/repository/overlay_alone/` compares the packages that it is built from with a list, and looks in their source for what it may not name. `npm run test:program` builds the program as it is given out, and compares what it takes
  from the system with `tools/what-it-asks.txt`; the developers' program, which takes pictures, has to be found out by the same search. The builder makes no zip without that check. A name that somebody hides on purpose is found only by a review.
- Every change to the platform layer (section 5) or to the list of dependencies is reviewed by a person against
  these rules before it is merged. So is every change to the share kit (`web/library/src/share/`, section 12.5), the only code of
  the web library that touches a shared window: the owner reviews it (2026-12-23). A test finds in it the names of the browser's usual ways to
  send or keep something, and finds code outside it that takes pictures. It too is an early warning, not proof.
- **The Windows overlay changes only its own windows.** The functions that make or change a window, or give one the mouse, are called only in
  `rust/windows/src/own.rs`: `CreateWindowExW`, `SetWindowPos`, `ShowWindow`, `UpdateLayeredWindowIndirect`, `DestroyWindow`,
  `SetCapture` and `ReleaseCapture`. There the type `Own` holds the number of a window that it made itself, with no parent window, and can change no other.
  A window can be placed only after one of LeafPeek's own, as topmost, as not topmost, or beneath the window found just above the game, and for that one
  the game's window is refused. `PeekMessageW`, `TranslateMessage`, `DispatchMessageW` and `PostQuitMessage`, in `canvas.rs`, act only on the calling thread's
  own messages. `rust/windows/tests/own_only.rs` fails if a function that makes or changes a window is named in any other file. (In version 0.3
  the method `WinCanvas._act` does this, with a test of its own.) Another test, on Windows, runs the
  overlay beside a stand-in program of LeafPeek's own in another process. It fails if the stand-in receives any message with
  the overlay that it does not also receive without it, or any message about its position, stacking, activation, focus,
  capture, mouse, keys or painting (section 12.8).
- **Extensions and programs** are other people's code and *could* break these rules on their own. The framework
  cannot prevent that. The rules above are the framework's own promise; the developer documentation states them
  plainly, and the same source scan is offered as a command (`leafpeek check-rules <folder>`) so authors can
  run it on their own code. It reads Rust too (`rust/`): the same names and Rust's own, calls by an address looked up while running,
  use of the network in any file that is not named for it, and every package from outside that is not in the folder's list,
  `approved.toml`, with a reason, or does not come from crates.io.

## 3. Terms used in this document

- **Frame**: one picture of the game window, with the time it was taken and the window's position and size at
  that moment.
- **Drawing size**: the size, in game pixels, of the picture the game shows in its window, and of every frame. In a window it is the
  resolution chosen in the game's options; in full screen it is the screen's size (section 5.1).
- **Display mode**: how the game is currently drawing its interface: the scale, and the drawing method
  (section 6.2). Only normal and double size are told apart; the rest is **planned, not built** (milestone 1).
- **Anchor**: a distinctive piece of the game's artwork, such as the "LV." badge, used to find a panel and, once that is
  built, to detect the display mode.
- **Panel**: a part of the game's interface, such as the status bar, minimap or party list. Each has a **panel
  definition** saying how to find it and where its areas are.
- **Area**: a rectangle inside a panel that one reader reads, for example the EXP numbers.
- **Reader**: a small module that reads one area, for example the EXP numbers on the status bar.
- **Value**: one named thing the framework knows, such as `exp`, `level` or `map`. Every built-in value has a **value
  definition** or belongs to a group check, which say how changes to it are accepted (section 7.2).
- **Reading**: one result from a reader: a value or `None`, the frame it came from, and the reason when it is
  `None`. A reader never guesses.
- **Observation**: all readings from one frame after they have been checked against each other (section 6.6).
- **Game state**: the framework's current best knowledge of every value, built from observations.
- **Session**: a stretch of play the player starts and ends, such as the Progression Tracker's (`docs/plugins.md`).
- **Stint**: one continuous stretch of one character in one game window (section 7.4).
- **Gap**: a stretch of time inside a stint when values could not be seen, because capture failed or an area
  was covered.
- **Event**: a message saying something happened, such as `value_changed` or `stint_started`.
- **Template**: a stored, game-size description of a known piece of the interface, such as a digit, a letter or
  an anchor, used to recognise it in a frame.
- **Font set**: the set of templates for text that the operating system draws (section 9).
- **Analyzer**: anything that turns a frame into readings (section 6.7). The built-in one is template matching
  (sections 6.1 to 6.6); others, such as a text-recognition library or an AI model, are **planned, not built** (milestones 1 and 5).
- **Engine**: one running copy of LeafPeek's analysis, state and events, following **one game window**. It has
  no global state, so one process can run several engines (for example a web application serving many players).
- **Frame stream** (**planned, not built**, milestone 4): frames, capture failures and window events sent from a capture
  agent, or from any program, to an engine (section 5.5). It uses the same entries as a recording (section 14.2).
- **Capture agent** (**planned, not built**, milestone 4): a small program that runs on the game's computer, takes pictures
  and sends them to an engine as a frame stream.
- **Extension**: a package that adds panel definitions, readers, value definitions and group checks to an engine
  (section 12.6). The framework's own readers are added the same way. Helpers are given to the engine apart (section 8).
- **Plugin**: a program that runs as its own process and connects to the core through the plugin protocol (section
  12.3). The host starts the plugins on its own computer (`docs/plugins.md`); a plugin on another computer will
  connect over the network.
- **Embedding application**: a program that runs LeafPeek as a part of itself: a server through `leafpeek host-process`, or a
  web page through the web library (section 12.2).
- **Program**: anything built on LeafPeek: a plugin or an embedding application.
- **Host**: a program that runs an engine and manages plugins (section 12.5).
- **Platform layer**: the code that differs between operating systems, hidden behind interfaces.
- **Collection guide**: a YAML file that guides `cargo dev collect` through the steps of a recording (section 13).

## 4. Overview

```
 game's computer                                  wherever the engine runs (same computer, another machine,
 ───────────────                                  a container or virtual machine)
 ┌──────────────────────────────┐                 ┌──────────────────────────────────────────────────────────┐
 │ platform layer (one per OS)  │  frames, either │ ENGINE (one per game window)                             │
 │ WindowFinder  FrameSource    │─ in-process ───►│  frame input ─► analyzer(s) ─► group checks             │
 │ Permissions   Hotkeys        │  or as a frame  │   (local,       (built-in template     │                  │
 │      capture agent ──────────│─ stream ───────►│    stream,       matching; others       ▼                  │
 └──────────────────────────────┘                 │    replay)       optional)    game state, stints         │
                                                  │                                         │                  │
                                                  │  extensions (own worker processes) ─► helpers ─► events  │
                                                  └───────────────────────────────┬──────────────────────────┘
                                                                                  │ plugin protocol / in-process
                           ┌──────────────────────────────┬───────────────────────┼──────────────────────┐
                           ▼                              ▼                       ▼                      ▼
                     plugins, each its own process  an embedding application   the host: runs an     tools: doctor,
                     (any language; Python kit)     (e.g. a web application)   engine, starts and    recorder, labeller,
                                                                               stops plugins         compare, test kit
```

In the diagram, these are **planned, not built**: the capture agent and the frame stream (milestone 4), other analyzers and
`compare` (milestones 1 and 5), worker processes for extensions (milestone 3), the test kit (milestone 1), and `Hotkeys` (no
work item yet).

The engine is Rust with no package for pictures from outside, and runs the same on every operating system, including inside a
Linux container, and as WebAssembly in a browser: only capture needs the platform layer. Adding a new operating system means writing a new
platform layer and, if the game's system-drawn text looks different there, adding a font set for it (section 9).

## 5. Platform layer

The core talks to the operating system only through these interfaces, defined in the package `rust/system/`, which calls no system itself. Each operating system has a package that fulfils them: `rust/mac/`
and `rust/windows/`. What a player's overlay must not hold is in two packages for developers beside them, `rust/mac-dev/` and `rust/windows-dev/`: taking pictures, its permission, https, starting programs in general, and window titles. Only these four may have `unsafe` code, besides the two files that a web page calls (`rust/web/src/exports.rs`, `page_exports.rs`) and the one that the plugin kit calls (`rust/kit-store/src/exports.rs`); each use says why it is sound. The program `leafpeek` picks the one for the system that it was built for.

```rust
pub trait WindowFinder {
    fn find_game_window(&self) -> io::Result<Option<GameWindow>>;
    fn refresh(&self, window: &GameWindow) -> io::Result<Option<GameWindow>>;   // as it is now, or None if it is gone
    fn backing_scale(&self, window: &GameWindow) -> Option<f64>;                // pixels per screen unit, or None if unknown
}

pub trait FrameSource {
    fn grab(&self, window: &GameWindow, timeout: Duration) -> Result<Frame, CaptureFailure>;
    fn close(&self);                                                            // must return within a second
    fn sees_through_other_windows(&self) -> bool;
}

pub trait Permissions {
    fn missing(&self) -> Option<String>;   // a plain explanation of what the user must allow, or None
    fn request(&self);                     // shows the operating system's own permission prompt, if it has one
}

pub trait Canvas {                         // the overlay's windows over the game (section 12.8)
    fn cover(&mut self, cover: Cover);                                // how much of the game the next `show` may cover: all of it, or its shapes alone
    fn show(&mut self, window: &GameWindow, shapes: &[Shape]);
    fn keep(&mut self, window: &GameWindow) -> bool;                  // nothing changed: looks at the game without drawing; false: show it again
    fn hide(&mut self);
    fn wait(&mut self, time: Duration, act: &mut dyn FnMut(Event));   // while the operating system draws
    fn close(&mut self);
    // and: how wide a text is, where the pointer is, and what went wrong, for the log
}
```

**Planned, not built** (no work item yet): `Hotkeys`, for the user's own global hotkeys, which a platform may not support.

A replay source (section 14.2) implements `WindowFinder` and `FrameSource` from a recording, so the whole
pipeline can run without the game.

Two more interfaces cover LeafPeek's own programs, not the game:

```rust
pub trait Processes {
    fn start(&self, program: Program) -> io::Result<Box<dyn Child>>;
}

pub trait Child {                          // a started program and everything it starts
    fn running(&self) -> bool;
    // wait for its end, never without a limit; end_all: ends it and every program it started, at once, with no chance to save;
    // ask_to_stop: only for a child that was started as stoppable
}

pub trait StopRequests {                   // every way the system asks this program to stop
    fn handle(&self, asked: &'static AtomicBool) -> io::Result<()>;   // a request sets `asked`, which the waiting loop reads
    fn ignore(&self) -> io::Result<()>;
}
```

- A **process group** (POSIX) is a set of programs that can be sent one signal together. On POSIX a child starts as the leader of a new
  group, which holds it and everything it starts. It is never started by a copy of LeafPeek's own process (`fork`): macOS now and then ended such a copy
  before the plugin's program had begun, when another thread was just using a part of the system for the first time (3 of 49 starts, 2026-12-28; `rust/mac-dev/src/processes.rs`). `end_all` sends the group `SIGKILL`, and `ask_to_stop` sends the
  child `SIGTERM`. `StopRequests` is `SIGINT` and `SIGTERM`.
- A **job object** (Windows) is a set of processes that Windows ends together. On Windows a child is put in a job of its own,
  made to end every process in it when it is closed (so they also end if LeafPeek itself is ended); a child that is not
  stoppable (a plugin) is also started with no console window. `end_all` ends the job. A program leaves the job only by starting a child with `CREATE_BREAKAWAY_FROM_JOB`, and that child
  survives the job's end only with a console of its own or none (`DETACHED_PROCESS` or `CREATE_NO_WINDOW`): with the flag alone
  it shares the plugin's hidden console, whose host is in the job, and ends with it if the job ends within about 20 ms of its
  start (the breakaway item, where it was measured). docs/plugins.md tells plugin authors to use `CREATE_NO_WINDOW`: a program
  with no console makes each console program it starts ask Windows for a new one, which can take many seconds.
- A **console control event** (Windows) is Ctrl+C or Ctrl+Break, sent to every program sharing a console, or to one process
  group in it. A stoppable child is started in a new process group and `ask_to_stop` sends it Ctrl+Break; `StopRequests` is
  Ctrl+C, Ctrl+Break, a closed console window, and a player who logs off or shuts Windows down (below). Only LeafPeek's own programs are ever sent one; a test sends one only through `Child.ask_to_stop`, to a
  program it started with `stoppable=True` (section 14.4).
- **Logging off and shutting down** (Windows, from version 0.4.0 on). Windows tells a program that has a window by a message to it, `WM_ENDSESSION`, and not on its
  console. So every command that runs until it is stopped makes one window that is never shown (`hear_the_end` in `rust/windows/src/own.rs`), with the overlay and without it.
  A closed console window is told on the console. Either way LeafPeek keeps Windows waiting while it stops in order, and Windows ends it after about 5 seconds (section 12.5).
  If Windows refuses the window, LeafPeek says so on the console and goes on, and still hears Ctrl+C and a closed console window. **A real logging off
  was tried on 28 December 2026:** Windows ended the plugins' own programs 0.24 seconds before LeafPeek had stopped. So what they counted since their last saving, at most 10 seconds, is missing, and the log calls
  it a crash. A work item asks for better.
- A **detached** program (`detached=True`) is one LeafPeek starts for the player, such as the editor or file browser the
  settings window opens, and never ends: closing LeafPeek must not close an editor with unsaved changes. It is in no group
  of LeafPeek's: on POSIX a group of its own, on Windows no job, a console process group of its own and its own windows,
  out of any job LeafPeek itself is in where that job allows it, and no console (`DETACHED_PROCESS`): a console program
  inherits its starter's, and a plugin's hidden console takes the program with it when the plugin's job ends while the program is still starting (measured by the breakaway item; a program started without one survived every time). That is right because
  only window programs are started so (Explorer and Notepad; a test holds it). Where it does not (the program that started LeafPeek chose
  such a job), the program stays in that job and ends with it, if that job ends its programs; the log says so with a
  warning. Its `end_all` and `ask_to_stop` raise. `command` may be one
  string, the command line as written, only on Windows (Explorer's `/select,"<path>"`).

Opening a place for the player is an interface of its own, `Opener`: `open(kind, where, start)`
shows a file in the file browser, or opens a folder, a file in a text editor, or a web address. Each system says which
program does it (`open` on a Mac; Explorer, the file's own program or Notepad on Windows), and starts it detached.

`leafpeek.platform.system_name()` and `system_details()` are the one way to describe the system: a recording's header, for
example, takes `platform` and `os` from them.
`leafpeek.platform.command_line(words)` writes a command as one line for this system's terminal, for a message that tells a person what to run.

### 5.1 Coordinates and sizes

Two kinds of position are used, and every value says which it is:

- **Screen position**: where the window is on the desktop, in the operating system's own units (points on Mac,
  physical pixels on Windows; either can be negative on a second monitor). Used only to find and follow the window.
- **Frame position**: a pixel inside a frame, counted from the top-left corner of the game's drawing area
  (window title bar and border excluded). Everything above the platform layer uses frame positions.

`GameWindow` holds the operating system's window identifier, the drawing area's screen position, and the
**drawing size**. It also holds the whole window with its title bar (`frame`), as the system gives it, which only the overlay for
a browser's share uses (12.8); None when the system does not say. A `Frame` carries its own copy of that geometry from the moment it was taken, so a frame taken
during a resize is never read with the wrong size.

**A frame always has the drawing size, never the display's count of real pixels, and holds the game's own pixels.** On a
Retina screen, a game that draws at 1366 × 768 is shown by macOS at 2732 × 1536 real pixels: each game pixel becomes a
block of 2 × 2. Frames with that second enlargement would match no template. The CrossOver settings on this machine
have no high-resolution-mode entry, so CrossOver's default (off) applies and the game draws at point size. Milestone 0
confirmed this, and found that asking macOS for a picture at point size is not enough: the blocks can start half a
point off, so macOS mixes neighbouring game pixels and the frame is blurred. The platform layer must therefore capture
at the real-pixel size and keep one pixel of each block (section 5.3). On Windows, display scaling (100%, 125%, 150%...)
enlarges only programs that have not told Windows they handle it; the game does, so its window's inside is its drawing
size in physical pixels, which LeafPeek measures as a per-monitor-aware program and pictures at that size (section 5.3a).

**In full screen the frame is the whole screen, not the game's resolution** (milestone 0, question 4). The game's picture,
drawn for the resolution chosen in its options, is stretched to fill the screen, keeping its shape, with black bars at the
sides or above and below. The frame's drawing size is then the screen's size, and the bars are part of it. Section 6.2 says
how the interface is found inside it.

**Some frames must not be read** (milestone 0, question 1). While the window opens, closes, is minimised or changes size, a frame
can have an odd size, include the title bar, or have the right size and hold a half-changed picture. The size alone does not tell:
a full-screen frame has the screen's size, which may not be one of the game's sizes. The status bar's readers are protected by what they
match: without the status bar's artwork where it belongs, they read nothing. Other panels, such as the minimap, can look whole in a
half-changed frame, so their readers need a rule of their own, which is not designed yet.

### 5.2 Capture results

`grab()` returns a `CaptureResult`: either a frame, or one of these reasons with no frame:

| Reason | Meaning | Effect (section 7.4) |
|---|---|---|
| `window_gone` | the window no longer exists | the stint ends |
| `minimized` | the window is minimized | a gap; the stint continues |
| `off_screen` | the window is entirely off every screen | a gap; the stint continues |
| `permission_missing` | the user has not allowed screen capture. Without it at the start, `LocalCapture.open` raises `PermissionError`, which says what to allow | a gap; the stint continues. A `problem` event that says what to allow is wanted: **planned, not built** (own work item, 2026-12-19). Today only `capture_paused` with this reason comes |
| `timed_out` | no picture arrived in time | a gap; the stint continues |
| `failed` | any other failure, with the operating system's message | a gap; the stint continues |
| `stream_lost` | no pushed picture came for 3 seconds (section 5.5); recorded by the engine, not the sender | a gap; the stint continues |

When a source cannot see through other windows (`sees_through_other_windows` is false; today's two sources both can), anything on
top of the game is in the picture. The core then relies on each reader checking its own area (section 6.3). Readers never
assume the picture is clean.

### 5.3 Mac implementation (first)

- **Finding the window**: the window list from `CGWindowListCopyWindowInfo`, filtered by owning application.
  Under CrossOver the game runs as the application "MapleStory Classic World"; a window matches when its owning
  application's name contains "maplestory" (ignoring letter case). Window titles are not used, although the
  reference project uses them: milestone 0 found a Discord window titled "...Maplestory Classic World -
  Discord" taken for the game. Windows smaller than the game's smallest size, 800 × 600 points, are ignored
  (thin strips and a 500 × 500 off-screen window the same application owns, which is the only window while the
  game starts). The launcher belongs to the same application too, and that limit does not leave it out: its window is 802 × 600 with its
  title bar, while the smallest game's is 800 × 628. So a window of exactly 802 × 600 is ignored as well (decided 2026-12-25; until then the launcher was
  taken for the game). The window layer is not used (it changes between runs),
  and the largest match wins. The window's bounds include the macOS title bar, which the frame source leaves
  out.
- **No titles are read for the overlay** (2026-12-30). `rust/mac` asks for no window's title, and `GameWindow.title` is empty from it. For developers' commands such as `doctor`, the finder in
  `rust/mac-dev/src/titled.rs` asks the plain one, and then macOS for the title of the one window that it found. A picture keeps the title of the window that it was asked for.
- **When macOS names no program at all,** the game's window cannot be told from others. `list::nameless` says so: the list holds windows of other programs, and none has its program's name. LeafPeek's own windows
  do not count. A list with names but no game only means that the game is not open.
- **What macOS hands out** is freed at once: asking for the window list, and each drawing of the overlay, have an "autorelease pool" of their own, as have a text's width and the screen's scale (a scope at whose end macOS frees what it
  handed out in it). A program that closes none keeps it all: about 290 MB an hour for an overlay with six buttons, 29 for the engine, and 240 while the game was looked for (measured 2026-12-25). The overlay still grew by about 30 MB an hour with the first two pools: about 4 to 6 come from
  its `wait`, and where the rest comes from isn't known. The overlay holds each font it uses: macOS sometimes gives
  nothing for one that was freed and is asked for again.
- **Taking pictures**: ScreenCaptureKit, Apple's current screen-capture system, through the `objc2` packages.
  Its single-picture call captures one window alone, at the screen's real-pixel size and in the sRGB colour space. On
  a Retina screen the source then keeps one pixel of each 2 × 2 block, finding for each picture whether the blocks
  start on an even or an odd pixel. Nothing is copied on the way: macOS' bytes are read where they are, and the game's own pixels, without the title bar, are written once (`Taken` in `rust/mac-dev/src/grab.rs`, 2026-12-28). A picture between two looks (5.5) is asked for in the same way, but on a path of its own, `peek` (`rust/mac-dev/src/capture.rs`): it takes the window that the last look
  found, never searches the list of windows, and gives up when the next look is due. While macOS still works on one that came too late, no other is asked for.
  ScreenCaptureKit reports its result asynchronously. The Mac `FrameSource` hides that: it runs ScreenCaptureKit
  on its own thread and `grab()` waits for the result up to its timeout. Apple has deprecated the older call the
  reference project uses (`CGWindowListCreateImage`). Milestone 0 found that it still works on macOS 26, but ScreenCaptureKit
  works too, so it is not used.
- **Opening an address** in the player's browser, for the overlay: `open_address` (`rust/mac/src/open.rs`, 2026-12-30) starts `/usr/bin/open` with the address as its
  only word and no shell between, and gives back the first line that it printed when it failed. It is the only program that `rust/mac` starts. A word that begins with "-" is refused, since `open`
  would take it for an option, and some options start any program. Which addresses may be opened is for the overlay's program to decide.
- **Permissions**: macOS requires Screen Recording permission, given to the application that starts LeafPeek. That is the terminal application, not LeafPeek itself. `Permissions.missing()` says so in plain
  words and names the exact System Settings page. How recent macOS versions repeat the permission reminder is not recorded yet.
- **Hotkeys**: deferred. Not needed for the first milestones.

### 5.3a Windows implementation

`rust/windows/` with `rust/windows-dev/`, which takes the pictures and starts programs, and `leafpeek/platform/win/` in version 0.3 (work item leafpeek.work/2026-12-01-milestone-6-windows/2026-12-12-windows-platform-layer-...; the
facts below were measured on Windows 11 build 26300 on 2026-12-12).

- **Finding the window**: every top-level window (`EnumWindows`) whose class name is exactly `MapleStoryClass`, visible, not
  minimized, with a drawing area of at least 800 × 600; the largest wins. The game's title is "MapleStory", but titles are not
  used to match (as on Mac). Nothing asks which process owns a window: the class name stands in for the Mac's owning
  application, and `GameWindow.owner` holds it. The title is read only by the programs for
  developers, for `doctor` (`rust/windows-dev/src/titled.rs`), with `InternalGetWindowText`, which sends the window no
  message. The drawing area is the window's inside (`GetClientRect`, placed with `ClientToScreen`). A handle whose class has
  changed is gone, since Windows reuses handles; while minimized the window keeps its last geometry. In full screen the game
  is a borderless window covering the monitor (style `WS_POPUP`), not exclusive full screen.
- **Reasons without a picture**, checked in this order before and after each wait: no window or another class, `window_gone`;
  minimized, `minimized`; cloaked by Windows (`DWMWA_CLOAKED`, for example on another virtual desktop), `off_screen` "hidden by
  Windows"; on no monitor (`MonitorFromRect`), `off_screen`.
- **Display scaling**: `prepare_process` in `rust/windows/src/scaling.rs` makes
  LeafPeek's own commands per-monitor-v2 aware; the finder and frame source also make each of their calls so on the calling
  thread and put its setting back, so a program embedding LeafPeek keeps its own setting and still gets physical pixels.
  If Windows refuses the thread's setting, the finder raises OSError rather than measure in other units (a grab gives
  `failed`); a setting that cannot be put back is logged once. `backing_scale()` is 1. The game is per-monitor aware, so its
  inside measures its true drawing size.
- **Taking pictures**: Windows.Graphics.Capture, through Microsoft's own package `windows`, not a ready-made capture package: so every system call LeafPeek makes
  is named in its own code, which the rules check scans. One session per window, started on the first grab, with the mouse
  pointer and the yellow capture border left out; it holds only the newest picture, on the graphics card, and makes its frame
  pool again when the window's size changes. A grab copies the picture into ordinary memory
  (about 21 ms at 2560 × 1440 in version 0.3; 3.2 ms in 0.4, 5.0 at the slowest, with the running game on one PC, 2026-12-28), cuts out the drawing area (the inside's
  position minus the frame's, `DWMWA_EXTENDED_FRAME_BOUNDS`) and keeps no view of Windows' memory. A picture whose size is not
  the frame's is never resized: the grab waits for one of the right size, and otherwise fails naming both sizes. It sees
  through covering windows.
- **Which picture**: Windows sends a picture only when the window's contents change (none at all for a still window; the game
  draws about 60 times a second even without focus). So a grab returns the newest picture whatever its age, provided it came
  after the window last changed size or position (in practice: after the grab that last saw the old geometry), and after the
  last grab that found no picture to take (minimized, hidden, off screen), so a picture from before a minimize never comes
  back as new after the restore. A session silent for 10 seconds is started again once, since a new session always sends a
  first picture. A Windows frame's `time` is when its picture arrived, which may be well before the grab for a window that
  has not changed; a session whose window is gone is stopped. For a picture between two looks (5.5), `peek` waits until the
  next look is due for one that is newer than the last one given, and leaves whatever went wrong for the next look to find.
- **Permissions**: none to ask. `missing()` reports only a Windows older than Windows 10 version 2004. If Windows' privacy
  setting refuses capture ("access denied"), grabs give `permission_missing` until a session starts again.
- **Closing**: `close()` wakes a waiting grab and waits at most 0.8 seconds for the session to stop on its own thread.
- **Overlay** (work item leafpeek.work/2026-12-01-milestone-6-windows/2026-12-12-overlay-and-leafpeek-run-on-windows). Two see-through windows cover the game's drawing area:
  - **Layered windows** (`WS_EX_LAYERED`): each is handed its whole picture as a bitmap with an alpha value per pixel
    (premultiplied colour), which Windows blends over whatever is beneath. Windows sends the mouse to such a window only where
    its alpha is above 0. The **drawing** window (boxes, lines, texts) also has `WS_EX_TRANSPARENT`, so it never takes a
    click. The **controls** window holds every button and the settings window: a click there is ours, a click elsewhere is
    the game's.
  - **Measured on Windows 11** (2026-12-12): alpha 1 of 255 is enough to take the mouse. So during a drag the controls window
    makes every see-through pixel 1 of 255 (the **drag floor**), and the mouse stays with the drag wherever it goes, even
    outside its windows. Two full-size updates at 2560 × 1440 take about 0.6 ms.
  - Each window keeps its picture and draws again only the part whose shapes changed, handing Windows that part (`prcDirty`).
  - Neither window is ever activated (`WS_EX_NOACTIVATE`, `MA_NOACTIVATE`), and the game keeps the keyboard.
  - **Stacking**: topmost when nothing covers the game. They are put there only when they do not lie right (decided 2026-12-29, work item
    `2026-12-29-the-overlay-is-drawn-anew-only-when-what-it-shows-has-changed`): when one of them is not topmost, when they are not in their order above the game, or when
    another window that can be seen lies above the drawing and shares at least one pixel with the game. One that lets clicks through counts too, and one whose place
    Windows does not say. Until then they were put on top at every drawing. So another program's topmost window that lies wholly beside the game may now stay above
    ours; the two do not meet, but its shadow may fall on the overlay. **Above windows that let clicks through they rise once** (decided 2027-01-02, work item
    `2026-12-28-overlay-on-windows-now-and-then-the-whole-overlay-is-gone-for-one-frame`): another program's see-through window over the whole game put itself on top
    again and again, as ours did, about 8 times a second, and the overlay flickered. Where both of ours are topmost and in order, and nothing but such windows lies above
    them, ours rise once for each such window that appears, at most once in 10 seconds for all together, and then stay below it. So it may draw over ours. When another window covers the game, the two lie directly above the game,
    beneath the first visible window above it that is not ours, so that what covers the game covers them too. (Hidden windows are
    passed over: the real game's own hidden text-input windows lie directly above it, and Windows refuses, with access denied, to
    place ours beneath them, which left ours above every window, or behind the game; measured 2026-12-21.) When that window is
    topmost (an always-on-top program, or the taskbar), ours are placed beneath it, which makes them topmost, and then made not
    topmost, which puts them at the top of the windows that are not: above the game even once a click raised it there, and
    still beneath the topmost window. (`HWND_NOTOPMOST` does nothing to a window already not topmost, and `HWND_TOP`, measured,
    did not move a window of a program not in the foreground.) Over a
    game that is itself topmost, ours lie directly beneath that window, topmost too. A walk up the windows that does not reach
    the top (1000 windows, one met twice, or one gone meanwhile) keeps the placement before it, and is logged once, and a placement
    Windows refuses (the window above the game gone meanwhile) is made again at the next drawing. The game's window is only
    ever asked about. **Another LeafPeek's overlay over the same game** (`leafpeek-overlay` beside `leafpeek run --overlay`) covers nothing and is
    never placed beneath. It is known by its window class, `LeafPeekOverlay`, which every version has had and which must stay. Beside one, ours are made topmost only
    when they are not already, since each would else rise above the other at every drawing. So beside one, ours do not rise again above another program's topmost window
    that opened over them without covering the game; alone they do, where it touches the game. One older LeafPeek, which does not know this, comes to rest too: it
    lies beneath the newer one's, which does not answer (measured with two programs, 2026-12-24). Two older ones go on changing places.
  - **The shapes' drawing** (`rust/windows/src/paint.rs`) needs no window. Text comes from GDI, with
    greyscale smoothing (Consolas for texts, Segoe UI for buttons). GDI's width of a text is where the next letter would begin, and ink may
    reach past it on either side (at 10 pixels the last column of a "t"), so a text is drawn with a few columns of room at each end
    (`drawing.overhang`). The measured width alone still places it, so the room moves nothing.
  - **Gaps**: in exclusive full screen the overlay may not show, but the game uses borderless full screen. On Windows the
    mouse wheel goes to the window with the keyboard focus, so wheel turns over the settings window go to the game.
  - **A scrolling card** (decided 2026-12-16, the Development panel item): the controls window paints a card's scroll area
    at alpha 1 of 255, so a press on its body is taken and does nothing, and a press on a button in it presses that button.
    If Windows gives the controls window a wheel message, its pointer (in screen pixels, less the drawing area's corner) finds
    the scroll area under it, which scrolls; the message is taken either way. Whether Windows 11 ever gives it one, the
    window never being active, is measured at qa (`docs/compatibility.md`); Up and Down scroll on Windows either way.
- **Not yet**: hotkeys.

### 5.4 What a new platform has to provide

A `WindowFinder` and `FrameSource` that pass the live tests of the packages for the two systems (`rust/mac-dev/tests/live.rs`,
with the game open). They check that:

- a frame's size equals the reported drawing size, with three channels;
- pixel order is blue-green-red;
- `close()` returns within a second in the middle of captures;
- three frame sources, one after another, each give a frame.

They must also give `window_gone` for a closed window and `minimized` for a minimized one, give correct frames after a move
to another monitor, and return promptly from `close()` while a capture waits. On a real window, only the Windows tests check
that (section 14.4).

On Windows this includes handling Windows display scaling, so that the drawing size is the game's own and not
the scaled one.

### 5.5 Frames from somewhere else

An engine does not care where its frames come from. Its **frame input** is one of:

- **local capture**: the platform layer on the same computer (sections 5.1 to 5.4);
- **a frame stream** (**planned, not built**, milestone 4): frames sent by a capture agent on another computer, or from the
  host computer into a container or virtual machine;
- **frames pushed by an embedding application**: `PushInput`, whose `submit(picture, again=False)` takes a PNG or an array of
  pixels, for example in a web application that receives pictures from the player's browser through its screen sharing. It returns the
  pixels it took, so that the same picture can be handed over again without unpacking it twice. `parts` says how a picture was made that
  was sent as differences ("Sending less", below);
- **replay** of a recording (section 14.2).

Each input says, when it can, which computer its pictures come from (`pictures_from`, `mac` or `windows`): local capture
says this computer, a frame stream will say what its capture agent reports, replay says the computer its recording was made on
(its header's `platform`), a browser's sharing says the system the browser runs on, as the share page tells it with each
picture (`system_of` in `rust/engine/src/inputs.rs`: the end of "Google Chrome 159 on Win32"), and pushed frames say what their program
told them, `PushInput(pictures_from=...)`, which can change while it runs, or that it is not known. `leafpeek host-process` is told by the
message `B`, with the share page's own text and the same rule (decided 2026-12-22; `docs/displays.md`).
The Development plugin uses it to show only the collection tasks for that computer (12.5; decided 2026-12-12).
Beside it, an input whose pictures come through a browser says what the browser shares, in the browser's own word (`surface`), with each picture, and the view tells displays that of the picture that was read last as `share` (12.8).

**What the decision of 2026-12-29 ends** (12.5): a server that reads for its players, and so the frame stream and the capture agent, are not to be built. What follows on them stays until the work items on them are closed. `browser-share`, `browser-app` and `host-process` are for developers and will be taken out.

**The frame stream** (**planned, not built**, milestone 4) uses exactly the entries of a recording (section 14.2): frames, capture failures, and window
found or lost, each with its time from the capturing computer's clock. So anything that can be recorded can be
streamed, and anything streamed can be recorded and replayed. It is carried over a WebSocket connection, an
ordinary two-way network connection that web servers and browsers both support. One connection carries one game
window's frames to one engine.

**The capture agent** (`leafpeek capture-agent --to <address>`; **planned, not built**, milestone 4, and for Windows work item
`2026-12-12-a-capture-agent-on-windows-feeds-an-engine-on-another-computer`) is the platform layer plus a sender. It needs the
operating system's capture permission, finds the game window and sends a frame stream. It obeys section 2: it
accepts only instructions about capture.

**A browser's pace.** The browser share's page sends a whole picture about twice a second, encoded as PNG in a worker. On the
page's own thread Chrome can wait about a second before it encodes a picture once the page has been behind another window, which
held the share at about one picture a second; in a worker it does not (work item 2026-12-18 on the browser share's picture rate,
measured in a separate Chrome on made video). A message in the game stays readable from a browser's pictures for about a second,
so two pictures a second should see most; on 11 recordings with about 20 messages, two a second told as much as four, and one a
second missed some. Sending only the message area more often is kept for later, and
for the internet, if two whole pictures a second prove too few or too heavy. `SharedInput` keeps one picture waiting for the
engine, so a slow engine reads the newest. The page and `SharedInput` can each be stopped and started again at once: what was
under way before sends, or hands on, nothing beside the new one (work item 2026-12-21 on two at the same time).

**Frames must stay lossless.** The game's lettering is one or two pixels wide, so `PushInput.submit` raises `ValueError` for
any picture file but a PNG, such as a JPEG, rather than reading it badly. A browser's screen sharing must therefore take
still pictures and encode them losslessly, not send its video stream.

**Sending less, from a browser** (the engine and `leafpeek host-process --less` are built; nothing sends such pictures yet: the page and the server
follow, parent item `2026-12-05-the-rest-of-the-leafpeek-server-once-the-owner-chooses-how-pictures-are-taken`). A whole picture of
2560 × 1440 is about 5 MB, too much for a home's upload twice a second. So after one full-size picture only **differences** are to be sent:
new less old, modulo 256, of the picture with the interface at its normal size (halved when it is drawn at double size). A difference
is filled everywhere (a **whole**) or only in the places of the panels that are open (a **part**).

`rust/frames/src/parts.rs` takes them:

- **It holds one picture**, to which each difference is added. Each message names the picture it builds on by its checksum, so one that
  was lost, repeated or late makes the next one refused. After any refusal nothing is held until a full-size picture or a whole that
  builds on nothing (a **first whole**) comes.
- **Each picture of the game has a number**, given by its sender, in every message about it (`P`, `H` and `R`; only with `--less`). A picture that is sent again, to meet a
  wish or after a loss, keeps its number, and the engine gets it as `again` (7.2). The process compares it with the last picture it took, so one that was lost
  counts as new. An `R` for another picture than that is refused: the one before it would be shown as current (decided 2026-12-22).
- **What comes in is a stranger's.** The head, the PNG's size, its length and its chunks are checked before anything is unpacked, and no more
  is unpacked than that size needs. Only the PNG's header, pixel data and end reach the decoder, and only when their checksums and each
  row's filter are right: the decoder writes a line in the log for each damaged picture.
- **One picture can still take long**: pixel data padded with empty compressed blocks took 0.8 seconds at 1280 × 720 and 3.6 at 2560 × 1440.
  How much each step unpacks does not tell it from a real picture, so whoever passes messages on must limit the time for each player.
- **The engine gets a full-size picture**, each pixel of a halved one repeated 2 × 2, so that places, sizes and areas are as ever. For a part it
  is black outside the places: nothing after this point can read an old pixel.
- **`Parts(start, exact, places)` goes with it**, through `PushInput.submit(..., parts=...)` and `Observation.parts`: where the 2 × 2 blocks
  begin, whether every other pixel was taken, and the place of each named panel. The engine then does not search for the start, and looks only
  for the named panels (6.3). What it did not look for stays as it was (7.3).

`rust/engine/src/asking.rs` works out what the sender is asked for (decided 2026-12-22):

- **The process asks, the sender decides.** With `--less` the process takes differences in the message `H`, and says in `W` how large the interface is
  drawn, the open panels' places, and what it wants now. `docs/displays.md` ("Sending less") has both messages and the sender's rules.
- **A place** holds all of a panel's readers' areas with 8 pixels around them, and the status bar's also the picture it is found by. A panel keeps its
  place until a part in which it was lost, or a whole without it.
- **A whole goes every 2 seconds, or every 5 while 40% or more of the picture changed.** So a panel that opens is found within 2 or 5 seconds.
- **A wish stands until it is met**, and gets a new number every 10 seconds. A refused message wishes a first whole, a lost panel a whole, and a status
  bar that stays away for 5 seconds a full-size picture.
- **The check strip**, true full-size pixels of the lowest rows, comes every 30 seconds or more. The process decides from it as from a full-size picture
  (`decided_start`, the one copy of that decision). If the sender halved otherwise, only full-size pictures are taken from then on.
- **The player can change the interface's size** in a window that keeps its own. When a strip has the right pixels and shows the normal size, what is known of that
  window size is forgotten and a full-size picture is wished; sending less then goes on. When the next full-size picture shows a doubled interface and a strip then shows
  the normal size again, the two do not go together, and only full-size pictures are taken from then on. The way back, to double size, is noticed by the status bar that stays away.

**Measured** on the 545 kept pictures from Chrome (about 60 player shops, mostly standing still; work item 2026-12-20 on server part 6a, implement round 4): every
value read from an `H` is the one the full-size picture gives. An `H` has 142 KB in the median and 568 KB at the 95th percentile, against 5.4 and 5.6 MB for the
whole PNG at 2560 × 1440; the 400 pictures of the longest share need 3.6 megabits a second in the worst minute. (Sizes of an `H` are OpenCV's times 1.27, as measured in Chromium.) Hunting and scrolling were not in them.

**Known limit:** the open minimap's lower edge (6.5) comes from wholes only, since its map's picture is black in a part. After "+" it stays at the bar until the next whole.

**Known limit:** after a loading screen that leads to another map, nothing is read until the next whole, up to about 5 seconds, since most of
the picture changed.

**Sending less, from a capture agent** (**planned, not built**, milestone 4). A whole 1920 × 1080 lossless frame is a few hundred kilobytes, so 4 frames per second is a
few megabytes per second: fine on one computer or a home network, heavy for a hosted service. So an engine can
ask its capture agent to send **only certain areas** (the panels it has found plus a margin, as positioned
crops), with **a whole frame at regular intervals** (every 5 seconds by default) and whenever the engine asks.
The engine asks for a whole frame at start-up, after a window size change, and when a panel is lost. Panels that
open later (the inventory, the party list, extension panels) are found in the next whole frame, so in this mode
they are noticed up to one interval late. Analyzers that need whole frames, and programs that ask for frames
(section 12.7), receive only the whole frames.

The engine sends the agent only these instructions: **which areas to send** (a list of rectangles, or "whole
frames"), **send a whole frame now**, **the interval between whole frames**, and **the frame rate**. Frame
inputs that cannot take instructions (pushed frames, replay) are simply used as they arrive.

**Frame rates.** What LeafPeek records, counts or decides goes by 1 to 5 pictures a second. Rules in this document that count passes or
observations assume at least 1 per second; below that, an engine still runs, but events may be late or missed, and nothing
says so. Above 5 the rules that ask for a second look at the game, and the counting of gain messages, have not been tried: two looks would then be
less than 0.2 seconds apart. Milestone 4 measures how low hosted services can usefully go.

**Looks, and the pictures between them** (decided 2026-12-28, work item `2026-12-28-the-setting-for-pictures-a-second-goes-higher-and-1-reads-as-fast-as-possible`). `leafpeek run` can read more than 5 pictures a second, and then tells two kinds apart:

- **A look** is what all of this document's rules mean by a picture. The game state, the events, the recordings and reports, and the plugins that count go by looks alone. Two are never less than 0.2 seconds apart, but for the window
  "Select a world/channel" (6.5).
- **A picture between two looks** is for showing alone. It has a type of its own (`Between`, `rust/engine/src/now.rs`), which the engine's rules and the recordings do not take. At 10 a second there is one between two looks, at 20 there are three.
- **The "now"** is what the newest picture shows (`Showing`, there): the state of the last look with the newer readings laid over it. It is made afresh from each look, so it cannot go its own way. A newer reading of something that the looks do not read ends 1 second after the look whose value it replaced, however often pictures between read it again.
  While LeafPeek says that no picture comes, the now is the last look's state itself.
  An unusual change, such as a level-up, and another character's values are not shown before the looks have confirmed them (`rust/engine/src/glance.rs`).
- **When there is time** (`rust/engine/src/schedule.rs`): a picture between is left out before a look is. It is asked for only when taking and reading it fit before the next look, by the slowest of the last five. After one that ran out of its time, or was still being read when the look was due, none comes until five more looks have.
- **Not taken:** turning each rule that counts pictures into one that goes by time. The code has 113 rules that depend on the pace, and 44 of them decide what is counted or recorded. One forgotten there would put a wrong number into the records without anybody noticing.
  One forgotten here only follows 5 pictures a second.

| Follows every picture | Goes by looks |
|---|---|
| HP, MP, EXP, level, job, name and map on the web page | World and channel |
| The pictures a second on the dock and the page | The dock, the cards and where they stand; the sentences on what does not read |
| The Debugger's outlines and labels, and its list of recent events | The rest of its card, and its marks for what does not read, which would flicker |
| Where the labels beside a shop's rows and the lines beside a description stand (12.5) | What they say |
| | The lines beside the window "To sell", also where they stand and when they go (12.5) |
| | The Progression Tracker, Party Quester and the Market Analyzer's record; recordings, reports and captures |

**The player chooses the rate** (2026-12-23) with the core's setting `pictures_per_second`, from 1 to 20, or -1 for no limit (until 2026-12-28 from 1 to 5). Without a choice it is 10 in `leafpeek run` (until then 4), 4 in `leafpeek read` and `leafpeek events`,
and 2 where a page in a browser takes the pictures and reads them there.

- **It is a most.** The engine asks for a picture when it is done with the last one, so a slow computer reads fewer, each new, and none waits. No notice says that the number is not reached; how many are read stands on the dock and the page.
- **No limit** still has two ends: 1/60 of a second from one asking to the next, and after reading a rest as long as reading took. A picture that is the last one once more is not read again between two looks, and the rest after it is as long as copying took, so while nothing in the game moves about 5 a second are read.
- **On a Mac the number may not be reached.** Version 0.3, in Python, waited 60 to 110 ms for a picture there. Worked out from that, one picture fits between two looks up to about 85 to 90 ms, which gives 10 a second also without a limit, and from there on only the 5 looks are left. How long it takes in Rust is not measured yet.
- **In a browser every picture is a look,** so a page is told 5 at most, also for a higher number or no limit (`rust/host/src/in_browser.rs`).
- **A change holds from the next picture on,** without a restart.
- **One exception:** while "Select a world/channel" is shown, LeafPeek's own capture takes up to 8 a second (6.5). The setting stays as it is.
- **It exists only where it can be kept:** on a host whose input sets its own pace (`FrameInput.usual_rate`, `set_rate`), and on a `DrivenHost`, whose
  program takes the pictures and reads the number from `core_settings` or the view. Not for a recording, `leafpeek host-process` or
  `leafpeek browser-app`, where the sender sets the pace. So a server's player cannot raise it there.
- **The default is each host's own number,** so that every page shows the one that holds. Until the player chooses, the file says `auto`: a host with another usual
  number may use the same file later. A number chosen on a page is written as that number, also when it is the usual one.
- `leafpeek read` and `leafpeek events` follow a number chosen in the file too, from when they start, up to 5: they see looks alone.
- **Version 0.3 on the same files** takes no more than 5. It says that a higher number or -1 does not fit, and uses 4.
- **At 1 a second more is missed:** on a recording of busy hunting, 431 of the 604 EXP messages read at 4 a second, and 590 at 2. The EXP counted from the
  status bar was 4,718 of 4,730.

**When pictures stop coming.** If no pushed picture arrives for 3 seconds, the engine records the capture reason
`stream_lost` (section 5.2): a gap, with the stint kept. The usual rules then apply, including the identity check after 10
seconds (section 7.4).

**Security of the connection.** By default everything listens only on the same computer. `browser-share --network` and
`browser-app --network` let in the home-network addresses the user typed, without a password (section 2, decided
2026-12-17). On a Mac, the system lets one program hold 127.0.0.1 and another all addresses of the same port. So there a server
first tries to connect to its port, at 127.0.0.1 and, with `--network`, at the computer's home-network address, and does not start
when a program already serves it (decided 2026-12-19, the port-in-use item). On Windows the port is taken for one program alone. **Planned, not built** (milestone 4): accepting frame streams and plugin connections from other addresses, which
must be turned on explicitly, then requires a shared
secret (a token given to both sides) and can use encrypted connections (TLS, the encryption used by web sites).
Anything beyond that, such as user accounts, deciding which player may send to which engine, and keeping or
deleting frames, is the responsibility of the hosting application, which can also put its own web server in
front of LeafPeek. Inside a container, "the same computer" means the container itself, so the planned container
image (`docker/`) listens on all of the container's addresses and therefore always requires a token.

**Times and delays.** Event times are always the frame's own time from the capturing computer, so network delay
never changes the order or timing of events, only how soon they are announced.

## 6. Screen analysis

An engine turns each frame into readings with an **analyzer**. Sections 6.1 to 6.6 describe the built-in
analyzer, which matches templates of the game's own artwork and lettering. Section 6.7 describes how other
analyzers will plug in at the same point (**planned, not built**, milestones 1 and 5). Everything after the readings (group checks, acceptance, state, events,
helpers) is the same whichever analyzer produced them.

**The blocks in Python in sections 6 to 8,** and calls such as `Engine(helpers=[...])` there, show these interfaces as version 0.3 had them (at the tag `last-python`). In Rust they are `Panel` and `Reader` in `rust/reader/src/panels.rs`, `GroupCheck` and `ValueDefinition` in `rust/types/src/rules.rs`, and `Helper` in `rust/engine/src/helping.rs`.

### 6.1 Engine loop

One background thread in each engine runs a loop:

1. If there is no game window, wait for the frame input to find one (local capture looks every 2 seconds).
2. Get the next frame from the frame input. If there is no frame, pass the reason to the game state (it starts or
   continues a gap) and go to the next pass. All readers work on pieces cut from one frame, so every reading in
   one pass describes the same instant.
3. Work out the interface's size (section 6.2).
4. Ask each panel where it is (section 6.3).
5. Run every reader whose panel was found.
6. Build the observation (section 6.6) and hand it to the game state.

This loop runs for each look: 5 times a second at most, and fewer when the player chooses so (`pictures_per_second`, section 5.5). Between two passes the pictures for showing alone are read, by the same readers with a memory of their own. If a pass overruns, the next one starts late rather than
piling up.

Every reader runs on this thread, on every pass. A worker for slow readers or analyzers is not built.

### 6.2 Display mode: how the game draws its interface

The game world fills the whole window. The interface is laid out on a 1024 × 768 area that is centred left to
right along the bottom edge of the window, and is enlarged according to two in-game settings. The reference
project documents both, and milestone 0 measures them directly:

- **UI Size "Default"**: the interface is enlarged by window height ÷ 768, never below 1×, with smoothing.
  At 1920 × 1200 that is 1.5625×.
- **UI Size "Ideal"**: the interface is enlarged in whole steps only, copying pixels exactly: 1× below 1440
  pixels tall, 2× from 1440 up. Ideal has no filter.
- **"Default Ratio (Filter Applied)"**: under UI Size Default only, an extra sharpening step on the enlarged
  interface, which also changes its contrast.

**In full screen the picture is stretched** by the smaller of W ÷ w and H ÷ h, where the resolution is w × h and the frame
W × H, and centred. What happens to the interface depends on UI Size (milestone 0, question 4):

- **Default**: it is enlarged with the picture, with smoothing, so its scale in the frame is that stretch times the scale
  the rules above give for h. Scales such as 1.3177× and 1.9467× appear and count as `smooth`, or `smooth_filtered` with the
  filter on.
- **Ideal**: it is not stretched. It stays at 1×, `exact`, centred along the bottom edge of the stretched picture.

The resolution cannot be read from the frame's size, so in full screen the display mode finder, once built, tries the stretch of every
resolution the game offers. Under Ideal, the step to 2× depends on the height of the stretched picture: on a screen 1440 pixels
tall, 1024 × 768 in full screen is at 2× (`sizes-lg-2026-12-03`). At 2× every pixel is repeated (exactly in the Mac's own capture, as near copies in a browser's; see "Near copies from a browser" below), so the frame is halved before anything is read,
and extensions always see the interface at its normal size (`rust/reader/src/analysis.rs`). An exact double is halved by taking every
other pixel; near copies are halved by averaging each 2 × 2 block. Whatever looks at the halved picture after the readers (learning items,
a description's name and value lines, the minimap font, through `analysis.interface`) gets the readers' own picture, made the same way:
the two ways differ over the game's world, which is not doubled (work item
`2026-12-20-the-engine-s-two-halved-pictures-agree-readers-and-interface-take-the-same-pixels-when-the-interface-is`).

The **display mode** is therefore a pair: a scale, and a drawing method. The possible combinations are:

| Scale | Drawing method | When |
|---|---|---|
| exactly 1× | `exact` | Ideal below 1440 tall, or Default at 768 tall. At 1× copying, smoothing and the filter all produce the same picture, so the drawing method is not a question; this is one display mode, not three. |
| whole step above 1× | `copy` | Ideal from 1440 tall; also Default when height ÷ 768 happens to be whole (for example 1536 tall), where smoothing a whole-step enlargement, with or without the filter, may or may not differ from copying. Milestone 0 could not check this, because no screen here is tall enough |
| any other scale | `smooth` | Default, filter off |
| any other scale | `smooth_filtered` | Default, filter on |

**What exists** (`rust/reader/src/analysis.rs`): for each picture afresh, the engine tries normal size, an exact double, and
near copies of double size ("Near copies from a browser", below). It tells no drawing method. A status bar drawn at another size
is told from a covered one, and nothing of it is read ("As built", below).

**Planned, not built** (milestone 1): the display mode finder, from here to "The filter can be drawn", but for what "As built" says.

It is **detected, not configured**. The display mode finder takes the window's drawing size and lists the
candidates for it: first the combinations the table above gives for that height (usually two or three), then,
at lower priority, **the other whole step** (1× where the rule says 2×, and 2× where it says 1×). The reference
project keeps that extra candidate on purpose, because a user's report showed Ideal drawing at 1× on a window
1440 tall, where the rule says 2×. For each candidate, the finder draws the **anchors** (artwork such as the
"LV." badge and the HP / MP / EXP labels, which look the same under every font set) and compares them with the
frame. It keeps the candidate that matches clearly, and clearly better than the rest; a lower-priority
candidate wins only if it alone matches. Candidates that produce identical pictures (as at 1×) are merged before
comparing, so they can never tie. When no candidate wins for 20 passes in a row while a status-bar anchor is
visible at some scale, a `problem` event and the doctor tool say so, with the scales that were tried, rather
than staying silent.

- **While unknown** (at start-up, after a window size change, or when no candidate wins), detection is tried
  again on every pass, using whichever anchors are visible. Readers do not run until it is known, but panel
  finding and gaps work as normal. If the status bar is covered at start-up, detection succeeds as soon as it is
  uncovered.
- **Once known**, the display mode is kept. Detection runs again, in the background of normal passes, only when:
  - the window's drawing size changes (the mode becomes unknown at once);
  - the status-bar anchors are found in their expected place but match the known mode poorly on 8 passes in a
    row (this catches the filter being switched on or off, where the scale stays the same);
  - a fixed panel that was present has been absent for 8 passes in a row (this catches switching between
    Default and Ideal, which moves and resizes the status bar).

  In the second and third cases the known mode is **kept unless another candidate clearly wins**. A covered
  status bar produces no winner, so it can never cause a false mode change, and a reader failing never triggers
  detection at all.
- **A mode that drawing does not match.** When no candidate has won for 20 passes although a status-bar anchor is visible at
  some scale (above), readers return `None` with the reason `unsupported_display_mode`, and the `problem` event suggests turning
  the filter off if it is on. Detection goes on being tried. A covered status bar shows no anchor, so it only leaves the mode
  unknown.
- **As built (2026-12-18, work item `2026-12-18-tell-a-covered-status-bar-from-an-unsupported-display-setting`).** The readers
  read the interface at 1× and 2× only, so "visible at some scale" is checked for the LV. badge alone. When neither it, nor an
  HP, MP or EXP label (`covered`), nor the badge above a full-screen black bar is found, the status bar looks for the badge
  enlarged with smoothing, plain and filtered, to each scale UI Size Default can give at the picture's size (windowed at
  height ÷ 768, and each of the game's resolutions stretched to the picture in full screen), and reads nothing there.
  - **A browser's picture of a window** holds the title bar too, which the picture does not tell apart. The readers need no more than the picture's bottom, where the
    game ends. The scale needs the game's height, so such a window is known by its width: that of a game size, or twice that on a Retina screen, with at most 48 rows
    (or 96) above the game. Then only that game size's scale is tried, at the picture's bottom, and none in a window 768 tall or less, where Default reads. Until 2026-12-26
    the scale was taken from the whole height, or the game was looked for in the middle, so a browser's share of a window never got the sentence.
  - A score of `OTHER_SCALE` (0.79) or more gives one picture's internal reason `another_scale`. The badge at its right scale
    scored 0.973 to 0.990 in the Mac's real Default pictures; nothing else, on either computer, scored above 0.611.
  - Anything less gives `display_mode_unknown`: covered, or a screen that shows no bar.
  - `analyse` keeps nothing between pictures. A `DisplayModeCount` for each stream of pictures (the engine, `leafpeek read`,
    and one for each picture of browser-check) turns `another_scale` into `display_mode_unknown`, and into
    `unsupported_display_mode` from the 20th such picture in a row. A picture with nothing found neither adds nor clears; the
    bar at its normal size, a new picture size, or the window gone clears.
  - At the 20th, the engine gives one `problem`: "LeafPeek cannot read the game at this UI Size. Try setting UI Size to Ideal
    in the game's options." It is the one text everywhere: Ideal is untested at many sizes, and a picture cannot tell a window
    from a full screen of the same size.
    The log names the scales tried. The filter is not mentioned: at another scale the setting is unsupported with or without
    it.
  - When the count clears, the engine gives `problem_ended` with the same text. Both events are for plugins and other programs, and name
    the panel (`panel`: `status_bar`).
  - **The player is told by the status bar's sentence** (6.4, "The host says it in one line for each panel"; decided 2026-12-26, when this was
    joined to it), with the same words, and the host shows no notice for a `problem` that names a panel. `locate` names the part `bar` with the
    code `another_scale`. The sentence comes after 5 seconds of such pictures and goes with the first other one, so it never stands on a screen
    without a status bar (before play, the Cash Shop, a map change), over a covered bar, or without a picture. A notice that stood until
    `problem_ended` would have.
  - A picture sent in parts in which the bar was not looked for neither adds nor clears.
  - **Limit.** A browser that sends the picture halved, since the interface was at 2×, goes on so after a change to Default at the same window
    size, and the badge is not looked for at the scale it then has. The sentence comes once full pictures are sent again.
  - A moment without a picture for a brief reason (a time-out, a failure, a missing permission) keeps the count, so that an
    occasional one cannot keep it from reaching 20. The engine compares what holds with what it last passed on, so a picture
    whose handling fails loses neither event: they are given at the next picture.
  - The doctor does not report the display mode yet (work item 2026-12-18-the-doctor-reports-the-display-mode).

**The filter can be drawn** (**planned, not built**, milestone 1). Templates under `smooth_filtered` are drawn from 1× templates, like `smooth` ones, and then
sharpened as the game does it: the enlarged picture plus 1.1 times its difference from a copy blurred by 0.55 × scale
pixels (the reference project's model). Milestone 0 found that this matches real filtered frames at 1.318× and 1.406× almost as closely as
plain drawing matches unfiltered ones. No larger filtered scale has been recorded, so a filtered mode at a scale whose
frames do not match stays `unsupported_display_mode` (above), and is not guessed.

**Near copies from a browser.** A browser's screen sharing sends video pictures, which keep colour only once per 2 × 2
block and change pixels by a step or two, so a doubled interface is no longer an exact copy, and its blocks can start on an
odd row. When a picture at least 1440 tall shows no status bar at normal size, the core averages each 2 × 2 block from each possible
start, keeps the starts at which the status bar is found, and of those reads the one at which the pixels around the status bar
differ least inside the blocks. Other panels play no part in that choice. Learning items reads the same averaged picture there. The same path also reads exact copies that the
exact test turns down (blocks that start on an odd row or column, an odd width or height, black bars along the bottom), which
were not read before. The status bar's
readers accept the slightly fainter white digits, bracket corners and bar that this leaves. At normal size nothing averages
the blocks, so the numbers and the level's tiles are told from the bar by brightness, which a browser keeps for every pixel;
a level digit is a pixel that is white or very bright. Found with Chrome on Mac
(work item `2026-12-05-read-double-size-interface-pictures-from-a-browser-s-screen-sharing`); other browsers are untested.

**Job and name in a browser's pictures** (work item `2026-12-05-tell-a-covered-job-or-name-from-a-browser-s-colour-noise`, only with the flag below). The bar
behind them has a known colour, and a pixel that differs from it counts as a cover. Three things are different there:

- **The first column is judged by brightness alone.** Chrome gives each 2 × 2 block the colour of its left column. Where that is the dark column beside the
  bar, the area's first column loses part of the bar's tint. Before this, such a share showed no job and no name at all.
- **A name's edge must show.** The game draws one colour, (69, 62, 56), directly above, below and beside each letter, on the Mac and on Windows. Each of
  those pixels must be within 2.0 in brightness of it, and every other pixel within 2.0 of the bar's. How much darker a picture is as a whole is taken
  from the bar's average: on Windows the bar mixes two colours a step apart, and a ratio of single steps was 1.6% off.
- **The bar's tint must show around a name,** red less blue within 3, because a cover one or two rows high loses about half of its own.

Drawn names on the bar of Windows use up to 1.7 of the 2.0 and 2.9 of the 3, so in a picture with even a little noise some names there are not read.

The last two refuse most covers that the check before let through, such as "hana" read as "nana" under a thin grey cover. What can still give a wrong name is a
cover of nearly the bar's own colour over whole letters at the end, which looks like an empty bar, and, if the picture is noisier than Chrome's were, one
row hidden in an "l", which leaves an "i".

The program that supplies the pictures says whether they come from a browser: `analyse(..., browser=True)`, `Engine(browser=True)`,
`Host(browser=True)` and `leafpeek host-process --browser`, for a server whose players share from a browser; `leafpeek browser-check` always
does, and so does `leafpeek browser-app`, which reads a share kept by `leafpeek browser-share` (docs/displays.md). Extensions ask `leafpeek.extend.from_browser()` while they read (section 12.6), and each area says so in `ReadArea.browser`.
Only then do the inventory and shop readers use rules that tolerate near colours, so the Mac's own capture is read exactly as before.
At double size, with that flag (work item `2026-12-05-read-the-inventory-and-shops-from-a-browser-s-screen-sharing`):
the shop's coin is found by a tolerant search when no exact copy is there (and the inventory's title too, although its black and
white came through exactly in Chrome); pixels within 12 of the shop's and the inventory's own colours are put onto them; shop text
is told by brightness (ink 51, backgrounds at least 149), and a row is still read only when every other pixel is near a background
colour or beside the text; empty slots within 8 of their grey; counts by brightness, with each row's fill colour deciding whether
part of a further digit shows (in the game's own pictures the white cloud of one item, the Moon and Sun Cape, has such a colour beside its count, so what stands there is kept as a picture, and the count is read
where all 88 pixels of the next digit's place are exactly those: `slots.ART`, 2026-12-26); and items are named by their nearest kept picture (`leafpeek/tables/item-pictures`, docs/items.md).
The tolerant search lists the places its first colour fits with OpenCV's `findNonZero`, in the order NumPy's `nonzero` gives
(row by row, left to right), which can decide between two places with the same score. It is about twice as fast on a large picture:
with the status bar not found, a 3840 × 2160 browser picture's inventory and shop searches take 19 and 16 ms instead of 34 and 32
(work item `2026-12-03-tell-a-covered-status-bar-from-an-unsupported-display-setting-and-search-large-frames-faster`, which
also says why looking first where a window was, or searching a reduced picture first, were not taken).
Since then, while more than 8,000 places are left after its first colour, the next one is also tested over the whole picture, and
the places left are scored together in whole numbers, a sample of every 3rd row and 4th column first: a place whose sample alone
reaches the limit cannot be near. The exact search compares its first two pixels with OpenCV, the description's dots are listed
with `findNonZero`, and `_spread`, which tells where a browser's doubled blocks start, is worked in whole numbers. Each gives exactly
the answer it gave before, on any computer, and nothing is kept from one picture to the next: on the owner's 2560 × 1440 browser
pictures reading takes 36.6 ms instead of 42.4 (work item
`2026-12-21-find-the-panels-faster-in-browser-pictures-look-near-where-each-was-last-and-search-for-the-description`, which measured
again why looking first where each panel was last would not keep the answers, and why the description's search cannot use it).
Putting near colours onto the game's (`leafpeek.engine.colours.snapped`) gives the same copy colour by colour on 8-bit values
from 256 pixels, and keeps the way before on smaller areas, where it is quicker. An open shop's window of 376 × 461 with its 12
colours takes 12 ms instead of 62, and a browser frame with a shop open about 99 ms instead of 147 at 2560 × 1440. Most of the
rest is the search for the pointer's hand over the shop's pale background; the ways to make that cheaper that were measured
would change which of two equally fitting hands is kept, or save nothing while the hand is over the shop (work item
`2026-12-18-read-an-open-shop-in-a-browser-s-picture-in-less-time`). The search for the hand was then changed twice (work items
`2026-12-21-find-the-pointer-s-hand-faster-in-browser-pictures` and the second round, below); how it works now is described there.

**The second round of 2026-12-22** (work item `2026-12-22-read-each-picture-faster-second-round-skip-what-did-not-change-and-make-npc-shops-cheap-enough-for-a-browser`)
was made for the player's browser, where LeafPeek ran as Python compiled to WebAssembly and reading took 2.5 to 3.5 times as long as on the desktop. Besides the kept answers of section 6.4:

- **One look-up for all finders.** Every picture is searched for the same few colours. `find.fitting` tells for up to eight ranges of colour at once which pixels
  fit, with one table look-up for each channel. In a browser that takes 2.2 ms for one range and 5.5 for eight at 1280 × 720, where `cv2.inRange` takes 1.5 for each. Only the ranges are remembered from one picture to the next, and any
  order of asking gives the same answers. A range that was not known when the picture was looked up is tested directly. Where the near search finds nothing, the exact search is left out (`Finder.places_or_near`), since an exact copy is near too.
- **The pointer's hand** (`pointer._by_counting`). Two masks of the area are transformed once each (Fourier), which serves every form, and one transform back for each of the 7 forms gives both its counts at every
  place: 9 transforms for each block of the area. Counts are whole numbers and are
  rounded to them; the few places left are counted pixel by pixel. Counting decides only where it is more than 0.125 of a pixel clear of every limit, far more than a correlation's
  error (6e-5 measured on Windows). At an exact tie the tests of before are asked, over the same boxes, so the hands found are the same on any computer. The area is worked in blocks of 144 pixels.
- **The description's dot** is looked for on every third pixel of every third row first. A place whose four corners look like the dot too is no dot, which rules out a blue sky or roof at once. Only a picture
  with more than 6,000 such pixels is tested whole.
- **The interface's size.** Of the four halved pictures only the pieces in which the status bar is looked for are made, and the whole of the one that is chosen.
- **Near colours** (`colours.restored`, `in_inks`): the channels are tested first, and brightness is worked out only for the pixels left. It is worked out channel by channel (`colours._bright`), never as a matrix
  product: NumPy can round the last bit of that otherwise for one pixel than for many, and a pixel exactly at a limit would then get its colour by how many others are tested with it.

**The hand in the game's own pictures** (decided 2026-12-29, work item `2026-12-29-the-mouse-s-hand-is-looked-for-first-where-it-last-was`; `rust/reader/src/pointer.rs`). While a player's shop is open, this search took the most time.

- **One square for all forms.** Squares of 4 × 4 pixels stand in all nine forms of the hand, pixel for pixel. LeafPeek takes one that stands exactly once in each form, and one search for it finds every hand that lies wholly in the picture.
- **If exactly one whole hand is seen in a window,** it is the pointer, and nothing else is looked for. Otherwise pixels are counted as before, but only along the window's four sides, where a hand can be cut off.
- **The hands found are the same as before,** and none depends on an earlier picture. The hand's last place was the first idea. It is not used: it cannot show that no second hand is there, and in more than half of the stored pictures with a shop no whole hand is in sight.
- **A new form of the hand** may lack the square. LeafPeek then takes another one that all forms share. If there is none, it counts everywhere as before, which is slower, and a test fails so that somebody notices.
- **A browser's pictures** keep their way, since their colours are never exactly the game's.

**The third round of 2026-12-25** (work items `2026-12-25-faster-third-round-every-other-pixel-the-status-bar-s-texts-and-the-gain-messages-and-no-memory-left-behind` and
`2026-12-24-the-gain-messages-read-a-little-faster-two-shortcuts-with-the-same-answers`) was made for LeafPeek's own capture. Every answer stayed the same:

- **Every other pixel** of an interface at exactly double size is taken by OpenCV (`analysis._every_other`): 0.1 ms at 2560 × 1440, where NumPy took 2.4, and learning took it a second time. Pictures sent in parts at double size go the same way.
- **The exact search** tests its second pixel over the whole picture only where the first one leaves more than 1,000 places (`find.FEW`).
- **The gain messages:** one multiplication asks all 21 phrases at once, and the exact check decides on those it leaves. An item's last bracket is asked for before the whole line is worked out.
- **A browser's white line** of a description is looked for channel by channel. Of the channels' own limits only blue's is asked for: over all 16,777,216 colours, one whose green or red is too far off is never bright enough.
- **The hand's counts inside an area** (`pointer._Inside`) are held for an area of 32 by 32 alone, 16 KB for each form, and every larger area takes its numbers from there. They were held for each of the 32 sizes used last, which came to 600 MB with the
  mouse on equipment, since an area cut from the picture at a description has a new size nearly every time. These counts and the picture's own (`pointer._correlated`) are rounded to whole numbers, since a correlation is up to
  0.00018 off them on Windows: a hand exactly at a limit is then found on every computer.

Learning is left out for such pictures, but items learned from the game's own pictures can name items in them (section 6.5, "Learning"). With nothing open, the tolerant searches add 4 to 5 ms to a picture (4.2 to 4.75 ms measured on the nine Chrome pictures, against a limit of 5 ms; most of it is the title's and the coin's searches); looking for other panels
only in the halved picture, once the status bar is found only there, saves more than that. The interface at normal size, where
these windows' one-pixel text loses its colour, is its own work item.

Readers are not given the display mode: they always see the interface at its normal size.

### 6.3 Panels

A **panel definition** says how to find a panel and where its areas are:

```python
class PanelDefinition(ABC):
    name: str                         # "status_bar", "minimap", ...
    areas: Mapping[str, AreaSpec]     # area name -> rectangle at 1×, relative to the panel's place

    def locate(self, pixels: np.ndarray) -> PanelPlace | Reading: ...   # its place, or a reading with the reason there is none
```

On every pass the engine gives every panel definition, built-in or from an extension, the whole picture with the interface at
its normal size. Nothing is remembered from the picture before. When `locate` answers with a reason, such as `not_open` for a
closed panel, the panel's readers do not run, and their values are `None` with that reason.

**A panel that nobody needs is found and not read** (decided 2026-12-24). The host tells the engine which panels somebody needs (12.5); an engine by
itself reads all of them. The others are looked for like these, but their readers do not run: the values are `None` with the reason `not_needed`, the area keeps its
place and has the same reason, and what the search says of parts that do not read is left out. Only a panel that was found has this reason. One that is not open keeps
`not_open`, since new item pictures are learned only while no description is open.

Looking for them costs little and is worth it: the overlay keeps clear of every open window, a plugin knows that a shop is open though it does not need
what stands in it, a sender of parts goes on naming the panel, and it is read with the next picture once somebody needs it.

**In a picture sent in parts** (5.5) only the panels it names are looked for. The values of the others are `None` with the reason
`not_looked_for`. A named panel that is found, but whose areas do not lie wholly inside its place, has moved: it is not read, and the reason is
`moved`. What of an area lies off the picture does not count. Such a panel, and one that is not found, is **lost**: its values are no longer
visible and its areas are gone, until a whole picture shows it again. For one that is not found the reason is `not_in_its_place`, never
`not_open`: it could be open where nothing was sent.

The gain messages are placed by the right edge of the game's picture, which black bars tell, and columns that were not sent are black too. So in a
part each right edge the game can have is tried, and the one that puts the panel in its named place counts. When none does, or more than one, the panel is lost.

Finding a panel does not prove its contents are visible: an inventory window can cover the EXP numbers
while the "LV." badge stays in view. So **each reader also checks its own area** before reading, using the
surrounding structure it expects (for example the brackets and bar edges around the EXP numbers). If that check
fails, the reading is `None`, with the reason `covered` where the reader can tell (the name and the job) and `unreadable`
otherwise (the status bar's numbers).

### 6.3a The screens before play

Decided 2026-12-25. On the login, "Select a world/channel" and "Select a character" only the world and the channel are read (6.5), so the engine says when one of them is shown
(`Looked.before_play`), and the overlay is minimized there (12.8, "Before play").

**The book.** The game draws the same open book behind all three. Four pieces of the book's edge are its marks (`rust/reader/src/before_play.rs`), each compared in grey by
correlation at its one place, and three of the four must reach 0.9. In 163 stored pictures with the book at least three did; in 8,061 others the best single mark reached 0.705.
A picture that is not in colour, or not of whole bytes, never shows it. They are looked for only where they were measured: at 1366 × 768 and at 2560 × 1440, where the same book is 1.875 times as large
(measured on Windows' own capture; the login screen itself and a browser's picture there are untested), also with a browser's title bar above and at twice the size. Only the four pieces are compared and halved, never the whole picture unless the book is found. At every other size the book is not
recognised, and all is as if there were no such screen. A size is added by measuring the marks there, never by searching for them.

**From pictures to before play** (`rust/engine/src/before_play.rs`):

- The status bar is asked first, so a picture of play costs nothing more. It ends before play at once, also where something covers its badge.
- One picture of the book begins it.
- Pictures of anything else end it after 2 seconds, so that a status bar that cannot be read does not keep the overlay minimized for the whole session. The black pictures between the characters and the game took
  1.5 seconds at the most. They never begin it, since a map change is black too.
- Without a picture it stays as it is, and a window that is gone or replaced begins anew. In a picture sent in parts only the status bar counts. A whole one that is sent again
  can begin it, since the page may have sent the same picture in parts before; but it is no second picture of something else.

`Looked.played` says whether this window of the game has shown a status bar yet. Together the two say whether a picture shows play, which is asked before anything is saved by itself (12.8).

### 6.4 Readers

A reader reads one area and nothing else:

```python
class Reader(ABC):
    name: str                         # "exp_text", "level_badge", "hp_text", ...
    panel: str                        # which panel it reads from
    area: str                         # which area of that panel
    produces: Sequence[str]           # the values it reads (section 7.1)

    def read(self, area: np.ndarray) -> dict[str, Reading]: ...   # every value in `produces`
```

`area` is the area's pixels, blue-green-red, with the interface at its normal size. The array is read-only, so one reader cannot
spoil the frame for another. While it reads, a reader may ask `from_browser()` and `font_set()` (`rust/reader/src/panels.rs`); the engine runs the helpers with the same answers.

Rules every reader follows, built-in or from an extension:

1. **Never guess.** If any character is doubtful, the value is `None` and the reason is recorded. A wrong value
   is far worse than a missing one, because every program trusts it.
2. **Check its own area is visible** (section 6.3).
3. **Only checks that need nothing else.** For example, HP must not exceed max HP. Checks that need other values
   belong to group checks (section 6.6).
4. **No memory of earlier frames.** Comparing with earlier values is the game state's job.
5. **Pure function of its inputs**, so it can be tested on saved frames without a running game (section 13).

Characters are recognised by comparing against templates of the game's own lettering at its normal size, the same
idea as the reference project. General-purpose text recognition (Tesseract) is allowed only for free text that can
be checked against a known list, such as map names (section 11), and any result not in the list is `None`. Nothing uses it.

**Work shared within one pass.** The built-in readers share some work within one pass: while `analyse` runs the readers,
`leafpeek.extend._frame()` gives the picture their areas are cut from (the interface at its normal size, read-only) and notes
that last only for that pass, and `Frame.place(area)` says where an area lies in it. This is not part of the extension
interface (a reader still reads one area); outside `analyse` and on another thread `_frame()` is None, for a copy of an area
`Frame.place` is None, and a reader then works alone. A note holds only what any reader would find of the picture. The
pointer's hand uses it: the game draws one pointer a picture, so once one window's search finds exactly one hand wholly inside
the picture with every pixel exact, every window from then on, the one searched included, takes that hand instead of searching
(`SHARE_THE_POINTER` turns this off). Over the interface's grey that is exactly what each window's own search gives. Over
black it can be less: there a window's own search can also find other forms at the hand's place, whose pixels outside the true
form are black like the picture, so its mask has a few more pixels (1 to 7 in the code review's made-up pictures). The
shared answer is the true form's part alone, unchanged, so it lacks only pixels the hand does not cover; every pixel the hand
covers is still marked, so a count it hides is never read short. The answer can depend on the
readers' order only where a window searched earlier found a placement that is not the pointer, and in an accepted limit: a
whole hand picture that is not the pointer, in a window searched first, would hide the pointer in a later one; the game is not
known to draw one, and the replay of every Mac recording changed no reading (work item
2026-12-14-one-pointer-finder-per-frame-shared-by-slots-shop-rows-descriptions-covered-dot-and-the-level-reader).

**Which part did not read** (decided 2026-12-23, work item `2026-12-23-leafpeek-says-what-it-is-reading-now-and-exactly-which-part-of-it-cannot-be-read-and-why-on-the-web-page-and`). A reading says that a value is
missing, and one reason. Beside it, a reader can name each part that failed: `Reading.of(value, unread)` and `Reading.none(reason, unread)` take a list of
`Unread(part, code, facts, place)`, for example the fourth line of a description's stats with `value_unread`.

- **No text of the game.** Its extension declares every part, code and fact in `Extension.reasons`. A fact is a whole number, or one word of a declared list. The engine leaves
  out whatever else a reader says, and logs once that it did, without the words.
- **It changes no reading.** It is left out when two readings are compared, and an error in it loses that part alone.
- **It costs nothing where all reads.** A reader asks why only after a part has failed. The hand on a name is searched only where an edge of the picture can have pushed the box under it,
  and only once until a pixel of the name's line (or of the dot's place) changes by more than a browser's noise does (`while_alike` in `rust/reader/src/kept.rs`, the one memory that goes by nearly the same pixels, for reasons only).
- **It says only what is certain.** `covered` needs something that was found there. A search that gave up says `gave_up`.
- **It stays only while the place is known.** In a picture sent in parts, what was said of a panel that was not looked for stays if the panel has an area. A box of which nothing reads has none and is not asked for, so a box that
  was closed would be called open until the next whole picture.
- **Places** are in the reader's area; the engine gives them on in the picture's pixels. What `locate` says stands under the name of the panel's first reader.
- **How it travels:** `analyse(..., unread=[])` fills the list, `engine.state.unread()` has those of the last picture, and plugins get them as `State.unread` with the values of the same picture.
  Nothing of it is stored or logged, and it is not in a report's `readings.json`.

So far the item descriptions, the rows of a player's shop and the status bar (only one drawn at a size that is not read) name their parts (docs/plugins.md, "Parts that do not read").

**The host says it in one line for each panel** (2026-12-24, `rust/telling/src/now.rs`, the view's `now`), whichever plugins are on:

- **One place for the words,** `leafpeek/reasons.yaml`, for every display. A test asks for a sentence for each code that a built-in reader declares.
- **It says that something reads only where it is checked:** the item's name and stats, a shop's seller and rows, and the map's name. Of the other panels it says only that they are in the picture.
- **Calm.** A part is named once it has failed for one reason for a second, over at least two pictures, and no longer with the first picture in which it does not. Each part has its own time, so one that always fails is said beside others that come and go. Covered rows change with every movement of the mouse, so they are said after 5 seconds and without their numbers: over 676 seconds of real shopping
  (2026-12-24) the sentences then changed 3 times a minute, and 10 times when they were said after a second and with their numbers. A panel that is not open says nothing.
- **Not twice, and never by nobody.** A plugin marks, in each drawing, the parts of its panel that tell what does not read (`Explains`), so the host knows no plugin by name. The overlay's line gives way to a marked part that is drawn: not on a folded card, in a hidden group, or behind "N more".
  Each stat and each row that LeafPeek's sentence names must be marked by itself: compared by their codes alone, a line about STR silenced the sentence about STR and DEX.
  A declaration in `plugin.yaml` did not do: the Market Analyzer says nothing in some cases, such as of a name whose letters do not read, and then nobody did (2026-12-24). The page has the host's sentences on the Overview alone,
  and leaves the marked parts out of the plugins' cards there. A plugin's own page keeps its own words. Since the cards that plugins give stand above "What is read", the Overview's heading has one short sentence beside it,
  chosen as the overlay chooses, also of what a plugin tells on its panel, which the Overview does not draw.
- **The overlay's line is no notice,** since nothing is wrong with LeafPeek. It is placed last and moves nothing: under the dock, else under the notices, right of the dock or above it, else nowhere.
- **A row that something covers, and a map's name that is not in LeafPeek's list, are said on the page only.** The item details cover rows whenever the player opens them. The name may be of a map that the
  list lacks, or have a letter misread, as with Ellinia on Windows: so the sentence says "as read", and never that LeafPeek does not know the map.

**The Debugger shows every one of them** (2026-12-24, `plugins/debugger/unread.ts`), in each picture as it is:

- **An outline at its place and a line beside it,** in the drawing group of its reader: the part, the reason and how far the reading came in plain words, then the reader's own words in brackets, as in
  `a. line 3 (Weapon Def.) of 5 found: label read, value not [stat value_unread]`. An agent finds the code by them.
- **The words say what the reader saw where it gives the code, and no more.** A line without white ink says `nothing white in it, so no value; label not tried`, since the reader looks for the value first. A test has a picture for each code.
- **Parts of one kind that fail for one reason share a line,** and each keeps its outline. At most 6 lines of a reader stand on the game, and the last says how many more the panel has.
- **No line lies over the item details, over another text of the Debugger (such as HP, or a row's number) or beyond the picture.** The lines of the details stand right of them, else left, else below or above. Those of a shop's rows are placed after them: left of its window, else right.
  Letters join a line to its part where the two are not level.
- **Without room a line is shortened before it changes sides:** first the reader's own words go, then its age, then what did read. A line of item details that must be cut has the names of its stats left out first, since its reason stands at its end. Only when no line with its reason fits on either side does the short word stand alone, as in `3. covered`. Where not even that fits, a row has its number alone, and another part its letter; and where these would lie over something too, the outline stands alone. The panel has the whole line. A place that was past the list's end, and of which nothing reads now, says so in each shorter form, down to `3. no item?`.
  The same holds at every text size. A plugin cannot measure a text, so the Debugger counts each letter's width (`WIDTHS` in `plugins/debugger/geometry.ts`): never less than is drawn on the Mac, and at most about a seventh more.
- **A row that is remembered** stays violet, and its line says how old it is. It adds `page perhaps left since` where the helper says `left` (8.4).
- **Only in `descriptions` does the fact `box` say which item a part is of.** For any other reader it is a fact like the others. No fact breaks the drawing: a place farther than 20,000 pixels from 0, and what would make the drawing too large for the host,
  is left out, and the panel says how many. It also says of how many places perhaps no outline can be seen, being outside the picture as far as is known, or of size 0.
- **Nothing drawn changes what is read,** since the overlay is not in LeafPeek's pictures (12.5).

**Every reader runs on every pass, and slow steps keep their answers** (work item `2026-12-22-read-each-picture-faster-second-round-skip-what-did-not-change-and-make-npc-shops-cheap-enough-for-a-browser`). No reader is ever skipped. But much of what readers look at is the same as before: of an NPC shop's rows 73 to 97% are the same as in the picture
before, and of the inventory's slots 69 to 100%. Whole panels are not (measured on 2026-12-21: 0 of 99 and 0 of 107 repeated). So a step inside a built-in reader can be marked with `@kept`
(`rust/reader/src/kept.rs`), and is then worked out once for exactly what it is given:

- **The key is everything the step is given:** all the bytes of its pixels, their shape, its other arguments, whether the picture is a browser's, and the font set. The whole key is compared, so two different
  pictures are never taken for one.
- **Rule 4 holds.** The same pixels always give the same answer, whatever came before; only the time differs.
- **A marked step cannot use anything else.** While it runs, `_frame()` raises an error, and arrays it gives back cannot be changed. It must not count, log or change anything.
- **The engine owns the memory** and hands it to `analyse(..., kept=...)`. Without one nothing is kept, and two engines share nothing.
- **It takes at most 10 MB for one engine** (`MOST_BYTES`), keys and answers of all steps together, counted in bytes. Past that, the answers asked for longest ago leave.
  When the engine has ended and its last picture is read, all of them leave.
- **Outside those 10 MB, the finders hold two values** (`rust/picture/src/find.rs`), as long as the program runs and for all engines together. `_last` is the picture searched exactly last with one number for each
  pixel (7 bytes a pixel: 6.5 MB at 1280 × 720, 25.8 at 2560 × 1440). `_fits` is the picture searched nearly last and which ranges of colour each pixel fits (4 bytes a pixel: 3.7 and 14.7 MB). Each holds
  one picture at most. At 1280 × 720 they take 10.1 MB together, or 7.4 when it is the same picture.

Marked are a slot of the inventory, a row of the NPC shop, a row of the player shop, the search for the pointer's hand, in a window and in each of its blocks, and the letters of the minimap's
title: skipping those was not worth it on the desktop (0.8 to 1.4 ms, measured on 2026-12-19), but a full title takes 10 ms in a browser. Since 2026-12-25 the status bar's job and name are marked too, which took 0.8 ms of each picture. The seller of a player shop is not, because refused names
are counted at every picture. A reader whose letters take long may still keep the last
texts by their exact ink, as the NPC shop and the descriptions do (work item 2026-12-06-read-the-minimap-title-only-when-it-changes).

### 6.5 Built-in panels and readers

These ship with the framework and are added through the same extension interface as any other. The status bar, the minimap and the window "Change Channel" are always read, and the others only while a
plugin that is on, or the program that made the host, needs them (6.3 and 12.5):

- **Status bar**: EXP (the number and percentage; the game shows the percentage alone from about level 57, which is not
  read yet, see the capability's gaps), level, HP (current/max), MP (current/max), character name and job. The EXP text is
  read only when it ends before the EXP bar's frame: its ink must end by the area's column 98 (up to seven digits, or eight
  with a one-digit percentage); a longer text runs into the frame, whose look under text no picture shows, and is refused
  (`unreadable`), never read short. By OSMS Data Explorer's table (section 11) a
  level needs 977,471 EXP at level 56, 5,684,790 at level 89 and 9,692,044 at level 99. That the game shows only the percentage from about level 57 comes
  from players' reports in the reference project's CHANGELOG (0.9.12-beta); LeafPeek has not seen that boundary. Together
  they put the number shown at most at 977,470, and even if the boundary were later, the number stays below 10,000,000
  through level 99 (work item `2026-12-05-read-exp-texts-of-ten-or-more-digits`). A name with a capital I or a lowercase l is not read
  as `character_name` (the two letters have the same pixels); `character_name_folded` gives every name with each I written
  as l, read for such names too. It tells characters apart (section 7.4), and plugins compare it with another name written the
  same way (the Market Analyzer's own shop); the plugin library's `same_name` does that comparison, so every plugin uses one
  rule. It makes no events.
- **Minimap**: the map, as one value, `map`: the `Map` from the table of the game's maps (`leafpeek/tables/maps.json`, with its
  ID, name, street, region and whether it is a town), or a `MapTitle` with every ID when maps share the title, such as Hidden
  Street's "Coconut Harvest". The minimap is found by its "WORLD" button, and its state by the "–" and "+" beside it. Minimized,
  its one-line bar "Street: Name" is read with the pixel letters of names (the gap before the colon is not
  fixed: 2 to 5 empty columns on the Mac, as in "Dungeon:" and "Victoria Road :", and 7 in the latter on Windows, so the street is read up to its last ink, alone; no street
  begins with another, so a cover over a street's end cannot leave another real street); full, its two lines are read with the minimap's own
  letters (section 9). Compact, it shows no name: the reason is `no_name_shown`. At a change of map the game
  dims the whole screen to black and back: for about a second the minimap is not found (`not_open`), and the last map is kept. A title
  is given only when it is read exactly, nothing covers its end, and it is in the table (`not_in_table` otherwise).
  A second value, `minimap_edge`, not announced, is the minimap's real right edge in interface pixels from the area's left: the
  WORLD button's right end (`not_open` when it is not found). The host turns it into the view's `minimap_right`, so the overlay's
  dock sits beside the minimap and not beside the much wider area the reader searches (the new overlay layout, 2026-12-15).
  **While an announcement runs** across the top of the game, the game halves the brightness of the first 23 rows, rounded down, and with them the minimap's buttons (measured on 82 pictures, 2026-12-25). So where the bright button is not found, it is looked for at half its brightness. A full title stands
  below those rows and is read as always. The minimized bar lies in them and is not (`unreadable`). Until then both values were missing for as long as an announcement ran, and the overlay's dock stood at its place for a minimap that is not found. Not in a browser's pictures.
  A third value, `minimap_bottom`, not announced, is the first row below the minimap, counted from the area's top (2026-12-22, work item
  `2026-12-15-read-the-minimap-s-height-so-cards-start-below-its-map-picture`):
  - **How it is found**: the minimap's frame lets nothing of the scene through. Its right border is followed down two columns until the lower right
    corner, 8 rows by 12 columns that are always the same, one drawing for the full minimap and one for the compact one. The minimized bar always
    ends 15 rows below the button's top.
  - **When it is certain**: every compared pixel must be exact in LeafPeek's own capture, and within 16 in each channel from a browser at double
    size (14 was the farthest measured). Anything over the border or the corner gives no value, never one guessed from a part.
  - **The pointer on the "–" or "+" button** hides the minimap's state, just when the player opens or closes it. The frame then says which it is: the
    whole border and one whole corner of either drawing, or the bar's whole right border and corner. No drawing fits another state's minimap.
  - **While an announcement runs** the border's first rows are at half their brightness too, as the button is, and are compared at that. The corner lies below them,
    and the whole bar in them. Not in a browser's pictures, where the button is not found then (2026-12-26).
  - **No reason is given** when the button is found and the edge is not certain. With one, the area would count as not read although its map was.
  - **The area stays 66 rows high**, since every display keeps clear of the areas it is given. The reader looks at the frame in the whole picture.
  - **The view** gives it as `minimap_bottom`. In 2,007 recorded pictures every open minimap had an edge, 142 to 226 rows down for the full one.
  From a browser's pictures at double size both values are read by near colours (2026-12-19, work item `2026-12-06-read-the-map-name-from-a-browser-s-screen-sharing`).
  The title's panel and the bar let nothing of the scene through, so each pixel's brightness is the game's to a step or two:
  - **The button** is found by `Finder.near` with limits of its own: green within 12, red within 55, blue within 110, since its orange takes much colour from its neighbours.
  - **The bar** is read by the same rules on a copy in exact colours. After the name every pixel must be within 1 of the bar's grey, as the game's windows have greys only 2 away.
  - **The full title's letters** are known as ink or not, and some soft edges lie just at that line. A browser's brightness cannot tell which side, so a pixel from 215.2 to 219.8 may be either. A letter needs two thirds of its ink to be brighter than that,
    because a cover can be as bright as a soft edge. Before the first letter and after the last one's shadow only the bare panel may show, within 3 in brightness and 5 in colour.
  A cover of the panel's or the bar's own colour over the last letters leaves a shorter title, as in LeafPeek's own capture. From a browser a cover within about 2 of the
  panel's colour can do so too; no even area of such a colour was found in 120 recorded pictures. At normal size nothing is read.
- **Inventory** (when open): the chosen tab, the mesos, and the item and count of each visible slot, as one value, `inventory`. The chosen tab is told by one pixel of each tab; while the game makes the chosen tab flash after a new item arrives in it, that pixel cycles through three pinks in place of its usual colour, and those count as chosen too (a tab that is not chosen flashes in greys). No such tab, or two, still give no tab (work item 2026-12-16-inventory-the-etc-tab-is-not-recognised-and-some-etc-and-equip-slots-stay-unnamed-from-the-owner-s-reports). Items are recognised by a fingerprint of their picture (`leafpeek/tables/pictures.json`),
  which is the same in the inventory and in shops. Equipment improved with a scroll looks the same; its description tells them apart. A slot is known, empty or unknown, and a count that the mouse hides in part is not read. The pointer's hand is found by its pictures, every form recorded (`leafpeek/builtin/templates/pointer-hand/`), once a picture in the game's pictures and shared by the inventory and shop windows (section 6.4), and once per window in a browser's pictures. The game draws a dragged item at half strength beside the closed hand, so that place counts as covered in the inventory too, and the hand is looked for a few columns beside the inventory's window, from where its item can reach in (`pointer.hand_dragging`). A closed hand under the small mouse picture is not known in the game's own pictures, and neither is the item it drags. A count is not read when the hand reaches into its next digit's place, also under a cooldown's dark band (work item 2026-12-19-inventory-a-count-under-a-cooldown-s-band-must-not-be-read-short-when-the-mouse-pointer-s-hand-covers-its); colour checks catch other covers (work item 2026-12-13-the-test-picture-of-the-pointer-s-hand-is-see-through-where-the-real-hand-is-white-check-counts-under-the). In the game's own pictures the check for whether the hand hides a digit or an item (`hand_hides`, used for the count and for `covered`) counts a pixel of the hand's colours only when black, white or the hand's own colours are on its four sides, as for every pixel of them in every form recorded; the check under a cooldown's band and the check for a digit beside the hand still count every such pixel. The rule is there because an item's picture can share the hand's lightest cream, as the Auto HP and Auto MP Potion Skills' light cyan does beside their count, and was taken for the hand (work item 2026-12-21-player-shops-on-windows-in-stock-rows-of-auto-hp-and-auto-mp-potion-skill-are-not-read-at-2560-1440-though). In a browser's pictures, whose blur mixes neighbours, every pixel near the hand's colours still counts, with one exception, only in the place beside a count: an area of them that touches a clearly bluer pixel than any recorded hand has is taken for the item's own, and when fewer than 8 others remain, the colours are not taken for a hand. It rests on pictures made as Chrome sends them, as no real one of these items is known (work item 2026-12-21-player-shops-from-a-browser-read-a-count-whose-picture-has-the-pointer-s-lightest-cream-beside-it-as-the).
  In a browser's pictures no fingerprint matches, so an item is named by the kept picture it is clearly nearest to (`leafpeek/tables/item-pictures`, one per known item, kept since 2026-12-06 by the owner's choice). Two items
  whose pictures differ less than the browser's colours do are both left unnamed; an item that has no kept picture and is that near to one that has would be named as it (an accepted limit, docs/items.md).
  In a doubled interface that begins a row or a column off the browser's 2 x 2 blocks of colour, two pixels of the game share a block. There the slot is compared with the kept pictures as Chrome sends them at that start (`as_sent` in `rust/picture/src/colours.rs`), at most 26 pixels off instead of 30, and 17 instead of 20 under a cooldown's band. The shipped pictures are worked out once for each start, and each learned one once for each start. A reader finds the start in the engine's note about the picture (`leafpeek.extend.Frame.start`, not part of the plugin interface); lined up, and at normal size, where no start is known, the game's own colours are compared (work item 2026-12-19-item-names-are-lost-when-a-browser-s-picture-starts-one-row-or-column-off-the-game-s-doubled-pixels).
  A slot the mouse covers only a little may be named there, where the Mac's capture leaves it unnamed.
  An item on cooldown, whose slot a dark band covers from below, is named there too (2026-12-19). The band begins at the first row with 2 pixels within 3 of the empty slot's darkened colour, when nothing below has that colour undarkened. When no picture is near enough as it is, the slot is compared with each picture darkened from that row, without the band's two soft rows: at most 20 pixels off by more than 15 in the band, and the next picture at least 15 more. The count is read when the band covers it wholly, and not when a pixel in the next digit's place is darker or brighter than anything under the band can be (work item 2026-12-18-name-an-item-under-a-cooldown-in-a-browser-s-pictures-such-as-return-scroll-to-my-home).
  A slot that is neither empty nor named says whether it is covered (`covered`): true when the pointer's hand is found over it, or the place where a closed hand draws the item it drags (whether or not it drags one); false when it is surely in plain view, but LeafPeek could not name its item; none when neither is certain. An item in plain view has no name when LeafPeek does not know it and, in a browser's pictures, also when it looks too much like another item; under a cooldown's dark band, which halves every difference, that happens to more items, and a band is not found where the item hides nearly all of the slot's background. A slot is in plain view only when every visible pixel of its one-pixel frame is the frame's colour, black or a shadow, at least half of each visible side is the frame's own colour, the empty slot's colour shows around the item, and the slot does not hold many pixels of the hand's colours. An item that shares those colours, or whose own colours reach over its frame, is therefore "not certain" (work item 2026-12-18-the-inventory-read-from-a-browser-s-pictures-names-the-items-the-player-has-already-taught-leafpeek-not-only).
- **Item descriptions** (when the mouse is on an item): name, +N, gender and game ID (of the version the gender names, when a male and a female one share the name; section 11), and for equipment its type, requirements, jobs, stats and remaining enhancements, as one value, `descriptions`. The worn item that the game shows beside it comes
  second. When the two do not fit, the game moves both, so the hovered one's `at_edge` (the game may have moved it away from the mouse) is also true when the worn item's box, 238 columns to its right, reaches near the picture's right or bottom edge, or stands there without its dot (2026-12-19, work item 2026-12-14-market-analyzer-a-worn-item-s-taller-description-can-push-both-boxes-up-together). For `at_edge` alone the reader looks past its own area, at the picture from the area's corner to the picture's own end
  (`leafpeek.extend._frame`, section 6.4), so the area's end is never taken for the picture's. It is worked out once for each description, and both values say the same (2026-12-19, work item
  2026-12-19-descriptions-the-end-of-the-reader-s-own-area-is-taken-for-the-picture-s-edge-so-two-descriptions-side-by). The background is see-through, so only pixels with exactly a text's colour count. So is one column of the box's border (column 228 of equipment, 280 of another item, from the white line's left end), and a long name can end right against it: where that whole column has the name's colour, as before a white window, the name's line ends there. Equipment is read completely or not at all, because a missing line would look like a missing stat. An equipment description whose dot the pointer covers (near the screen's bottom edge the game moves the box up, under the pointer) is found by its white line, its jobs row and its first stat's mark (searched mark first, since a white area holds thousands of white rows), and nothing is read of the whole picture's descriptions, even when another one's dot shows. The reason is `covered` only where the pointer's hand lies on the dot's place, and else `no_dot`: a name on two lines has no dot at all (2026-12-24). The search is bounded on any picture: when more than 64 places look like a box's line and mark, or more than 8 boxes are found (the game draws two at most; LeafPeek in Rust counts the dots in the same way), it gives up and the reading is `gave_up`, since one of them could be the box under the pointer. A description of another item whose dot is covered is `not_open`.
  An item's own picture can reach over the name (2026-12-25, work item `2026-12-22-descriptions-a-name-does-not-read-where-the-item-s-tall-picture-reaches-up-beside-it-as-with-crescent`). Its glow takes the letters a little off their colour, and its tip can stand solid under them, as with Crescent Polearm.
  So a name that gives no name of the tables in exact colours is looked at again with every pixel at most 25 off white or orange taken as that colour, and then without the pieces of that ink that lie wholly below the letters (rows 10 to 12 of the name). The first of these two looks at the pieces leaves single pixels, since a "y" has a loose one there, and so has the Mac's ")". The one glow recorded was at most 10 off, and the letters' soft edges at least 50.
  From a browser the same is asked of the browser's own pixels, in brightness: at most 25 off white, and 10 off orange, whose soft edges are nearer.
  A glow can also make a wrong name in exact colours: a "j" with its tail under it has the ink of an "i", and "Orange Striped Trainer" gives "Orange", an item too. So a name of the tables is looked at again as well, where near-coloured pixels stand in it or just after it, and the further look's name is taken.
  A further look takes only a name of the tables. Every look takes a white name only where the 12 columns after it show nothing but the box's own colour (rows 0 to 9, up to the box's end), since a stronger glow, the pointer's hand or a window there may hide a next word, and the first words can be another item's name ("Pink Bunny" of "Pink Bunny Cap"). It takes none either where the picture ends before those columns and before the box. Such a name is unread with the code `end_hidden`, in the game's own pictures also when no longer name of the tables begins with it, since a new item can be missing there. In a browser's picture a bright item behind the box takes the colours beside it out of the box's own, up to 29 off, and right names were lost so. There a name of the tables is taken without this check when no longer name begins with it and the game writes no gender after it, or when its gender is read; the others are allowed 16 off. The box ends at its border, which shows what is behind the box: where that is dark in all or some rows, the border's usual place in a box of either width says where it is. An orange name needs no such check: it is only taken with its closing "(+N)". A stronger glow mostly leaves the name unread. It can still leave a wrong text: with the Mac's letters one that no table has ("SF Ninia Mask"), and with both sets the first words alone, if they are an item's name in exact colours and the glow leaves what follows them in the box's own colours.
  On Windows the name is read with the windows set's own bold letters (section 9), and only a name the item table has is taken; a name with a letter not learned yet gives `unreadable`, never another name. The equipment's stat values (bold12) read only where their letters are learned (section 9); otherwise the description is given without its stats.
  A second value, `equipment_numbers`, not announced, has one entry for each of the same descriptions, in the same order: the stats and remaining enhancements, given also when the item's name or the word after Type or Attack Speed does not read, and the name and Type where they do.
  Its first entry also says where the mouse points (`mouse`), from the pointer's hand (decided 2026-12-22). The box follows the mouse at a fixed distance, 24 pixels further down with the line
  naming the item's maker, which is not read; the hand tells the two apart. In 260 pictures of the owner's Windows PC with a hovered description away from the edges, each form of the hand stood at one of the two, within a
  pixel. A hand anywhere else is of another moment than the box and says nothing. Where an edge of the picture has moved the box away, the hand alone says it. From a browser's pictures it is always none.
  By it the inventory's slot under the mouse is named where the hand hides the slot above or below it (2026-12-26, docs/items.md, "Pictures that several items share"). In 7,958 recorded pictures no hand stood at the wrong one of the two: 6 descriptions with the maker's line, 643 without.
  Since 2026-12-28 the box itself is a second witness (`has_makers_line` in `rust/reader/src/descriptions/edge.rs`): in the 18 rows that only a box with the line fills, at least 0.89 of the pixels had the box's colours in 10 recorded boxes with a line, and at most 0.29 in 1,189 without one. The maker's name must stand there too, in orange letters in the middle of the box. By the hand a slot is named only while the mouse rests; no picture is learned by it.
  Everything else must read (each stat's name and number, the remaining enhancements, the requirements and the jobs), or the entry has no numbers, because an unread part can mean that something covers the box. It is a value of its own so that `descriptions` stays whole: the learning of letters
  takes its `unreadable` as the sign to keep a sample. (2026-12-19, work item 2026-12-19-market-analyzer-record-the-price-of-a-piece-of-equipment-only-after-its-stats-and-upgrade-slots-were-read, its first part)
  From a browser's pictures at double size the same rules read each description on a copy in exact colours (2026-12-19, work item `2026-12-19-item-descriptions-read-them-from-a-browser-s-screen-sharing-at-double-size`). The box is see-through but its text is not, and a browser sends brightness for every pixel. So each part of the copy takes
  only the inks the game draws there, held closely in brightness (3 to 9 of 255) and loosely in colour; any other pixel counts as a cover. Four things differ from the own capture:
  - **The sender.** Chrome weighs colours differently on Windows and on a Mac. The orange of the jobs row tells which weights fit.
  - **A change in a stat** (light blue or red) counts only to the right of its opening bracket, since the half see-through edges of the bold white value look light blue.
  - **The dot** is found by its brightness, its colour, the pixels beside it and the box's tint below it together; one average difference cannot tell it from a round button. A box without its dot is found by its line, jobs row and mark, as above, with looser limits, because missing one would let the worn item be read for the hovered one.
  - **The box's own colour**, below the dot and at the box's edge, is looked for with a range 6 wider; with the exact range a pushed box was sometimes taken for a free one.
  At normal size nothing is read from a browser. An improved item's orange "(+N)" is read there with the same letters as in the own capture, so on Windows for an N of 1, 2, 3, 4, 6 or 7. With any other N, or another letter not learned, the name does not read: `descriptions` then gives nothing, while `equipment_numbers` still gives the stats and remaining enhancements.
- Each item in `inventory`, `shop` and `descriptions` has a `place`, relative to the reader's area and in pixels of the interface, so that plugins can draw on it. The Debugger shows every value, each kind in one of its groups of drawings, which the overlay can hide; a test fails when a new reader is not added to it, under one of them. An NPC shop's row or an inventory slot the mouse or a description covers now, and a count the pointer hides, is drawn from the Debugger's own memory of earlier pictures while everything read shows its list has not moved (`leafpeek.helpers.covered`, section 8.4), in violet with how many seconds ago it was read. A covered row of a player's shop is drawn the same way by `RememberedShop` (section 8.4; since 2026-12-24), the rule of the Market Analyzer's web page; a status-bar or minimap label whose area is not read now, or not read in the last picture, is the game state's last accepted value, drawn the same way. Work item 2026-12-13-debugger-overlay-keep-drawing-what-was-read-before-when-the-mouse-covers-it-from-the-game-state.
- **The part of the inventory's tab in sight** (`inventory_part`, not announced, 2026-12-24): the window shows 30 places and a tab can have more. A reader of its own reads the scroll
  bar, so that the inventory still reads where the bar lies outside the picture. It compares whole pieces, the arrows and the handle, exactly or, from a browser, within 60 in each channel and 10 in brightness (Chrome's were at most 27 and 2.4 off,
  a piece of the other colour 119 and 65). One handle, a blue arrow and no grey one give the row at which the handle's blue begins: 15 at the top, 166 at the end. A grey arrow, no blue one and no handle give `"whole"`.
  Anything else reads nothing, with the reason `covered`: a description lets the handle through darker, and that is never taken for one.
- **Learning** (`rust/engine/src/learning.rs`, only with `Engine(learn=FOLDER)`, as the host does): readers remember nothing, so a step after them records each new item once and adds the names it learned to `inventory` (`docs/items.md`). A picture is learned only while nothing covers it, judged by its slot's frame; an item's outline, shadow or own colours reaching over that frame are not a cover (`docs/items.md`). The four pictures that equipment scrolls share never get a name, whichever item they are seen with, and one kept earlier is taken away when the list is read (`items.scroll_picture`). It leaves pictures from a browser alone (`ReadArea.browser`).
  For a browser's pictures, `Engine(learned=FOLDER)` names a folder that another program learned in, and `name_learned` names the open inventory's items by the shipped and the learned pictures compared together (`docs/items.md`). The folder is only read (`LearnedPictures`), since `leafpeek run` holds its whole list in memory and writes all of it: two writers would undo each other's entries, and a browser's near copy could be saved as an exact picture. Only the program that starts the host can name it: `leafpeek browser-app` names `<data folder>/items`, and `leafpeek host-process` names none and has no option for it, so a server's players never share learned items. It happens after the readers, as learning does, so a report still shows apart what was read and what was added.
  Each new item is also told as a `new_item` event with `item`, `category` and `seen_in`; a picture without a name is recorded, but told only when its name is seen.
- **NPC shop** (when open, anywhere in the picture): the visible rows with names, prices and counts, the chosen tabs and the player's mesos, as one value, `shop`. A row is read only when every pixel of it is ink or a known
  background colour, so a covered row is None and never a shorter text. The row selected in the shop's list is orange with white text (the player's selected row keeps dark text). White counts as text only there: every other pixel of the line must have one of the selected row's colours, the rows of pixels just above and below the line must hold no white, and both lines must be white. From a browser such a row stays unread, since none was recorded there (work item 2026-12-19-npc-shop-read-the-selected-row-on-the-shop-s-side-whose-text-is-white). A name the game shortened is given in full when the tables leave one name it can be (of the chosen tab's category on the player's side), an equipment scroll's tier told by its picture as in the player shop; otherwise the row keeps the shortened text and no ID. A row's capital I's are decided by the item table, as in the player shop, on the player's side in the chosen tab's category; a name the table has in several spellings leaves the row None, and one it lacks is kept with the word-start rule's guess. Throwing stars that can be recharged have a button and a second price in their row, which are left out. The value is not announced (`ValueDefinition.announced`), because the mouse changes it many times a second.
  A row is read only when its name line and its price line begin at the game's column (`ROW_PEN`), as a player shop's must, for every kind of row and from any kind of picture. A cover of the row's own colour (in a browser's pictures, of a colour within 24 of it in each channel) cannot be seen, and what it left of a line passed as a whole one: "24,500 Mesos" read as "500 Mesos", and "Mana Elixir" as "Elixir", a name that learning could then have kept. Both lines of all 7,228 rows read in the real pictures begin there. A text that would begin with spaces is refused too, since spaces can explain a hidden beginning. The limit of 24 stays: a closer one loses the selected row in simulated browser pictures. Three things stay open: such a cover can still make a 3 of an 8, can hide the end of a name, and, in white, can hide digits of the mesos total, which the game writes to the right, so a hidden beginning looks like a real smaller number (2026-12-22, work item `2026-12-22-npc-shop-a-cover-of-nearly-the-row-s-colour-can-hide-the-first-digits-of-a-price-so-it-reads-too-low`).
  A row that is None says whether it is covered in the value's `covered`, as an inventory slot does (one entry for each row, `stock` before `own`; `rust/reader/src/shop_rows.rs`, shared by both kinds of shop). An unknown colour in the text is not enough to call a row covered, since the row itself may look in a way LeafPeek does not know, as a selected row of the stock did before its white text was read. Covered therefore means that a line that could not be read has the hand over it, or a patch of unknown colours that reaches into the gap round the row, which keeps its colour round plain, selected and sold rows. In plain view means that the gap, both lines and the frame of the item's picture show nothing unknown. Of the 1,806 rows in the owner's recordings that were unread when this was built, 1,787 are covered and 19 were in plain view: the selected row with white text, read since (work item 2026-12-18-debugger-a-shop-row-says-whether-it-is-unreadable-or-covered-as-the-inventory-s-slots-will).
- **Player shop** (`player_shop`): the shop's title, the seller's name and the visible rows. A row whose shortened name could be several items is left unread, except one kind's equipment scrolls, named by the tier their picture shows (`docs/items.md`). The names font has no capital I, so a row's name is decided by the item table, each l tried both ways, as gain messages do (`gain_messages.item_name`); the title and the seller keep the word-start rule.
  From a browser's pictures at double size the same rules read each line on a copy (`colours.restored`): a pixel near one of the line's own colours, closely in brightness (4 of 255) and less closely in colour, takes exactly that colour, and any other pixel a colour nothing has, so it counts as a cover. The coin has a limit of its own, below what the NPC shop's coin scores; a scroll's tier is the one whose picture is clearly the nearest; the scroll bar's lines may be near their colours; and the pointer's hand is looked for only over the pictures of the rows and a little right of them, for speed, so a row with the hand further along its name is "not known" instead of "covered" (2026-12-19, wider since 2026-12-26). The blue behind the seller's name has closer limits (3 in brightness, 22 in each channel), since a dark grey strip is nearly as bright as it and could turn one letter into another (2026-12-22).
  A seller's name with anything over it is left unread, and is not worked out from the letters in view. The seller's own character stands above the name, and what it holds or wears can cover it in every picture: in 4 of 64 shops, about 1 in 16, on the evening measured. The Market Analyzer does not record those shops, but shows their rows (section 12.5) (2026-12-22, work item `2026-12-21-player-shops-some-sellers-names-are-never-read-from-a-browser-s-pictures-so-those-shops-are-not-recorded`).
  A seller's name that reaches an edge of its box is read only with 12 letters or digits, which LeafPeek takes to be the most a name can have (no source was found; the sellers recorded until 2026-12-26 have 4 to 12), and only when no wider name, centred and cut off at the box, gives the same picture. The game centres a name wider than its box too, so one cut letter moves the whole name, and only a name cut at both ends can look whole: "d...m" and "l...n". Such a pair is left unread, about 1 in 900 of the names that end in the box's last column. A name of 10 letters or fewer and advance 83 is left unread as well, since a letter could be out of sight at each end (2026-12-26, work item `2026-12-26-player-shops-a-seller-s-name-that-fills-its-box-to-the-last-column-is-read-when-all-12-letters-are-whole`).
  A row is read only when its name line and its price line begin at the game's column (`ROW_PEN`), as the title must at its own, from any kind of picture. A cover of the row's own colour cannot be seen, and what it left of a line passed as a whole one: "690 for 49 mesos" read as "90 for 49 mesos", and the price of one item came out too high. Every line read in 495 pictures from Chrome on Windows and in the Mac's recordings begins there. Two things stay open: such a cover can still make a 3 of an 8, and can hide the end of a name so that another item is read, since the game writes nothing after a name (2026-12-22, work item `2026-12-22-player-shops-from-a-browser-a-pale-strip-can-hide-the-first-digits-of-a-price-line-so-a-price-reads-too-low`).
  A row with something over it is read when each of its lines shows that nothing of it is missing: a name shortened with "...", a name with more than 7 empty columns before the cover, or a price with the whole "m" of "mesos" in sight. Nothing but "mesos" follows the digits, so they are all in sight then, and the commas must stand where they belong. Such a row is an ordinary one, without a mark. That something lies over the end of its price stands beside the rows, in `price_end_covered`: `covered` speaks only of rows that did not read, and keeps that meaning.
  Of every row, read or not, `text_in_view` says whether both lines are over their whole width only the row's own ink and background, or the pointer's hand where it is found, with a name and a price that read as text, the price whole but for the hand: no window reaches over them then (2026-12-26).
  In the player's own shop the button "Open Store" says whether the shop is open, in `own_open` (2026-12-26, work item `2026-12-26-the-own-shop-the-open-store-button-says-when-the-shop-is-open`): grey when it is, orange while it is being stocked, also with an empty list. Another player's shop has "BUY ITEM" there in the same orange, so only the pixels in which a look differs from the other one and from "BUY ITEM" are compared (416 for orange, 1,050 for grey), and half of them must be equal; from a browser, near. The hand over the button leaves 86% or more in the pictures seen. Lit under the mouse and pressed say nothing, since they last for moments; from a browser they can read as orange, which is right, since the shop is not open yet. It was seen in one opening, on Windows; the Mac's grey button is the same to the pixel. From Chrome on Windows one recording shows it, 160 pictures of the shop being stocked and one of it open, and all read right.
  **An item dragged over the list** (2026-12-26, work item `2026-12-26-the-own-shop-an-item-dragged-over-the-list-is-never-read-wrong`). The owner stocks their own shop so, and the game draws the carried item at half strength beside the closed hand. As in the inventory, that place counts as covered whether or not an item is there, and a count that can go on under it is left unread. Before, 23 was read as 2 and 100 as 1, and two such pictures in a row made up a sale. Names and prices need nothing new: half-strength pixels are neither ink nor background. The hand is looked for 12 rows below the window's area too, since the item reaches over the last row from there. That nothing is dragged over an NPC shop's list is an assumption.
  A row that looks sold and shows no text does not read; it is never the end of the list, since an empty slot has the colours of a row for sale. From a browser, a pale box over a row's text looked so and ended the list there (2026-12-26).
  A limit: a cover in the row's exact colours with text of its own can give a wrong price, 3 in 59,240 made-up lines, as many as before the end of a price could be covered. No such window is known.
  **Decided against** (2026-12-25, work item `2026-12-25-player-shops-a-row-that-is-partly-covered-is-read-from-the-letters-still-in-sight`): naming an item from the first letters of a covered name, and reading letters through a description's see-through box. An item that the table lacks took another's name: of the 86 new names that can be drawn in one table update, 6 did so with 12 or more letters in sight, one of them still with 22. And the same picture gives the same mistake each time, so a second look proves nothing.
  The scroll bar's place is read from its one whole thumb, whatever covers the rest of the track, when at least one of the bar's blue arrows is in sight and none is grey; the arrow is asked for because other windows draw the same thumb. Two thumbs, or one that something cuts, give no place. A list of six rows or fewer cannot scroll: it has no thumb and grey arrows, so one grey arrow with no thumb and no blue arrow says that the whole list is in sight (its first and last row are visible, and its place is 0). An empty track alone says nothing, since its thumb may be covered or not drawn yet (2026-12-19, work item `2026-12-19-player-shops-read-the-scroll-bar-when-its-thumb-is-in-sight-though-something-covers-the-rest-and-know-a-list`).
  Where that gives no place, a second rule looks through an item's description (`shop_bar.rs`; 2026-12-25, work item `2026-12-25-player-shops-read-the-scroll-bar-through-an-item-description-that-lies-over-it`). The box lets the same share of what is behind it through everywhere, so each pixel is asked whether it can be the empty track or a pixel of the thumb,
  in plain sight or through the box. What fits neither says nothing. All 187 places compete, and one is taken only when enough pixels speak for it, hardly any against it, every other place fits clearly worse, and the track shows in each column beside the thumb, by which another window's bar is told apart.
  It also knows the thumb held by the mouse, and with the mouse on it. **Decided:** it never picks the nearest of the known places, nor uses the rows or the page before: that would be a guess that looks like a reading. A list too short to scroll is still known by a grey arrow in plain sight only.
- **The window "Change Channel"** (decided 2026-12-25, part B of the work item below; `rust/reader/src/change_channel.rs`): the world in its head, and the channel the character is on. It is always read, since nothing else tells the channel in play. It is found by its title anywhere in the picture.
  - **The current channel** is the one dark cell. Without a dark one it is the one blue cell, if each of the other 39 is seen to be plain. Otherwise nothing is read: when the player chooses another channel, that one turns blue and the current one dark, so a covered cell may be the dark one, and so may a lighter one, under the mouse. How the game draws the dark one there was never seen.
  - **A window that does not read changes nothing,** such as one with an unknown name in its head. Zenith's was never seen, so it counts as one.
  - From a browser two new pictures must agree. There the title is searched for only where every 16th column shows the colours of the window's two bars, which takes a fifth of the search. It is read only at the sizes at which the login screens are known too, since the channel would be lost again at once at any other.
  - The value `channel_window` is what the picture shows. Plugins should take `server` and `channel`, which hold the rules of 7.4.
- **The window "To sell"** (2026-12-28; `rust/reader/src/to_sell.rs`): where it is, whether its box "SELL IN A BUNDLE" is ticked, and how much room there is beside it. Python never had this reader.
  - **Found by its title,** and where that is nowhere by the words beside the box, which the pointer's hand never covers at the same time. Two places of either are not this window: the game has one at a time.
  - **The box is told by the words** of the two lines above it: "# of items to sell" and "price per item", or "# of bundles to sell" and "price per bundle". One of the two lines is enough.
  - **From a browser** (2026-12-30) the same search compares nearly, with a mean squared difference under 100. The words that tell the box need every pixel within 14 in brightness and 40 in a channel. In 546 real pictures it is found in exactly the 49 that show it, and the box is told in all of them. The title had 1 there, the words 18, and nothing else was under 4,000.
    It is looked for only with the interface at double size, and not beside another player's shop, which shows "BUY ITEM" or "SELLER INFO". Nothing can be sold there, and the search is spared.
  - It is found in all 205 pictures that show it in three of the owner's recordings, and in none of the other 231 there, nor in 7,764 pictures of other recordings. On Windows at 2560 × 1440, doubled, it is found in exactly the 158 of 492 pictures that show it. In one of these the hand hides the lines that tell of the box, so nothing is said of it.
  - **The search** takes 0.4 ms with the title in sight, 0.9 ms with the title covered and 0.7 ms without the window, at 1366 × 768 on the owner's Mac. It runs for each picture while a plugin needs the window, and not at all otherwise (`Panel::only_when_needed`).
  - **The typed numbers are not read.** Nobody needs them, and the pointer often lies on them.
  - The answer books are Python's, so `to_sell` is taken out of Rust's answers before the two are compared (`rust/dev/src/newer.rs`), and the comparison says so.

  Work item `2026-12-22-player-shop-reader-tell-when-a-window-of-the-game-lies-over-the-shop-such-as-to-sell`.
- **The window "Character Info"** (2026-12-29; `rust/reader/src/character_info.rs`, `name_box.rs`): the name of a shop's seller, where the shop does not show it as a whole. The shop cuts a name wider than 85 columns off at both ends. This window, which the shop's button "SELLER INFO" opens, has 106. A wrong name gives one player's prices to another, so all of this errs towards no name.
  - **Read only beside a player's shop, and only from the game's own pictures,** on Windows and, since 2026-12-30, on a Mac. From a browser the window was not seen yet. One function switches it on (`is_read`).
  - **On a Mac nothing but the letters differs.** In two captures at 1366 × 768 the title, the four corners inside the round frame, both side edges, the button "SELLER INFO" and the ground of all 11 rows of the name's line are as on Windows, to the pixel. The name, drawn with the Mac's letters in the middle of the 106 columns, differs from the picture in no pixel, in both. No name that the shop cuts off was seen there, and of the 62 letters and digits only 12 were.
  - **Of each pixel of a name** it is known that it is ink, that it is ground, or nothing. White is no ink where its column has a covered pixel or where it touches one, since a weapon that hangs over the name has 16 to 25 pixels as white as the ink. A letter counts as whole only when all its columns are known.
  - **A name is proved** when it is whole in the window, agrees with every known pixel of the shop's line, and at least 3 of its letters are whole in the shop. Of another player's window about 1 in 169,000 passes then, 1 in 12,000 with 2 letters, and 1 in 2.5 million with 4, by a model with 99,000 made names. With the finished reader 2 and 3 of a million wrong pairs pass, in the two letter sets.
  - **The comparison is made in the reader,** which has both windows in one picture. So another player's name never leaves it: the answer is a word.
  - **Where the window is** comes from two of its corners at their distance, or from one corner with the title in the window's upper rows. The title alone, one corner or a side edge alone, or parts of two windows say that it is there and cannot be read.
    A corner's pixels outside the round frame are left out, or it would be found only before one background. Without them the two upper corners and the lower left one stand in many pictures without the window (142, 106 and 33 of 600), so alone only the lower right one counts (in none).
  - **When it counts as closed:** only when no part of it is seen. The top and the bottom edge say nothing, since other windows draw the same.
  - **A name covered in the shop at its end and in the window at its beginning stays unread.** To join the two parts was struck: the one real case has a single letter whole in both, and 1 in 480 wrong windows would pass. To be taken up again with a recording that has 3.
  - **A shop with its coin hidden** is not a closed one. Where the coin is not found, "SELLER INFO" and the two arrows are looked at in the places where they were in the picture before, and nowhere else. If one stands there the reason is `coin_hidden`. In the Mac's recordings the coin was hidden in 9 pictures of a shop beside 2,311, and in 2 of the 9 an arrow still stood there.

  Work item `2026-12-28-player-shops-a-seller-s-name-that-the-game-cuts-at-both-ends-is-taken-from-the-window-character-info`.
- **The dragged item** (2026-12-28; `rust/reader/src/dragged_item.rs`): what one picture of the open inventory says of an item at the closed hand. Python never had this reader, and the comparison leaves it out as it does "To sell".
  - **The game draws the item half see-through:** each pixel is the middle between the item's and what lies behind, give or take one step for rounding. The slot still shows the item meanwhile.
  - **A slot's item fits** when what would have to lie behind is a possible colour at every pixel. At least 30 pixels must be left beside the hand, the slot's shadow and the rows of the count.
  - **Where it is drawn:** 4 pixels above and 5 left of the closed hand's picture. At double size each of the two can be one more, since the hand and the item are rounded apart. So four places are tried there, and one at normal size.
  - **Others can fit too.** Of the 101 item pictures that came with LeafPeek when this was measured, 43 pairs can be taken for each other at some place, 62 with the four places. So the value names every slot that fits, and none as the one.
  - **A slot is ruled out only in plain sight:** its four corners have their own colours, which no item reaches. A window over a part of a slot covers a corner, and a cooldown's band darkens the lower two. Half of the frame round the slot, as first built, was not enough: a window over a third of a slot ruled it out.
  - **Only while a player's shop is in the picture,** since only there it matters.
  - **The picture in the description** is the slot's own, exactly doubled. It is read as well, so that one can tell whether the slot still holds the item that was described.
    It is counted from the hovered item's own box (2026-12-30). Before, it was cut 24 rows too high where that box had a line naming the item's maker and the worn item's beside it had none.
  - **From a browser** (2026-12-30), with the interface at double size and not beside another player's shop. Chrome sends brightness for each pixel, and one colour for each 2 × 2. So:
    - **The fit is asked by brightness alone:** what would have to lie behind may be at most 6 outside 0 to 255. Items that differ in colour alone fit each other then, which costs an answer.
    - **Empty ground beside a strong colour takes some of it on.** A pixel counts as ground up to 20 a channel from it. With 14, as first built, such pixels ruled an item's own slot out in 17 of 808 made drags, none of them lined up with the blocks of colour. With 20 it is 4.
    - **With 1 to 4 impossible pixels nobody knows it** (2026-12-31), and the slot is not ruled out. Those 4 drags showed why: an Orihalcon Ingot's own slot was ruled out, a Silver Ingot's fits it, and where that one had been described before, it was named. Now no drag of 808 in each of the eight ways of sending has its own slot ruled out, also with a limit of 3.
    - **The picture in the description** is given as a slot would show it, blurred in the same way. Of its two possible columns the one counts at which neighbours differ less.
    - **The hand is looked for where it can matter,** since a search for all its forms in the whole picture takes longer than all other reading. With a description open: over the inventory, and only without one there over the shop too. Without: for the closed form alone, everywhere, and for all forms at the place where one was found.
      The closed one was first looked for over the shop and the inventory alone. In a real drag it passed left of the shop, and the item was lost.
      All forms are then asked in a small area round it, and the closed one counts only at the very place where it was found (2026-12-31). A few pixels of the window "To sell" at the edge of that area passed for a second hand, a closed one, beside the pointing one: in 204 of 3,488 made pictures and in 5 of the 49 real ones with the window. At one place each now, none of the 3,488 differs from LeafPeek's own capture.
    - **Whether the mouse is where the description puts it** is told by `at_description`, from that one hand. `equipment_numbers` goes on saying nothing of the mouse there.
    - **Time in a web page,** in Chromium on the owner's Mac, for all that the Market Analyzer needs: over 164 real pictures of the own shop 23 ms in half of them and 30 ms in 95 of 100, in place of 13 and 19 without the window "To sell" and the dragged item. 10 ms of that is the search for the hand. Over 329 pictures of other players' shops nothing more.
  - **Time:** 0.4 ms, and 0.5 ms with the hand closed, at 1366 × 768 on the owner's Mac. In a picture in which no other reader looked for the hand before, it takes 6 ms. Without a player's shop the search takes 0.3 ms.

  Work item `2026-12-28-market-analyzer-the-market-values-your-last-price-and-the-npc-price-stand-beside-the-game-s-window-to-sell`.
- **The world and the channel** (decided 2026-12-25, work item `2026-12-06-detect-the-server-and-channel-from-the-change-channel-window-and-keep-them-for-the-session`; `rust/reader/src/world_channel.rs`): read on
  "Select a world/channel", before the game. This is no panel: the engine calls it only for a whole picture that shows the book (6.3a), and only at a size where the book is known, also from a browser. In play it costs nothing; on the channel screen it takes about 0.4 ms.
  - **At 2560 × 1440** (work item `2026-12-25-the-world-chosen-at-login-is-read-at-2560-x-1440-too-without-the-channel`) the game's picture is first made 1366 × 768 (`before_play.at_normal`), which takes 1.5 ms more, and
    compared with the same pieces and limits: the sign, the name, the box and the scroll's ends. In 69 of the owner's pictures on Windows, also as Chrome sends them, the right sign had 0.98 or more and a wrong one 0.71 at most;
    the name Windia had 0.99 and Zenith there 0.64. **Never a channel:** the labels' places do not hold there well enough, and nobody measured others. So one look at a world is never enough at this size, as no ring makes it sure.
  - **Pieces** cut from a recording are compared in grey, each at its one place: the sign, the name (Windia or Zenith), the box "Connecting to server", the scroll's two ends, and the labels "CH.1" to "CH.40".
    The paper right after the name must be even, or the name is a longer one, of another world.
  - **Four labels** at 0.97 or more, each in its own place, prove that the channels stand where they are known to. Without them no ring is read.
  - **The ring** around the chosen channel is one drawing of 602 red pixels. The ringed cell had 0.93 of them or more, also under the pointer's hand and in pictures made like a browser's, and any other cell 0.18 at most. 0.85 is asked for, with no other
    cell above 0.4. The channel must exist: a later one's label is there, or its own beside the ring, which hides the letter C.
  - **Under the box** only the pixels beside it are asked for, by the same limits. At channels 11 to 14 it leaves 409 to 426 of the 602, of which the ringed cell had 0.95 or more and any other 0.27 at most. At 3 to 6 it leaves 50 at most,
    so no ring is read there. A hidden label proves nothing: in a world that ended with one of these four, the channel would stay unknown.
  - Which channel counts, and for how long, is in 7.4.
  - **More pictures while it is shown** (part D of the same item). At 4 a second a double click can leave the ring in one picture, or in none. So LeafPeek's own capture, on a Mac and on Windows, then takes up to 8 a second (`CHANNEL_RATE`). Not at 2560 × 1440, where only the world is read and each picture has 3.5 times the pixels.
    - The engine asks its input for it once, when a picture's sign begins to say "Select a world/channel", and ends it once, with the first picture that shows something else (`FrameInput.hurry`). It holds for the very next picture.
    - It also ends with a window that is gone or minimized, after 3 seconds in which pictures fail, with an error, and when LeafPeek stops. The search for a window is never hurried.
    - The player's `pictures_per_second` is kept apart and does not change, and one chosen meanwhile holds afterwards. Until then every picture is a look, with none between (5.5).
    - Pictures from a browser, from another program or from a recording keep their pace. So does `leafpeek events`, whose engine is not the one that asks for the pictures.
    - The last 10 seconds of pictures that `leafpeek run` keeps are then 1.6 times as many as at 5 looks a second: 255 MB instead of about 160, never more, since nothing is read at a larger size.
    - A Mac took 60 to 110 ms for a picture as a rule in version 0.3, so there is little time left over, and a slow one makes them fewer.
    - Nothing else that counts pictures does anything here, since no panel is in sight: held changes, learned items and deaths need the values of the game itself.
- **Party list** (**planned, not built**, work item `2026-12-06-read-the-party-size-from-the-party-list`): party size.

### 6.6 Observation and group checks

All readings from one frame are combined into one **observation**. Checks that need more than one value from the
same frame are **group checks**, registered like readers:

```python
class GroupCheck(ABC):
    values: Sequence[str]             # the values this check covers; they are accepted or held together (7.2)
    frequent: bool = False            # whether the group's value_changed event is frequent (7.6)

    def agrees(self, values: dict) -> bool: ...   # asked when every value was read; False makes all of them None ("disagree")
    # Acceptance rules for the group as a whole (7.2); each sees every value in the group.
    def is_unusual(self, old: dict, new: dict) -> bool: ...
    def resolve(self, old: dict, held: dict, later: dict) -> str: ...   # "confirm", "back" or "undecided"
    def complete(self, old: dict | None, read: dict) -> dict | None: ...  # all the values when some were not read (7.2)
    def identity_signal(self, old: dict, new: dict) -> bool: ...     # True: may be a different character (7.4)
    def continuity(self, old: dict, new: dict) -> bool | None: ...   # True: looks like the same character (7.4)
```

`complete` is asked when only some of the group's values were read, also when nothing of the group is accepted yet
(`old` is then `None`). Its answer may hold `None` for a value it cannot tell: the group is then accepted with that value
unknown, and `state.snapshot()` leaves it out, as if it had never been accepted. The identity rules are asked whenever the
group has accepted values and at least one of its values is read; a value not read in that frame is `None` in `new`.

Built-in group checks:

- **Level and EXP** (`level`, `exp`, `exp_percent`, `exp_format`). Today `agrees` always answers True, since there is no EXP
  table: what protects these values is the rules on changes and the ranges of needs (section 7.2).
  **Planned, not built** (milestone 1): the EXP number and percentage must agree with
  the EXP needed for that level (section 11), within the rounding the game uses for the percentage. If they
  disagree, all of them are `None` in this observation, so EXP from after a level-up can never be paired with the
  level from before it. At a level the EXP table does not yet cover, this check is skipped and the readings are
  accepted on the readers' own strictness.
  **The group does not need the level**: while it is not read, the EXP and its
  percentage decide (section 7.2), and the group can be accepted with the level unknown.
  **Exception, percentage-only display** (**planned, not built**: milestone 1, and work item
  `2026-12-03-record-the-percentage-only-exp-bar-with-a-character-of-level-57-or-more`; the reader knows only
  `number_and_percent`). The EXP reader reports `exp_format`, the layout it **positively
  recognised** from the bracket structure around the numbers: `number_and_percent` or `percent_only`. Only when
  it recognised `percent_only` does the group need just `level` and `exp_percent`; `exp` is then worked out from
  the table and marked **estimated**. In the `number_and_percent` layout, an unreadable EXP number makes the whole
  group `None`; it never falls back to an estimate. When one end of a comparison is estimated, a difference
  within the percentage's rounding error counts as no change, so switching between exact and estimated values
  never looks like a fall or a rise.
- **HP and MP**: current must not exceed maximum.
- **Party** (**planned, not built**, with the party size): size must be in range.

### 6.7 Other analyzers: swapping and comparing ways to read the screen

**Planned, not built** (milestones 1 and 5): this whole section.

The built-in template matching is one way to read the screen. People will want to try others: a general
text-recognition library, or an AI vision model running on the user's own machine through llama.cpp or Ollama.
These plug in through one interface:

```python
class Analyzer(ABC):
    name: str
    produces: list[str]                # the values it can read
    slow: bool                         # True: runs on a worker, at its own lower rate (section 6.1)
    guesses: bool                      # True if it can return a confident wrong answer (most AI models)

    def analyze(self, frame: FrameView, context: AnalysisContext) -> dict[str, Reading]: ...
```

`AnalysisContext` offers what the built-in analyzer already worked out for this frame (display mode, panel
places), which an analyzer may use or ignore. An analyzer that reads one area can simply be a reader (section
6.4); the analyzer interface is for approaches that look at the whole frame at once.

- **Choosing.** The engine's settings say which analyzer provides each value. By default it is the built-in one.
  Only the chosen analyzer's readings reach the game state. **All the values of one group check (section 6.6)
  must come from the same analyzer**, so a group is never put together from different frames.
- **Slow analyzers** run at their own rate. Their readings keep the time of the frame they came from, and are
  used only if no newer reading of the same value has been accepted already. Events from them may
  therefore carry a frame time earlier than the event just before them; programs order events by sequence
  number, never by time.
- **Shadowing.** Any other analyzer can run **alongside** in shadow mode: its readings are logged and compared
  with the chosen one's, but never reach the game state. This tries an analyzer on live play without risk.
- **Never guessing.** Readings from every analyzer go through the same group checks. An analyzer that says
  `guesses = True` (most AI models) can be chosen for a value only with an **agreement rule**: its reading is used
  only when another analyzer, running alongside, reads the same value from the same frame. Confirming by later
  frames is not enough, because a model can repeat the same wrong answer every time. Until `leafpeek compare`
  shows it makes no wrong values, such an analyzer is meant to run in shadow mode.
- **Comparing.** `leafpeek compare` runs several analyzers over the same labelled recordings and reports, for
  each value and each display mode: wrong values, the share read, and time per frame (section 13). That is how a
  new analyzer earns being chosen.
- **Where they run.** Third-party analyzers are extensions, so they run in their own worker process (section
  12.6). An analyzer that talks to an AI model running on the same computer is allowed (section 2). One that sends
  frames to someone else's online service is the user's or hosting application's choice to configure; LeafPeek
  ships none.

## 7. State and event layer

**What exists now** (milestone 2 part 1, `rust/engine/src/state.rs`): accepting changes, gaps, stints, the identity check and
numbered events, inside one process, and subscriptions (7.6) without reconnecting. The `estimated` mark, a record of when each gap started and ended (7.3), and the
display-mode, panel and extension events come later.

All of this section goes by looks, at most 5 a second. What the pictures between two looks show is laid over the state for showing alone, and changes nothing in it (section 5.5).

### 7.1 Value definitions

A value's definition is supplied by whoever supplies its reader. A value without one is accepted at once:

```python
@dataclass(frozen=True)
class ValueDefinition:
    name: str                          # "exp", "map", or an extension's own, e.g. "mybuffs.active"
    identity: bool = False             # True: tells characters apart (only the folded character name)
    frequent: bool = False             # True: changes many times a minute (affects queue limits, section 7.6)
    announced: bool = True             # False: no event tells of its changes; only helpers and snapshots see it
    is_unusual: Callable[[old, new], bool] = never      # which changes must be confirmed (7.2)
    resolve: Callable[[old, held, later], str] = same_or_back   # "confirm", "back" or "undecided" (7.2)
```

Values are kept and compared later, so they must be of a kind that cannot change: numbers, text, tuples, frozensets and so on, but not
lists or arrays. A reader that returns anything else has its reading refused.

**The value that tells characters apart** (7.4) is the built-in `character_name_folded`. Only one value can be it: the state uses
the first one marked `identity`, in the order the extensions were given, and ignores the mark on any other. The engine puts the
built-in extensions first. So an extension that reads the character's name itself, for example from pictures the built-in reader
cannot read, must give `character_name_folded` too (the name with every capital I written as a lowercase l). With
`character_name` alone, its name is shown but no change of character is noticed by it.

A value that belongs to a group check uses the group's rules instead (section 6.6), because rules such as "EXP
falls without a level change" need several values at once. Name an extension's values with its own
prefix (`mybuffs.active`), so that they do not clash with built-in names; nothing checks it.

### 7.2 Accepting changes

The game state holds, for every value, the last **accepted** value, when it was read, and whether its area is
currently visible.

**Accepting a change depends on what kind of change it is**, not on a fixed count of readings. (The reference
project works this way; a "same value twice in a row" rule would rarely confirm anything during fast play, and
would not stop a template defect that gives the same wrong value every time.)

- A change the `is_unusual` rule does not flag is **accepted at once**.
- An **unusual** change is **held**. Each later observation that contains the value is judged by the `resolve`
  rule, which sees the old accepted value, the held value and the later reading, and answers **confirm** (accept
  the held change, then judge the later reading normally), **back** (throw the held change away, with nothing
  announced) or **undecided**. After 3 undecided observations the held change is thrown away. The default rule
  confirms when the later reading equals the held value and goes back when it equals the old one.
- **Only a new picture is a later reading.** The browser share sends its last picture again, about once a second, while the
  game's window does not change, and marks it `again`. Such a picture still keeps the values it shows current, as any picture
  does, but it neither confirms a held change (or a different name, 7.4) nor counts among the undecided: it is the misread
  itself once more. A picture counts as sent again only when the page marks it so and it is the very PNG the reader handed on
  last, and `PushInput` hands the mark on only when the engine took the picture it repeats: a repeat that replaced or
  overtook a new picture the engine never read is new to it. `leafpeek host-process` repeats a picture (`R`) only when the last one sent
  was taken: after a refused one, an older picture is not what the sender means, and would count as a new look. With `--less` a picture can be
  sent again as another kind of message too, and is known by its number (5.5). A picture sent again is also read with
  the font set it was first read with, when the computer named has changed since (`Engine.process`, section 9). Two real pictures that happen to be alike,
  pixel for pixel, still confirm each other: a game that truly stands still can draw the same picture twice.
- **Values in one group are accepted or held together.** If any value in a group makes an unusual change, the
  whole group's change is held as one, and accepted or thrown away as one. A group never ends up half-updated.
- The real protection against wrong values is the readers' strictness and the group checks. The holding rule
  only filters out one-frame accidents.

The built-in rules:

The built-in rules (EXP keeps rising during play, so "the same EXP again" cannot be required):

| Change | Unusual? | Confirm | Back |
|---|---|---|---|
| EXP falls, same level | yes | a later reading at the same level is **still below the old accepted EXP** | a later reading at or above the old accepted EXP (the fall was a misread) |
| EXP rises by more than 15% of the level in one step, same level | yes | a later reading at the same level is at or above the held EXP | a later reading below the held EXP |
| level rises | yes | a later reading shows the held level, with EXP at or above the held EXP | a later reading shows the old level |
| level falls | **never accepted within a stint**: levels never go down in the game. A lower level is thrown away as a misread, and it is also an identity signal (7.4), since it may be a different character | — | — |
| the name changes (`character_name_folded`, 7.4) | yes | the same new name is read again | the old name is read again |
| everything else built-in | no | — | — |

**When the level cannot be read**, because it has a digit that was never seen, has one or three digits, or the mouse
pointer is on it, the EXP is still counted. A level's **need**, the EXP it needs, is worked out from one reading as EXP ×
100 ÷ percentage. Each level needs more than the one before (10% at levels 41 to 43), so the needs of two readings tell how
they stand to each other. One rule (`rust/reader/src/exp_need.rs`) decides it, and both the group check and the EXP
progress helper (8.2) ask it, so the two never disagree:

| Levels | Relation | When |
|---|---|---|
| both read | same level | equal |
| both read | next level | the new one is the old one + 1 |
| both read | as the table above | anything else (lower: thrown away and an identity signal; two or more up: held, then counted as `table_missing`) |
| either unread | not told yet | either percentage is below 0.5% (at 0.01% the last digit alone could double the need), or the old EXP or the new EXP is 0 |
| either unread | same level | the ranges of needs that the two percentages allow meet, each widened by 0.5% (below) |
| either unread | next level | the new need is 1.03 to 1.35 times the old one, and the new EXP is below the old EXP (a level-up takes it back towards 0; the same EXP with a lower percentage is a misread) |
| either unread | need fell | the new need is lower than the old one and the ranges do not meet |
| either unread | unexplained | anything else |

**How the game rounds.** It rounds the percentage to the nearest hundredth, and never shows more than 99.99%: 391,159 EXP of
391,160 reads 99.99%. This was measured on 562 different readings of level, EXP and percentage at 11 levels (22 and 40 to 49), all
from recordings made on a Mac; that Windows does the same is assumed. Cutting the percentage off does not fit: at level 42, 18 EXP
reads 0.01%, which would mean a need of at most 180,000, while the same level also shows 356,898 EXP.

**Comparing ranges.** So one reading allows a range of needs, from EXP × 100 ÷ (percentage + 0.005) to EXP × 100 ÷ (percentage −
0.005), with no upper end at 0.00%. Two readings can be of the same level when their ranges meet, each widened by a flat 0.5%. The
0.5% covers the limit of 99.99%, and keeps an EXP misread slightly too low from being taken for a need that fell.

The group's `complete` rule gives a reading without a level the accepted level when it is the same level, and the
accepted level + 1 when it is the next. Anything else depends on whether a level is accepted:

- **A level is accepted:** the reading waits. It is neither judged nor counted among the 3 undecided, so it cannot replace the
  accepted values or throw away a held level-up. Either it is a misread, or the level has to be read to tell what happened.
- **No level is accepted:** the reading is judged with its level as `None`.

Right after a level-up that was read, while the accepted percentage is below 0.5% (0.00% included), only the ranges are compared: a
reading without a level keeps the accepted level when they meet, and waits otherwise. At 0.01% the range goes from two thirds of the
computed need to twice it, so a level close by can still pass; only a table of needs (section 11) could tell it apart. An accepted
EXP of 0 says nothing about the need, so any reading keeps the level.

The group is accepted without a level from the first reading whose percentage is at least 0.5%; the EXP gained before that, at
most 0.5% of the level, is not counted. With a level read on both sides, the table above is unchanged. Otherwise:

| Change | Unusual? | Confirm | Back |
|---|---|---|---|
| not told yet | not judged: the reading waits | — | — |
| same level, EXP falls | yes | a later reading of the same level is still below the old EXP | a later reading at or above the old EXP |
| same level, EXP rises by more than 15 points of percentage | yes | a later reading of the same level is at or above the held EXP | a later reading below the held EXP |
| next level | yes | a later reading of the held level (by the need), with EXP at or above the held EXP | a later reading of the old level |
| first level read (none accepted, one read now) | yes | a later reading of the same level, then the change's own row as if no level were there; when the need fell, a later reading of the same level whose need also agrees with the held one's, with EXP at or above it | a later reading of another level |
| need fell | thrown away at once, and an identity signal (7.4); except a first level read, as above | — | — |
| unexplained, a level accepted | not judged: the reading waits | — | — |
| unexplained, no level accepted | yes | a later reading whose need agrees with the held one's, with EXP at or above it | a later reading whose need agrees with the old one's |

A confirmed **unexplained** change is accepted with no amount (8.2), so counting goes on from it; holding it until a
second reading agrees keeps a one-frame misread out. A wrong value can still be accepted while no level is: from two readings
that agree on a misread, or from one misread that is the stint's first reading (a misread whose picture is sent again is no
longer read twice: see above).
True readings then have a need that fell. A level read twice replaces such a value: a first level read whose need
fell is confirmed by a later reading of the same level whose need agrees with the held one's too, with no amount, and
counting goes on. The level alone is not enough: a first level read with its EXP misread once also has a need that fell, and
the true reading after it, of the same level, would then be counted against the misread. While the level stays unread and the
name is read, nothing replaces it. That is an accepted limit: it needs a stint whose level was never accepted, and before this
nothing was counted in such a stint.

A level-up while the game was hidden, after which the EXP is higher than before, is "unexplained". With the old level accepted,
the EXP waits until the new level is read, and the level-up is then counted as an estimate. If the level is not read again, the
EXP waits until the next level-up.

**A value only worked out gives way.** A level-up told from the need, with the level not read, may be two misreads of the
EXP and percentage that agree (the need rising by 3% to 35% while the EXP falls). Every true reading after it would then be
thrown away, a lower level or a need that fell, and the count would stop for the rest of the stint. So when a held change is
confirmed with some of its values worked out by `complete` rather than read, both in the reading that was held and in the
one that confirms it, the state keeps the values before it. A level-up confirmed by a reading of the level is one that was
read. Each later
reading is first put to the group's `resolve` rule as if that change were still held, with those earlier values as the old
ones. A reading it would take the change back with waits; a second one, from a new picture, that confirms the change from
the earlier values to the first replaces the accepted values (`value_changed`, which can show the level falling). Anything
else lets the readings be judged as usual, and a reading with every value read that is not against the change ends the
doubt: the change holds as if it had been read. With the level read on both sides nothing changes, so a level that was read
keeps the rule that levels never go down (open question 12 is about such a level, and is not changed by this).

The EXP progress helper (8.2) then takes back what it counted since the level-up: the amount of that `value_changed` is the
EXP from the earlier values to the new reading less what was counted since, which is negative. The Progression Tracker adds
it to its total as it adds any corrected misread, and the deaths helper never takes it for a death (8.3). The `level_up`
already sent stays: the `value_changed` with the lower level undoes it (8.1).

When the level is never read in the stint, the same rule corrects it by the needs alone: the true readings have the old
level's need, two of them agree, and they replace the worked-out level-up. When the name is not read either, a need that fell
starts an identity check (7.4) before the readings are judged, so the check decides instead.

After a level-up below 0.5% the EXP waits, and is then counted in one lump. Two level-ups in that time can count as one until
the level is read again. While the EXP waits with the level unread, the Progression Tracker says so. The percentage-only bar
(from about level 57) is never read, so its EXP is not counted.

These rules belong to the status bar's group check and value definitions, not to the core. The core only applies
whatever rules each value or group supplies.

### 7.3 Visibility and gaps

**Hidden or covered values keep their last accepted value**, together with the time it was read and a flag
saying the area is not currently visible. A program can tell "EXP is 12,345, read 0.4 s ago" from "EXP was 12,345
when the inventory covered the bar 3 minutes ago". During an identity check (section 7.4) nothing read is accepted, so every value is shown
as not visible until the check ends, even where its area can be seen.

**Values that were not looked for** (decided 2026-12-22). In a picture sent in parts (5.5) a panel that is not named was not looked for. Its
values keep their time and whether they are visible, and nothing held for a second reading is confirmed or dropped. A group with such a
value is not judged. `state.areas()` keeps the panel's areas, while the areas of the picture itself, which naming and learning items use, do
not have them; nor does a kept picture (14.5). New item pictures are learned from whole pictures only: in a part, a description could cover the item
unseen. A helper that counts looks at a value goes by its `read_at`, since `visible` stays true while nobody looks (8.3).

**Values that nobody needs** (6.3, decided 2026-12-24) are forgotten with the next picture, and the areas that a part of a picture does not name get the reason
`not_needed` then too. So nothing from before is ever compared with what is read once they are needed again: that is their first value. The helper of the gain messages begins anew
while there are none, so the lines on the screen when they are needed again are told to nobody, and each later one once. One exception: a line that does not read in the first of
those pictures can be told with the second. The status bar is always needed, so level-ups, deaths, EXP and which character plays never depend on this.

The game state keeps **whole values only**. A value made of a list, such as a shop's rows, is read again whole in every picture: a
picture in which the mouse covers one row is a new value in which that row is None, accepted at once, so the covered row is gone from
the game state too. Keeping such a part is a program's own work, from its memory of earlier pictures (`leafpeek.helpers.covered`
and `RememberedShop`, section 8.4): the game state cannot tell which parts are "the same row" from one picture to the next, nor a covered row from an
unreadable one, and filling covered rows in would change what every program receives, such as the sales the Market Analyzer counts
from rows actually read.

A **gap** is recorded for a value whenever its area is not seen for a while (more than 1 second, `GAP`), either because capture failed
(section 5.2) or because the area was covered or its panel was absent. Two pictures in a row that both show the value may be up to 1.25 seconds
apart (`IN_A_ROW`), since at 1 picture a second they always come a little more than 1 second apart and nothing was out of sight. The game state keeps only that there was one;
recording when each gap started and ended is **planned, not built** (no work item yet). Change events that cross a gap carry
`across_gap = True`, so a program knows things may have happened that could not be seen.

**The first value in a stint.** A value has no accepted value until the first observation in the stint that
contains it. That first accepted value is announced as `value_changed` with `old = None` and `first = True`. It
is never treated as a change from anything, so the helper library never turns it into an EXP gain, a level-up
or a death. If the status bar is covered when a stint starts, nothing about it is known or announced until it
is uncovered.

`state.snapshot()` returns an unchangeable copy of everything, safe to use from any thread.

**Whether a value is current** (decided 2026-12-18). A value is current when its `read_at` is at or after `state.picture_time`,
the time of the newest picture: it was then accepted from that picture. `visible` does not say this. It says that the value was
read in the last picture, so an EXP that is read but refused is visible while the value kept is an old one, and a level worked
out from the EXP is accepted without being visible. `picture_time` is `None` before the first picture and from the moment
`state.reading` says that no picture arrives; one capture that fails or times out changes neither. A program reads
`picture_time` before `snapshot()`: in the other order, a picture handled in between makes a new value look old. Plugins get it as
`state.picture_time`. Beside it, `new_picture_time` is when the newest picture was taken that was not the last one sent again, as a
browser's share does while the game stands still (decided 2026-12-19). A repeated picture is read again and moves `read_at`, so the value
stays current, but it is no second look at the game: whoever believes a reading only when two pictures agree, as the Market Analyzer does
in the player's own shop, goes by the earlier of the two times (`State.looked_at` for plugins). It is a field of the state and not of each value,
since a plugin made with an older kit ignores an unknown field of the state but fails on one of a value. The Debugger's labels go by it, as the web pages do, and so does the Progression Tracker at Start and Resume: the
next gain counted from an EXP that was not current then began before the click, so it is left out.

### 7.4 Characters and stints

A **stint** is one continuous stretch of one character in one game window.

**A stint starts** when a game window is found. The character name is not needed to start it: it is filled in
when it is first read, and that first reading never ends the stint.

**A stint ends**, and a new one starts, only when:

- the window is gone (`window_gone`), or a window with a different operating-system identifier becomes the game
  window (for example after restarting the game);
- the character changes: a different folded name is confirmed by a second picture (section 7.2).

**Capture failures do not end a stint.** `minimized`, `off_screen`, `timed_out`, `failed` and
`permission_missing` start a gap instead (section 7.3). The stint, and every accepted value, carries on when
pictures return.

**Which name is compared.** Characters are told apart by `character_name_folded`, the name with every capital I written as a
lowercase l, because the game draws both letters alike and `character_name` is not read for a name with either. "The name"
below means this one. `character_name` itself is never guessed, and `stint_ended` carries it only when it was accepted. Two
characters whose names differ only in I against l count as one character by name: the lower level of the second is then taken for
a misread, so its level and EXP are not accepted in that stint.

**Guarding against a character switch.** Switching characters can show the new character's level and EXP before
the name is read clearly. To stop the new character's values being accepted into the old stint:

- the game state enters **identity check** when any of these happens:
  - a name is read that differs from the stint's name;
  - a group check reports an identity signal (the status bar's: a lower level is read, or, with the level unread on
    either side, a level that needs less EXP, which is the same evidence read another way);
  - capture has failed continuously for more than 10 seconds (a capture gap, section 5.2);
  - the status bar has been absent for more than 10 seconds (the character-select screen hides it).

  A name area that is merely covered or unreadable while the status bar is present does not start an identity
  check by itself. Nor does any of these causes when the same frame shows the stint's name: a lower level is then a
  misread, and a long time away changes nothing.
- during identity check, nothing read is accepted or announced, built-in or from an extension. It is **thrown away, not
  kept**: a change undone before the check ends is never seen, and several gains become one. A change already held before
  the check (7.2) stays held;
- it ends in one of these ways:
  - **the name is read**: the same name confirms the old stint, and that picture's values are judged by the normal
    rules (a lower level is thrown away as a misread). A different name read a second time ends the stint and starts
    a new one, and the values of the picture that confirms it become the new stint's first values (`first = True`);
  - **the name is not read within 30 seconds of the status bar being visible again** (for example when no font
    set can read it, as may happen under Whisky): the group checks' `continuity` rules decide. For the status
    bar, the same level and EXP at or above the old value means the same character, and the stint continues. With
    the level unread on either side, the same need takes the place of the same level; while the need cannot be told
    (below 0.5%), there is no answer.
    Anything else, or no answer, ends the stint and starts a new one with the character unknown. Either way a
    `problem` event says the name could not be read.

The stint's name is filled in by the first name reading of the stint without any identity check.

**What is not noticed.** Pictures of a new character that come before its name is read can enter the old stint, when no check
is running: HP and MP at once, level and EXP by the rules of 7.2. If no name can be read at all (it stays covered),
stints still work, but a switch is noticed only by the other causes. A switch in under 10 seconds to
a character with the same or a higher level is then not noticed, and one misread lower level silences every value for up to 30
seconds. These are accepted limits.

**The game state never compares values across a stint boundary.** Every value and event carries its stint
identifier.

**The world and the channel** outlive a stint (decided 2026-12-25; `rust/engine/src/whereabouts.rs`). They belong to the login and not to the character, so neither another character nor an identity check ends them. A wrong one is worse than none.

- **What is chosen** counts with the first picture whose sign says "Select a character". The channel's ring must have been seen in one picture together with the box "Connecting to server", or in two new pictures in a row. Every picture of the channels
  after that must show the same world and the same ring. The characters must come within 0.6 seconds of the last one, or within 0.35 when that one had no box, since the player could have clicked another channel in between: a refusal and a second double click take longer than that. The world alone counts when the
  last two pictures of the channels showed it, no more than 1.25 seconds before.
- **Channels 3 to 6** lie under the box. They are known only when no picture catches it, and more pictures catch it more often.
- **Channels 11 to 14** are read beside the box, but the characters must then come within 0.35 seconds and not 0.6, since the player could have chosen a channel whose ring the box hides. So at 2 pictures a second, as from a browser,
  they stay unknown.
- **Both end** with the login's sign, the channel screen, a window that is gone or another one, and more than 1.25 seconds of pictures of a size at which these screens are not known: the player could then log out unnoticed. Fewer count as no pictures, since on a Mac a window has such sizes while it is being minimized and restored.
- **A change of character** leads from the game over black pictures to "Select a character", and never over the channels (seen twice, by one player). It keeps the world and ends the channel. When pictures were missing for more than 1.25 seconds on the way, it ends both.
- **Without pictures** the channel ends after 1.25 seconds, also while the game is minimized. In play the world ends 5 seconds after the last picture that shows the game. From the characters until the game is seen it ends after 1.25 too: "Back", another world and the characters
  again fit into 5 seconds. A minimized window does not end the world, and its time does not count for it. A picture that a browser's page sends again counts, since the page cannot tell a game that stands still from a share that stalls: a world chosen during a stall can go unnoticed. A picture sent in parts counts only when it shows the status bar, since it can show none of these screens.
- **At 2560 × 1440** the picture can be a whole screen on which the game draws at another size, where these screens would not be recognised. So there the world ends too when pictures come, but for more than 5 seconds none shows the
  game's status bar or a screen before play, or for more than 2.5 after a screen before play. Before play a channel known from 1366 × 768 ends with the first such picture; in play the rules below hold.
- **The Cash Shop** has no status bar, and no other world can be entered from it (decided 2026-12-26; `rust/reader/src/cash_shop.rs`). So at 2560 × 1440 its own screen is recognised, and in play each new picture of it begins the 5 seconds anew, if they are not over yet.
  One sent again does not: a browser's share that stalls repeats the shop while the player can log in to another world.
  Keeping the world on any unknown screen was ruled out: the size can be changed in play and on the screens before it, though not in the Cash Shop (the owner, 2026-12-26; full screen is not known), so a login could pass unseen. Of 5,000 made-up evenings such a rule gave a wrong world in 81.
  - **Its marks** are the headings "Preview", "Cash Inventory" and "Item Inventory" and the tab "CART", each compared in grey at its one place. Three of the four must reach 0.8. The recorded ones reach 0.889 or more in every form in which a browser's picture can come. In 7,763 other
    recorded pictures the best single one reached 0.412 and the third best 0.135. The corner of the book there is no mark, since the screens before play show a book too.
  - **It is looked for** only in a whole picture at 2560 × 1440 with neither the status bar nor the book, while a world is known; that takes 0.1 ms. At 1366 × 768 there is no such limit to begin anew. Where the game is drawn smaller inside the picture it is not recognised, and the 5 seconds run.
  - **Missing pictures** and the channel have their rules as before. So more than 1.25 seconds without a picture, later than 5 seconds after the last status bar, still ends the world there. So does a shop that stands still for more than 5 seconds, and one in pictures sent in parts, of which whole ones come 2 seconds apart.
  - **Tried** with 120,000 made-up evenings with visits, logins from the shop and changes of size: in 60,000 without a stalling share 11 with a wrong world, none in play; in 60,000 with stalls of up to a minute 243, of them 131 in play. Both are as many as without the rule.
    A rule that also takes repeated pictures gave 280, of them 160 in play. Only one visit was ever recorded.
  - **A limit:** a share that stalls after the visit, on a picture of the status bar, keeps the world while the player logs in to another one, as it does without a visit. Before, the visit had ended the world already. In evenings with a visit before each logout and stalls
    of up to a minute, 23 of 20,000 had a wrong world, against 21 without the rule; without stalls none.
- **A sign that cannot be told,** as while the screen fades to black, ends only a choice that is not made yet. No other world can be chosen without the channels' scroll in sight.
- **`server` and `channel` are offered** in the state's values. The world is never visible; the channel is while the window shows it.

**The channel in play** (decided 2026-12-25, part B of the work item). Only the login and the window "Change Channel" change it. The owner recorded two changes: each went through a black screen, back to the same map. No picture tells to which channel. So LeafPeek tells when it *can* have changed, and then the channel is unknown until the player opens the window.

Each picture is a look when it shows the status bar's place. It is **bright** when at least 50 pixels of the 60 rows at the bottom are 240 or more, and otherwise **dark**. Among the stored pictures with a status bar 7,612 are bright, with 544 such pixels or more, and the fading ones have none. No picture, one sent again and one sent in parts without the status bar are no look.

1. **After a dark one** the channel stays only if the map's name is another one than before. The same name, or none on either side, ends it. When a fade has just begun, the picture can still count as bright while no name reads: then the name of the look before it counts, if that was bright too and at most 0.5 seconds earlier. It is never handed on further.
2. **More than 1.25 seconds between two looks** end it. A change is dark for 1.32 seconds or more (1.52 on a Mac), so one cannot pass unseen in less.
3. **More than 1.5 seconds since the game was last seen bright** end it. The recorded changes took 2.02 and 2.03 seconds from bright to bright on a Mac, and 2.11, 2.11 and 1.85 on Windows at 2560 × 1440, and ten portals 1.00 to 1.37. Without this rule a portal and a change beside it look like one portal.
4. **The window** sets it, and the world too.

**Before play is seen to begin,** the channel of the login ends after more than 1.75 seconds without a new picture, and after more than 2.5 without a screen before play. The first is for a browser's share that stalls and sends its last picture again, the second for a covered status bar. The world has limits of its own, above.

- **Only the map's names are compared,** not the title's drawing: under the pointer's hand no name reads and the drawing differs, which kept an old channel.
- **It is also lost though it did not change:** in the Cash Shop, with a town scroll used in that town or a death that leads back to it, at a portal inside one map, between two maps of one name, after a minimized game, after a death with a long black screen, with the minimap closed at a change of map, and when a share stands still for 1.25 seconds.
- **`since`** is when one of the rules last fired, or would have, or when play began to be seen, or when the window contradicted what was known. What was seen after it was on the channel that the window shows, so the Market Analyzer gives that channel to its visits from then on.
- **Tried** with 120,000 made-up evenings: no wrong channel in 13.1 million pictures of play. Without rule 3 there are 26,970 in 4.4 million, and with 2.5 seconds in it 3,287. With a browser's share that often stalls, 66 of 18.6 million were wrong, all from the login.
- **Known ways to a wrong channel:** a browser's share that stalls during the login for less than 1.75 seconds, where another channel can be chosen unseen; and something white over the bottom rows during a change, since fading pictures then count as bright.

### 7.5 Events

Every event carries: its kind, the stint identifier, the time of the frame it came from, and a **sequence
number** that increases by one with each event.

**Framework events:**

| Event | Carries |
|---|---|
| `stint_started`, `stint_ended` | why the stint ended; character name if known; window size |
| `game_window_found`, `game_window_lost` | window size, when found |
| `new_item` | an item that the tables do not have, the first time it is seen |
| `whereabouts_changed` | `server`, the world, and `channel`, each None while it is not known; and `since`, the time from which on the character was on this channel for certain, None when nobody knows. It comes when one of the first two differs from before |
| `capture_paused`, `capture_resumed` | the capture-failure reason; the length of the gap |
| `display_mode_changed` | **planned, not built** (milestone 1): old and new scale and drawing method |
| `panel_shown`, `panel_hidden` | **planned, not built** (no work item yet): panel name |
| `identity_check_started`, `identity_check_ended` | outcome: same character or different character |
| `problem` | a plain explanation: missing permission, a lossy frame format, an extension or plugin that was turned off, and so on |
| `problem_ended` | the text of a `problem` that no longer holds; so far only the interface drawn at a size LeafPeek cannot read (6.2) |
| `value_added`, `value_removed` | a value that appeared or disappeared because an extension was added or removed while running (12.6) |
| `helper_restarted` | a helper's process was restarted; its totals count again from now (12.6) |
| `events_dropped`, `subscription_closed` | see section 7.6 |

Today `problem` tells of pictures that do not arrive, an error in the engine, a helper that failed, and a name that could not be
read in an identity check. **Planned, not built**: `value_added`, `value_removed` and `helper_restarted` (milestone 3), and `problem` for a missing
permission (own work item, 2026-12-19) and for an extension that was turned off (milestone 3). A lossy picture raises an error
instead (section 5.5), and a plugin that was turned off shows its problem in the view (section 12.5).

**Value events**, the same for every value, built-in or from an extension:

| Event | Carries |
|---|---|
| `value_changed` | `old` and `new`, each with its values by name (for a group, all of the group's values together in one event; `old` is `None` for the first), `first`, `across_gap`; `estimated` is **planned, not built** (section 6.6) |

Programs subscribe either to all `value_changed` events or to one value (`value_changed:hp`).

**Helper events** (section 8), such as `level_up`, `exp_progress` and `died`, are produced by the helper library
from value events. An extension cannot make events of its own; a program's own helper can.

**Order of events from one observation**, always:

1. stint events;
2. game window, capture, identity-check and `problem` events;
3. `value_changed` events, in the order values were registered (built-in values first: the level-and-EXP group,
   then HP, MP, the rest), and after them `whereabouts_changed`;
4. helper events, in helper order (section 8): the built-in helpers in a fixed order (`level_up`, `exp_progress`, the death
   events, then the gains), then a program's own in the order it gave them, each after the helpers it requires;
5. `new_item` events.

Events are delivered in sequence-number order.

### 7.6 Subscriptions and delivery

Every plugin (for the `events` its `plugin.yaml` names, section 12.5), and every call to `on()` or `subscribe()` in an
embedding application (section 12.2), creates its own **subscription**, with its own queue and its own copy of every
matching event. The rules below are the same for all of them. Subscriptions never share or steal events from each other, so a program can use both
callbacks and polling, for different or even the same events, without anything going missing.

- **Callbacks** (`on(kind, function)`): each callback subscription has its own delivery thread, so a
  callback that is slow or never returns holds up only itself. An exception in a callback is logged and does not
  stop delivery.
- **Polling** (`sub = subscribe(kinds)`, then `sub.poll()`): returns the events queued since the last call,
  on the caller's own thread. This is the way for programs with windows: on Mac, Tk and Qt must run on the main
  thread, and window contents must not be changed from other threads. A Tk program calls `sub.poll()` from a
  timer in its own main loop (`root.after`). The example overlay shows this.

**When a plugin's subscription begins and ends.** A plugin that is on when LeafPeek starts is subscribed before the engine reads its
first picture, and the events wait for its program, so it gets every event from the first picture on. One turned on later, or started
again after a crash, is subscribed just before its program is started. One that a page shuts in is subscribed again as soon as its run has ended, since its pause can last a minute. Nothing from before is sent to it: the original events could be
counted twice by a plugin that saves what it counts, and ones made again would look like a new stint. It reads the state instead. The
subscription ends when the plugin is turned off, at every crash or failed start, and when LeafPeek stops.

**When a subscription falls behind:**

- **Every event kind is either frequent or not.** `value_changed` is frequent for values marked `frequent` (HP,
  MP) and for groups marked frequent (level and EXP). Helpers declare a frequent flag for
  each event kind they produce (`exp_progress` is frequent; `level_up` and `died` are not). Framework events are
  not frequent.
- **Frequent events** are limited to 1,000 waiting per subscription. Past that, the oldest frequent event is dropped, and one `events_dropped`
  event says which kinds and how many. The program can catch up from `state.snapshot()`.
- **All other events are never dropped.** If more than 10,000 events of any kind are waiting, the subscription is
  treated as stuck: it is closed, the framework logs it, and the program's next `poll()` (or, for a callback, a
  final call) receives `subscription_closed` with the reason. A stuck program therefore cannot use up all memory,
  and nothing is ever dropped silently.

**Reconnecting** (**planned, not built**, milestone 3). Every time an engine starts, it gets a new random **run identifier**, which `hello` reports and
every `resume` must include. Sequence numbers belong to one run. A plugin resuming with a different run identifier
(the engine was restarted) receives `events_dropped` with the reason `engine_restarted` and a fresh snapshot.
Each engine keeps its most recent events (the last 10,000, or the last 10 minutes, whichever is
less). A plugin that loses its connection reconnects with the last sequence number it received and gets every
event after it, so a short network drop loses nothing. If the events it missed are no longer kept, it receives
`events_dropped` and a fresh state snapshot instead.

## 8. Helper library

`rust/helpers/` contains analyses that many programs need. Helpers are optional, and are turned on by the programs that
want them. Anyone can write another helper the same way (section 1.1 names what the built-in ones use besides).

**What exists now** (milestone 2 part 3, `rust/helpers/`): the helpers below, turned on with `Engine(helpers=[...])` when the engine is made, inside the
engine's process and without a time limit. No recording shows a death yet, so the death rules are tested only with made-up values.

Helpers do **not** use ordinary subscriptions, which deliver later on another thread. They use the public helper
interface, which runs in the engine right after each observation's value events, so their events get
sequence numbers in the same observation's block:

```python
class Helper(ABC):
    name: str
    requires: Sequence[type[Helper]]   # helpers whose events this one needs; turned on automatically
    produces: Mapping[str, bool]       # event kind -> frequent? (section 7.6)

    def on_observation(self, events, state, emit) -> None: ...   # emit("level_up", old=41, new=42)
```

`events` holds the observation's framework and value events, followed by the events of every helper this one
requires. Helpers run in dependency order, so asking for `deaths` turns on `exp_progress` too, and the order in
which programs ask for helpers makes no difference. `on_observation` must finish quickly; a time limit for it, as for
readers, is **planned, not built** (milestone 3, section 12.6).

### 8.1 Level-ups

`level_up` (old and new level) is produced when the level-and-EXP group's accepted level rises. Never for
`first = True` values, never across a stint boundary. With the level unread, the level-up is told from the need (7.2):
`old` and `new` are the levels where known, one apart when only one is known, and both `None` when neither is. A program
that does arithmetic on them must allow for `None`.

A level-up told from the need can give way later (7.2, "A value only worked out gives way"). Its `level_up` is not taken
back: a later `value_changed` of the group with a lower level, or with a need that fell, undoes it, and a program that counts
level-ups takes one off then (docs/plugins.md says so). Nothing that ships with LeafPeek keeps a count from `level_up`. A
separate event for it would add to the plugin interface, and is an item of its own.

### 8.2 EXP progress

Produces `exp_progress` for each accepted change of the level-and-EXP group:

- **Net progress** between the two accepted values. Within one level: new EXP − old EXP. Across one level-up: the
  rest of the old level plus the new EXP. **It is negative when EXP was lost**, for example on death.
- `across_gap` from the value event: true when the bar could not be seen in between, so gains and losses in that
  time could not be told apart. The amount is still the correct net change.
- `estimated` across a level-up: how much the old level needed is worked out from the last EXP and percentage before it,
  which is exact to about 0.01% when the bar is nearly full. Across two or more level-ups at once the amount is `None` with the
  reason `table_missing`. **Planned, not built** (milestone 1): with the EXP table (section 11) both are exact, with the full
  EXP of any levels in between, and `estimated` also marks an end worked out from a percentage (section 6.6).
- With the level unread on either side, the relation of section 7.2 decides: the same level counts the EXP's rise
  exactly, the next level counts the rest of the old level as an estimate, as above. A change it cannot explain has
  `amount = None` with the reason **`level_unknown`**; `table_missing` stays for two or more read levels at once.
- When a level-up told from the EXP gives way (7.2, "A value only worked out gives way"), the change back to the old level
  takes back what was counted since the level-up: its amount is the EXP from the values before the level-up to the new
  reading, less what was counted since, as an estimate. It is negative, and counts among **lost**.

The helper also keeps running totals for the stint: **net progress**, **gained** (the sum of the positive
steps) and **lost** (the sum of the negative steps). A program chooses which to show. The EXP tracker example
shows EXP per hour from **gained** and notes losses separately, as the reference project does. Gross EXP (every
single gain before death losses) cannot be seen from the status bar; a later design may get it from the "You
received EXP (+N)" chat lines (section 18).

### 8.3 Deaths

The death helper (which requires `ExpProgress`) follows each stint through three states: **alive**,
**possibly dead** and **dead**. It works only from accepted values and the current HP. A character whose first HP reading is 0 starts **dead** without
anything being announced, and returns to alive without `revived`.

| From | To | When | Event |
|---|---|---|---|
| alive | possibly dead | HP shows 0 | none |
| possibly dead | dead | an EXP fall is accepted, or HP still shows 0 after 3 more observations in which it was looked for (7.3) | `died`, once |
| alive | dead | an EXP fall is accepted, and HP was out of sight at some time since the EXP last changed (a check of 2 seconds or less that finds the same character does not count, see below) | `died`, once |
| possibly dead | alive | HP shows more than 0 | none |
| dead | alive | HP shows more than 0 | `revived` |

- An EXP fall while HP was readable and above 0 all the time is **not** a death: the EXP had been misread.
- An identity check (7.4) holds HP back. When it lasts 2 seconds or less and finds the same character, its frames count
  neither as HP seen nor as HP out of sight: a death then would still show HP 0 once it ends, since a death and its revival
  take longer (HP stays 0 until the death dialog is answered, then the move to town). A longer check counts as HP out of
  sight, so a fall after it is a death with `across_gap = True`. The limit is twice `GAP` on purpose (1 second without a
  reading, after which a change counts as crossing a gap, 7.3): a fall after a check of 1 to 2 seconds is marked
  `across_gap`, but is still taken as a misread. Given up: a death and its revival inside 2 seconds, and a level-up and a
  death in the same check or gap, where only the net gain is seen.
- **At 1 picture a second,** two pictures without the name make a check of a little more than 2 seconds. Where the picture before the check came more than 1 and
  at most 1.25 seconds earlier, a check of at most two pictures and 2.5 seconds counts as short too (`SHORT_LOOKS`), unless HP was 0 just before it or is 0 at its end. Given up there, and where pictures
  come unevenly: a death and its revival inside about 3 seconds, up to 3.4 where they come unevenly. A limit that stays: after a check of three pictures, an EXP misread that stays is still told as a death.
- **Frames that arrive far apart** count the same way. More than 2 seconds between two frames that show HP, with no frame
  between them, counts as HP out of sight, so a fall in that time is a death (`across_gap` is then true, since it is more than
  `GAP`); 1 to 2 seconds is still a misread, as for a check. A check is measured from its first frame, as above, when the
  frame before it showed HP at most 1.25 seconds earlier (`IN_A_ROW`, 7.3). After a longer time with no frame, it is measured from the last frame that showed
  HP instead, since nothing was seen in between either. The helper takes these times from HP's `read_at`, as it is given no
  clock. `GAP` was not taken as the limit for the gap, as first suggested: a fall after 1 to 2 seconds is a misread for a
  check on purpose, and the browser share sends a picture about once a second while the game stands still, so many of its
  pictures would be more than `GAP` apart.
- **A correction is no death.** The negative `exp_progress` that takes back a level-up that gave way (8.2) comes in the same
  observation as a `value_changed` with a lower level or a need that fell, which a death never gives. The helper then takes it
  neither for a death nor for the loss a death still waits for, and leaves what it knows of HP out of sight as it was.
  Given up: a real death in that same observation, whose loss is then lost in the correction.
- `died` carries the EXP lost, when the fall was seen (the size of the negative `exp_progress` step). The
  helper does not need the game's death-penalty rules: it measures the fall.
- Otherwise `exp_lost` is `None`, and an EXP fall accepted later, while dead or after the revival and before any EXP gain, belongs to the same death and is
  reported by `death_updated`, carrying `exp_lost`.
- A second `died` can only happen after `revived`, so one death is never announced twice, and a second death
  is always announced.
- `died` comes after the `exp_progress` event from the same observation, because the death helper runs after
  the helper it requires.
- A death that happens and recovers entirely during a gap cannot be seen. A death whose EXP fall is seen only
  `across_gap` is reported as `died` with `across_gap = True`, because the fall could in principle have another
  cause. Both limits are documented for program authors.

### 8.4 Rates and gain messages

`Gains` tells each EXP, party bonus, meso and item message once (`exp_received`, `mesos_gained`, `item_gained`). The reader gives the lines on screen, newest first, as the value
`gain_lines`. It changes in nearly every frame, so it is marked as not announced (`ValueDefinition.announced`): helpers and snapshots see it, and no `value_changed` is sent. The helper works
out how far the stack of lines moved since the last observation. Messages under another window are missed. An item's name is never guessed, so about one item message in twenty is missed on busy backgrounds. A name that the item table does not have, whole or shortened, is a misreading (for example the end of a name whose beginning was not found): it is told as `item_not_in_table`, never as `item_gained`. The reader also gives `gain_unread`, the places of fresh lines that end in a bracket, as every message it reads does, but could not be read; `leafpeek run` saves a picture of the message area alone for each `item_not_in_table`, and for unread lines at most once a minute, in `~/LeafPeekData/debug`. At most `debug_pictures_kept` debug pictures (100 unless changed) are kept: after each picture, and when `leafpeek run` starts, the oldest by the time in its name is deleted (its `.png` and its `.json`), at most 10 at a time; a picture moved into a folder inside `debug`, a renamed one, and a `.png` or `.json` without its partner are never deleted (`rust/frames/src/keeping.rs`). An item line is read only when 8 empty columns lie before its first ink inside the message area: a longer line could go on left of the area, and if the area's edge fell inside a word space, its last words would be read as the whole name. In every item line seen, the first ink is at column 93 or later of the area.

Something bright behind a letter can make it look like another: with the gap below an i's dot lit up, "Orange Potion" reads as "Orange
Potlon". Light only adds ink, so the font itself says which letters can be changed into which (`Font.lit_from`). A name that no item has
is put right only when the added ink lacks the shadow that real ink casts, at most 3 pixels were added, and exactly one known name
results. Otherwise it keeps the name read, so that an item the tables lack is still told as `item_not_in_table`. A name the tables have is
never changed.

**An item the tables have is told at its first reading.** One message in six is read in one picture only, mostly because something bright
moves behind it. So the reader must not hand on a doubtful line: a line with a known name counts as not read when it could really say
something else (`gain_messages._doubtful`). It could, when

- a letter of the name or a digit of the count lacks the shadow of ink that light could have added, such as an 8 made from a 3;
- a shortened name is not as wide as the game cuts names (70 to 105 columns with its dots); or
- a longer name that ends with a space and this one can be there, because at least half of the edge of its extra letters is brighter than
  the pixel where its shadow would be, by 15% of the line's strength or more. A see-through window of the game leaves about 30%, so
  "Maple Leaf" with its beginning under one is not read as "Leaf" (work item
  2026-12-19-gain-messages-a-name-that-loses-its-beginning-behind-a-see-through-window-is-counted-as-a-shorter-item).

The last two are about names that lose their beginning. The strength is taken from the last bracket. Over bright ground it comes out too
high, and letters on darker ground further left are then too dark to be ink: "Blue Snail Shell" was read "Snail Shell" in lines drawn over
recorded ground. Two equal readings do not prevent this, since the ground stays the same while the character stands still. A strength of 0.95,
which was enough for one reading before, does not either, as it is the strength that is wrong. An item the tables lack is told after two equal
readings at every strength (work item 2026-12-19 on an item read only once).

Three limits stay. Below strength 0.58 a shadow can be as bright as ink, so light behind a letter is found there only over clearly bright
ground. A longer name that the tables lack cannot be looked for. A beginning under a solid window or the mouse pointer leaves no trace.

**Over almost white ground an item line is read by its shadows.** There the ground has ink's own colour, so the line cannot be taken apart by
colour, but only ink casts a shadow. When no text is found, the line gets a second try (`gain_messages._item_by_shadow`): it is read by drawing,
as in a browser's pictures (below), and then has to say exactly that. All of its ink must have the colour at the line's true strength (ink less its
shadow), and nothing else in the columns of the name and the count may look like ink beside a shadow. `_doubtful` is asked as well, and a line it
refused gets no second try. A name that ends a longer known one is never read here: "Leaf" may be the end of "Maple Leaf". Looking whether
letters show where the longer name would begin was not taken, as a solid window shows none and looks like ground. On the Windows recording this
tells 20 of 22 item messages instead of 16 (work item 2026-12-12 on gain messages over bright ground).

**How far the stack moved is judged by how fast its lines fade** (`gains._moved`). The same message often comes several times in a row, so its text
does not tell whether a line is new. All lines fade at one speed. It differs between recordings, from 0.1 to 1.2 of a line's strength a second,
but hardly changes from one picture to the next. `Gains` keeps the speed it saw last and forgets it when a stint starts. Two rules rest on it:

- **A line may look a little brighter than before** (0.06), as when something bright passes behind it, but only when it is too weak to be a
  new one. Before, one such line made the whole stack look new, and its messages were counted again.
- **Lines that hardly fade while play goes on are new ones** with the same text. This counts once against a number of new lines, not once for each
  line, because all lines fade together: when the game stands still for a moment, they all stop and are still the same.

On the 86 recordings this removed all 5 messages that were counted too often (189 EXP, 72 mesos, one item) and lowered the lost ones in the
sharp recordings from 9 to 3; the status bar's EXP was the check. Allowing a brighter line everywhere was not taken: it loses up to five times as many
equal messages. Waiting for a second picture was not taken either: it loses more than it saves. The numbers suit pictures in which new lines look strong
(0.94 or more from LeafPeek's own capture, 0.88 as a browser sends them). They do worse in pictures blurred as those before 2026-12-03 were
(section 5.1), where no line passes 0.581 (work item 2026-12-19 on messages counted again).

To follow the stack, `Gains` must say whether a line is the one it saw before. Two item lines can be one message only when their count is
the same and their names are alike (`gain_messages.alike`): equal, one a shortened form of the other, or, when the tables lack one of
them, with letters that light could have changed. Two known names that differ are two items, even by one letter. Before, only the count
was compared, and an item picked up right after another could be taken for it and lost (work item 2026-12-19 on Orange Potlon).

**A number with a digit that could be another one is not read** (`gain_messages._could_be_another`). An 8 has five pixels that a 3 lacks. What is
behind a line can change their colour, most of all in a browser's pictures, where the ground's blue spreads into the ink. Then they are no ink by
colour and a 3 is left: 85 mesos were read as 35. But they are still as bright as ink and cast its shadow. So the digit read is compared with each
other digit, only in the pixels that one of the two has and the other lacks. When 80 % of them speak for the other digit, the line is not
read. This holds for LeafPeek's own capture and for a browser's pictures.

- On lines drawn over recorded ground it takes away nearly all wrong numbers and about 1 right line in 1,000. No recorded line is lost.
- Asking for a wider gap between the best and the second-best digit was not taken: it loses far more right lines, and wrong numbers stay.
- Taking the other digit instead of refusing was not taken either: it leaves more wrong numbers. The message can be read in the next picture.
- A few wrong numbers stay where the line's strength is estimated much too high (work item 2026-12-19 on an 8 read as a 3).

From a browser's pictures (`from_browser()`) the reader takes ink by brightness, not by exact colour, and tells yellow from white by blue
alone: the browser keeps colour only once per 2 × 2 block and spreads it. Item lines there are not taken apart letter by letter, as pale
ground behind a name passes any rule loose enough for the browser's ink. They are found by drawing: the ending " earned. (Category)",
then the count from 1 to 999 whose drawing differs from the line in the fewest pixels, at least 4 fewer than any other count and
fitting itself (a drawn 3 also fits an 8, so fitting alone cannot choose), then exactly one of the category's names, whole or shortened,
must fit (its ink bright and its shadow there), beginning where letters begin with nothing letter-like in the 8 columns left of it; a shorter name is not read when a longer one that ends with it could be
there with its beginning hidden. When several forms fit, the line is read as the whole name if each of them can only be that one item, by the rule that
names a shortened name (`items.identify`): the dots of "Blue Seraph..." lie inside the "is" of "Blue Seraphis". "Bloody Mant..." can also be
Bloody Mantis Pants, so Bloody Mantis stays unread (work item 2026-12-18 on a name's own shortened form). Such a line is marked `drawn`. `Gains` tells it at once, as every
known name; that matters most here, as the share sends only about two pictures a second (work item 2026-12-18 on gain messages from a browser's pictures). This needs the
Windows letters for a browser on Windows, which `font_set: auto` gives (section 9).

Lines read exactly as in the last picture, with one read at least, are taken as the same moment of the game: `Gains` tells nothing
for them, and moves the time it keeps for each line on with the clock. The browser share sends its last picture again while the
game's window does not change, and such a picture must neither count its lines again nor make the next real picture look many
seconds later (work item 2026-12-18, the same picture sent again). Different pictures in a row did not read as exactly equal lines
in the kept browser pictures or the recordings.

The time of `mesos_gained` and `item_gained` is that of the picture in which the message was told, not when it appeared. In the recordings
all mesos in view were told in their first picture, and 97 of 100 items too; the latest item was told after 1.03 seconds, when its name could
first be read. A covered message is told when it is uncovered, up to about 4 seconds after it appeared. So the
Progression Tracker can count a gain from the last moments before Start or Resume: 13 gains in 3,233 made-up clicks, up to 0.7 seconds back, and up
to 3.7 seconds back with the messages covered (71 gains while an item needed two readings). An item read once before Pause or End is told then,
and is no longer left out. There is no rule against this, because messages fade at different rates and some start at half strength, so a rule by strength lost
real gains (work item 2026-12-19 on gain messages from a pause, which also has the numbers of a rule for items that was not built).


`RateTracker` turns any numeric value or running total into a rate per hour over a chosen time window, ignoring
gaps when asked to: the window is of time that counts, so after a gap left out the rate goes on from where it stood. The EXP tracker uses it for EXP per hour; the same class gives mesos per hour.

`Stretches` (`rust/helpers/src/stretches.rs`) holds the time that does not count: stretches that touch or overlap are one, so each second is left
out once, whatever for. The Progression Tracker has one for each session, with the pauses by hand, the time without the game and the time without
a fight (below). The session's length is all its time less what the list covers, and both rates rest on the same list (work item 2026-12-24 on the
player who is away).

`Presence` (`rust/helpers/src/presence.rs`) says since when the player gives no sign of themselves, from what the game shows and from nothing else:
no keys, no mouse, no idle time of the computer (section 2). A sign is EXP that rises, a gain message, HP or MP that falls, another map, a window that
opens or closes, another page of a player's shop, another item under the pointer, or the game coming back from being minimised or closed. HP and MP that
rise come by themselves, and the rows of the player's own shop change when somebody buys, so they are none. After two minutes without one the
player is away, since the last sign; while grinding, the longest silence measured was 41 seconds. In doubt they are there: after two pictures more than 5
seconds apart the two minutes begin again. After two minutes or more without any picture the first one after it tells: with a sign, such as more EXP, somebody
played meanwhile, and without one they were away. So the computer's sleep does not count, during which a program's clock may run on under Windows. A picture handed in again counts as a picture, since a browser's share gives no new one while the
game's window stands still. None of LeafPeek's own plugins uses it since 2027-01-02.

**The Progression Tracker's time runs only while the player fights** (asked by the owner, 2027-01-02). The time between two signs of fighting counts if it is no longer than 20 seconds, and no other time does.

- **A sign** is EXP that rises (`exp_progress`), or MP or HP that falls. A window, a walk to another map or a gain message is none. HP is one for the player without MP at a boss; it cost 7 seconds of wrong time in the recordings.
- **20 seconds and not 10:** in 7.7 minutes of recorded hunting 10 seconds stopped the time wrongly once, and 20 never. Both let about the same wrong time through, 26 seconds in 24 minutes without fighting. That is little to go by, so the log has a line for each silence above 10 seconds.
- **The time shown is that of the last sign,** so it stands on a walk, catches up at the next sign, and never runs back. A clock that runs on and is taken back by 20 seconds was turned down.
- **The session goes on by itself** at the next sign. Only the button ends a pause that the button began (the owner).
- **No reading is no silence:** a gain of EXP stands for the time since the EXP was last read, from 5 to 90 seconds. One kill after ten minutes without a reading tells nothing of these ten minutes.
- **What came while the clock stood** is in the session's sums and not in the numbers per hour, or one reward would make them jump.
- **What it cannot tell:** a boss fought without MP and without hits, and from about level 57 any fight without MP, since the EXP is not read there. The switch `only_while_fighting` is for these.

The code is `plugins/progression_tracker/fighting.ts` (what is a sign) and `session.ts` (the 20 seconds). The measurements are in the work item `2027-01-02-the-progression-tracker-starts-its-time-at-the-first-exp-gain-and-pauses-after-10-seconds-without-one`.

`covered` (`rust/helpers/src/covered.rs`) says when a place of a list that is not read now (the mouse covers it) may be shown as it
was read before: only while everything read shows that the list has not moved (the same key fields where both are known, the same
number of places, at least one place read both times and every such place the same, and no other shift, among the shifts that
compare read places, matching). `remember` keeps the program's memory and gives each place with the time it was last read and
whether it comes from the memory. Within one shop the title and seller never change when its list scrolls, so only the scroll bar
can show a scroll: when the bar is unread in either picture (common on Windows), the rows alone decide, and a scroll whose rows
happen to match is not caught. What the relaxed rule keeps must therefore be shown as remembered, with its age: the Debugger draws
it in violet. For the inventory and an NPC's shop, which have no title and change under the cover, it is stricter still (2026-12-24): nothing old while the tab does not read or no
item does, none where another part of the tab is in sight or, on the player's side of an NPC's shop, once the mesos changed, none when only empty slots agree, and never over a
slot or row in plain view that does not read. While the part in sight or the mesos do not read, the places that agree decide, since what covers those often covers slots too. The Market Analyzer draws its price labels unmarked, so it passes `unknown_differs=True`, and a key field unread in
one picture only counts as a move; what it keeps then needs the bar read and unchanged in both pictures, the case the scroll bar
thumb's rule (a later item) addresses. Since 2026-12-19 the bar is read more often, from its thumb alone, whatever covers the rest.

**The covered rows of a player's shop** (`rust/helpers/src/remembered.rs`, asked by the owner 2026-12-23, decided 2026-12-24). `RememberedShop` follows the states and holds
every page seen since the shop was opened. In doubt it shows nothing old, and what is known waits: the next sign brings the rows back. Only what speaks against them makes it forget. It is for showing only, never for storing.

- **The bar names the page.** While the page is not left, its rows stay, also with every row covered. It counts as left once another page or no shop was in sight, a picture left the page
  in doubt, or the helper was told nothing for more than 2 seconds.
- **A page that comes back needs a row that agrees,** and none that differs. Within 60 seconds of the page's newest reading that row brings back all of it. Later it speaks only for itself
  and those above it, since a row taken out moves only those below.
- **A row speaks only for those that were certain together with it** when their page was left (2026-12-24). The others go on waiting: they are not given up because another row of the page was read
  meanwhile, and that row does not vouch for them. Once the page was left a second time they come back only where the bar names the page, since a row from so long ago is a poor sign of which page it is.
- **The price of that minute** (decided 2026-12-24): a row taken out while another page was open can be shown until a row differs. So a row of a page that was left says so (`left`), and
  is marked at once.
- **With the bar covered** the page is the one where a row that is the only one of its kind there reads as before, and none otherwise. Where two pages fit, or only alike rows
  agree, nothing old is shown. With no row either, the item under the mouse counts on its own remembered row alone, and only where the page has it once.
- **A description that names another item** than the covered row remembered under the mouse says that a row was taken out or put in (2026-12-25, `moved_from`). That row, those below it and every other page are forgotten. Only what is certain counts: the page, the
  mouse's row, a name of the tables that is no part of the other, and a description that is not left over from another page. At the picture's edge, where the hand can be a row ahead of the box, it counts from the second picture running. A row taken out below the mouse, or for one of the same name, is not noticed until a row reads.
- **A row taken out or put in on any page** forgets them all. Rows read without the bar have no page's name until the bar reads together with one of them.
- **Another shop:** another seller or title, or 2 seconds and two pictures without one. While a seller that was read is covered, the title and a row must both agree, and what is shown is marked from the first such picture on.
  In a shop whose seller never read, each picture can be of another shop with the same title (2 of 58 titles belonged to two sellers): a row must agree each time, and rows that others replaced are given up.
- **The Debugger goes by it too** (2026-12-24), and says of a place past the list's end that the list ended before it when last seen. The numbers of its rows still come from `ShopSlots`, by which the checks go.
  While the seller is covered and the title and a row agree, it shows the old rows with `page perhaps left since`, and the Market Analyzer shows none. That is meant: a display for finding faults shows what the helper holds and that it is in doubt, and a price beside a row must be of this shop.
- **On 495 of Chrome's pictures from Windows** (counted with version 0.3), of the covered rows that were read before the web page kept 248 of 300 in other players' shops (172
  of 301 before) and 118 of 121 in the own shop (44 before). None was wrong. For 37 only the rule's own signs say which page it was. Of the 15 lost, 13 are in shops whose seller never reads.

**The true place of a row in a player's shop** (`rust/helpers/src/shop_slots.rs`, asked by the owner 2026-12-22). A player's shop shows six slots at a time, and its scroll
bar turns whole pages, unlike an NPC shop's, which moves by rows (the owner). `ShopSlots` follows the states and gives each row its number in the shop: 7 to 12
on the second page. The Debugger shows these numbers and the Market Analyzer keeps its checks by them, so that what the owner sees is what the checks go by.

- The thumb of page k (from 0) of P pages stands at 186 x k / (P - 1). In 2,434 pictures kept on the owner's Windows PC it stood at 0, 62, 93, 124 and 186
  only: 93 between the ends says three pages, 62 and 124 four (one shop). The last page is not filled up with rows of the page before. No limit of pages is built in.
- The list can change its length while it is open. All is forgotten when the bar stands where no page of the known number stands, or when a page not seen before has mostly the
  rows of another, and most of the other's rows: then the bar moved, and not the page. Until 2026-12-27 the first alone was asked, and a last page with one row like one of another page was
  taken for another list at every look, so that the middle page had no number. **Known limit:** two full pages of the same wares are still taken so, and so is a short last page that is first seen while a
  description covers three or more of its empty places. `RememberedShop` hands every page over as six places, so that it still forgets such a list (it shows less, and nothing wrong). Where three or more rows go at once without the page in sight telling it, the last page can have the number of the longer list until something contradicts it.
- 186 is the last page of any list, so until a place between was seen the number is a likely one, `7?`, as for two pages. Where the page is not known at all, the
  rows are `?+1` to `?+6`.
- **A row that does not read at the end of a short list** counts as a row, and not as an empty place under a cover, where its text is in plain view (`text_in_view`, 2026-12-26).
- **Empty slots** (2026-12-26, from the owner's hovers that were asked for again and again). A description lies over the empty places below a short list too, and they looked like rows that do
  not read: the list then seemed longer, and shorter again when the mouse left, which ended the checks of its page. The reader now knows an empty slot by the place of its picture, all of the empty
  colour, with the shop's darker line down its left from 3 rows above it (the line of the inventory's equal slots begins at the slot), and with no letter in sight before the cover: true of every empty slot in plain sight in 5,288 stored pictures, and of no slot with an item, sold ones too. Under the hand or an item it drags, a slot is empty when all that is left of its place in sight is so, both lines show nothing but the row's colour, and the price line shows more such columns together than any gap in a price has, where even "1 for 1 mesos" has letters. Where that place is hidden in another way, `ShopSlots.length`
  says how many rows the page can have by what it showed before. A page first seen so asks for its hover once more, since a row that nobody read can have gone there; a hover still waiting for its row is dropped with it. **Known limit:** where a piece that does not read is added and the hovered last piece is taken out, both under one description, the old check stays on that slot while its row does not read. So does the check of a hovered piece that goes while one alike takes its slot and the page keeps its length, as when the next page's first row moves up.
- **The Debugger** outlines empty slots in grey, with their numbers, and says the page: `page 2 of 3`, `page 2? of 2?` where a longer list is possible, `page 1 of ?`, `page unknown`.
- A description lies over the bar, and its place is mostly read through it. Where the item's own picture or a window hides the thumb, the page is the one before, while every row read is one that page had. **Known limit:** a page turned meanwhile to one that looks
  the same is noticed only when the bar is read again.

## 9. Two kinds of text in the game

This matters for every text reader. It was found by looking at the installed Mac version.

1. **Text drawn as artwork**: the LV badge, the EXP-bar digits, damage numbers, button labels. These are images
   in the game's data and look the same everywhere.
2. **Text drawn by the operating system's font engine**: character names, chat, the "You received EXP" lines,
   tooltips. The game asks Windows for Arial. On Mac the game runs inside CrossOver (based on Wine). Its
   settings replace Arial with Bitstream Vera Sans, but the recorded frames show real Arial (milestone 0, question 7).
   Why is not known; another Mac may differ. These letters can therefore have different shapes depending on **how
   the game is run**, not just on which operating system the player uses. Mac players also use Whisky (another
   Wine-based tool, font substitutions not yet checked) or Parallels (real Windows, so real Arial).

The framework therefore keeps several **font sets** for system-drawn text: `crossover` (the shared files, measured on a
Mac) and `windows` (decided 2026-12-13). Artwork templates are shared by every font set. The interface's size is told
from artwork alone, so it never depends on the font set.

- **Which set reads a picture** follows the computer the pictures come from (`pictures_from`, section 5.5): a Mac's or an
  unknown computer's are read with `crossover`, Windows' with `windows`. The core's `font_set` setting (`auto`, `crossover`
  or `windows`) can force one, and `leafpeek read`, `events`, `run` and `doctor` take `--font-set`. Nothing is detected from
  the pictures, so pushed pictures whose program does not name the computer, and a browser's sharing from a system the share page does not
  name as a Mac or Windows, are read with `crossover`. Detecting the set from text known in advance is not built: its rule is kept in the
  spec of 2026-12-12-choose-the-font-set-at-run-time-from-text-known-in-advance-for-frames-that-cannot-say-which-computer-drew, for when a
  player reports a game that runs elsewhere than the browser, or a browser on Linux.
- **New letters begin with a new picture.** When the computer changes in the middle of a run, a picture sent again (7.2) keeps the set it
  was read with. Read with another set, a gain message could go unread and then be read again, and was counted three times in a test.
- **A set other than `crossover` is an overlay**: `builtin/templates/<set>/<name>.json` holds only the letters that differ
  (`letters`) and those the set does not have (`left_out`), merged over the shared file when it is loaded. A correction to a
  shared letter so reaches every set. A letter may be marked `predicted` when its spacing comes from a prediction rather than
  a picture; `cargo dev description-font` marks each entry with a side no gap set, and the space when no word gap settled its
  width, and a later run that measures them writes them without it. Reading never looks at the mark. Every cache of letters is kept per set, and `analyse(..., font_set=...)` says which set a picture is read with
  (`leafpeek.extend.font_set()`).
- **A reader never fails on a missing letter**: a fixed text (a job, a gain message's phrase) that the set cannot draw
  (`Font.can_draw`) is skipped, so it is not read rather than misread, and a reader that raises is logged once.
- **The tools that learn letters** (`cargo dev minimap-font`, `cargo dev description-font`) take
  `--font-set`, and on Windows refuse without it. `minimap-font` writes an overlay for any set but `crossover`.
  Both learn a name the table writes with a curly apostrophe as if it had the straight one: learned as a letter of
  its own, the curly one would have the same ink, and every name with an apostrophe would have two readings.
  In a shop's row and in a description's name the curly one has one more empty column after it (seen on Windows, 2026-12-22). These readers try it only where the straight one
  reads nothing (`gain_messages.with_curly`), so no text gets a second reading. How gain messages draw it has not been measured: they still take the straight one's width.
  `description-font` writes only another set's overlay (the shared bold letters are not rewritten from pictures; `--dry-run`
  works for any set). The shared letters were drawn by a tool of version 0.3, which refused `windows`
  (decided 2026-12-13): it drew with FreeType, which draws Windows' Arial like the shared letters, so its overlay would only
  undo the shared J's correction by hand. `cargo dev build-templates` writes only artwork,
  shared by every set, so it takes none; a change to a shared artwork file made from Windows pictures must pass the Mac
  identity check before it is merged (docs/recordings.md).
- **What Windows draws** (2026-12-12): Windows' own GDI, asked for Arial at the game's size without smoothing, draws the
  plain letters as the game shows them on Windows, except the `f`'s hook. So GDI predicts a letter's spacing, never its
  shape: shapes are measured from pictures. Of GDI's letters against the shared `names` letters, 62 are the same, 12 differ
  only in spacing, and the d and f in shape; the game's own f on Windows is the shared one. The game's smoothed bold text (item names in descriptions) matches neither GDI nor FreeType's
  Arial on Windows, so its letters are learned from pictures in their own item
  (2026-12-12-learn-the-bold-description-letters-from-windows-pictures).
- **The windows overlays so far** (2026-12-13): `names` (the d's shape and 13 letters' spacing, and five signs the Mac's letters lack), `mesos` (only the comma,
  whose next digit starts a column further on) and `minimap`, learned from Windows titles alone (58 entries on 2026-12-27, enough for at most 228 of the 378 titles;
  `tasks/win-minimap-letters.yaml` asks for more). Counts and the other
  files read as shared. Windows draws some minimap title letter pairs touching, with no empty column between them (the W
  and a of Warning, the V and i of Victoria). A title letter may therefore be an entry of two characters (decided
  2026-12-13): it is matched over whole pieces like any letter, the gap inside it fits only where the title has no space, and
  `cargo dev minimap-font` learns one when no grouping of single letters fits a word, taking exactly one adjacent pair as one
  piece that is unlike every known letter and wider than its known letters. The windows overlay holds "Vi", "VI", "Wa", "Wi", "va", "vi" and "ys". Other
  pairs read as no map until a picture shows them; the Mac's letters hold no pair, so its reading is unchanged.
  The overlay also names its own measured gaps (`pair_gaps` and `word_pair_gaps`, below): a key it does not name would be the Mac's.
  In `names`, the "j" keeps one empty column on its left, not none, and `~ $ ] ^ }` were added (2026-12-19). "~" is in five shop
  titles; each of the others is in one only. **For this font alone, a sign seen in one of LeafPeek's own captures may be learned
  when Windows' own drawing (GDI, Arial, 12 pixels, not smoothed) gives it the same in every pixel and in its place: that drawing
  is then the second witness.** A sign no capture shows is never learned from GDI ("[" is left out for that), and GDI never outvotes a
  capture: it is wrong for the f's ink and for the j's place (work item
  2026-12-19-windows-letters-the-j-stands-one-column-off-and-are-missing-so-some-item-names-sellers-and-shop-titles-are).
  Then `bold14` (2026-12-13), the bold letters of descriptions' names, learned by `cargo dev description-font` from pictures
  that label themselves (below); every shared letter not learned is left out, so a name with one reads as no name, never as
  a Mac letter.
- **The bold name letters on Windows label themselves** (2026-12-13, at the owner's request for a way that needs no
  labelling by hand). In a picture of a description, the shop row or inventory slot under the mouse (the point 9 columns
  left of and 38 rows above the dot's corner, at the interface's size; measured from the box's top, as the owner's Mac
  captures of 2026-12-14 showed: a line above the name naming the player who made or first owned the item begins the box
  24 rows higher, `descriptions.OWNER`, and the point is then that much higher than the name alone gives) usually says which item it is: a read row, or a name
  line that shows itself whole or shortened with "..." (a covered line gives nothing: half a letter can read as another).
  The line naming the owner is not read, so a description is paired with a row only when both points, the name's and the
  one `OWNER` rows higher, give the same one text: whichever the mouse is on, it then names the same item. Otherwise the
  pairing depends on that line, and nothing is taken (work item `2026-12-14-descriptions-pairing-a-description-with-its-shop-row-for-letter-learning-name-line-is-24-rows-off-when-the`: on the Windows
  pictures of 2026-12-18, 16 of the 30 pairings remain, and no letter or sample learned before came from a wrong one).
  Its text gives the names the description can show, and `description-font` (`rust/dev/src/making/description_font.rs`) cuts the
  name's exact-white ink at each name's spaces and groups each word's pieces into its letters. A line is taken only when
  exactly one name fits it in exactly one way; a letter's ink is learned only when lines of two different names agree.
  Two letters that touch (`tt` in Attack) are learned as one entry, as the minimap title's are (2026-12-14): once nothing
  more is learned with single letters, a line no name fits without a pair is tried with one adjacent pair per word (one
  piece, unlike every known entry, wider than its known letters), and what such lines teach is kept only when it changes
  nothing learned without them that reading depends on (no disagreement; the same ink; the same gap between any two
  letters whose sides the gaps linked, a linked group being free to move as one; the space's width when a word gap settled
  it); otherwise they are set aside. A side no gap set (the `before` of a capital seen only starting words) may be set by
  them, and two linked groups may become one. Both tools cut and group through one shared module (`rust/dev/src/making/groups.rs`),
  each keeping its own count of how few pieces a line may have. The spacing is learned as gaps: a picture shows only the `after`
  of a letter plus the `before` of the next (plus the space's width across a space), so all gaps are solved together, each
  group of letters they link keeping one free offset (set so that its smallest `before` is 0); a pair of letters never seen
  side by side reads right inside one group. Across two groups, or across a space whose width no word gap settles, the gap
  can be wrong; since the letters' ink must still match exactly, that can only add or drop a space, and a name is taken only
  when the item table has it, so the worst is another table name. Nothing is written when a letter shows two inks, a
  pair two gaps, or the gaps no spacing. A box within 8 pixels of the frame's right or bottom edge (the game may have pushed
  it away from the mouse; a pushed box was seen 1 column from the right and 5 rows above the bottom) is not used, nor one with the
  worn item's box beside it there, since the game moves both; the box
  ends with a clear pixel and one more of tint, which the measurement looks past. Its bottom is the lowest end of its colour
  down its left and right margins: the pointer can lie over one of them (in a box pushed up), never over both. The description follows the pointer one
  frame late, so in a recording, and in samples kept in play, a line counts only when the frame before showed the same line
  over the same row's text (a single picture, checked by eye, counts alone). Each run learns from nothing again, so a run
  that would drop a letter the overlay has writes nothing unless given `--allow-fewer`. Each run solves everything again from the committed name lines
  (`tests/fixtures/windows/bold14/`, white ink only) and the sources given. On the windows set, `_name` takes a name only
  when the item table has it, so a misread name is never learned as a new item. The first run (2026-12-13, the owner's 17
  kept pictures) took 6 lines and learned 20 letters (`. : C D E S a c d e g h i l m n o r s t`), enough for 51 table names
  by their letters and 23 with every pair of neighbours placed; the space's width is not settled by them (every word there
  begins with a capital never seen inside a word), so the Mac's 4 is kept, which reads the seen word gaps alike. More come
  from samples kept in play (section 12.5). The second run (2026-12-14, from the owner's first samples kept in play) took
  6 more lines and learned F, L, M, b and p: 25 letters, enough for 148 table names by their letters
  (work item 2026-12-14-windows-bold-letters-learn-f-l-m-b-and-p-from-the-name-samples-kept-in-play).
  An improved item's name is orange and ends in "(+N)", which no row shows. So such a line is never taken in play, only as a
  committed one whose N a person typed from the picture, checked against the item's slots; its name without the "(+N)" must be
  in the table, and one item's name with two N counts as one name. On 2026-12-19 18 such lines taught `+ 1 2 3` and the touching
  pairs `+4 +6 +7`. The N 5, 8, 9 and any with a 0 are not learned, nor a 4, 6 or 7 that does not follow the "+" (as in "+14"):
  the whole name then stays unread, since a wrong N, or an improved piece given as a clean one, is worse than none (work item
  2026-12-19-windows-read-the-n-behind-an-improved-item-s-name-so-that-scrolled-pieces-get-their-name).
  The small bold letters of equipment stat values (`windows/bold12.json`) are learned the same way with `--letters bold12`,
  each value labelled by its own line and, when the name reads, by `equipment.json` (the Type from the item's ID, an
  unchanged stat's standard, a changed stat's base checked against it); a letter is also kept when two different items show
  it in a text from the tables. The first run (2026-12-16, the 19 surveyed descriptions) learned `+ 0-9 D H a e g r t`, and 3
  of the 19 read in full: as exact-white pixels a letter falls into pieces one column apart, like the gap between letters,
  so most Type and speed lines fit several ways. Value lines are kept as samples in play (`samples/bold12/`), and a collection
  task asks for the missing Types and speeds (work item
  2026-12-13-learn-the-small-bold-letters-bold12-of-equipment-stat-values-from-windows-pictures).
  The second run (2026-12-19, 169 exact captures of player shops) added `B C G S T l m o p s w` and the touching pair `ve`:
  16 of 51 different descriptions read with their names (8 before). Outfit, Shield and the sword Types still fit several ways
  (work item 2026-12-19-windows-learn-the-missing-words-after-type-and-attack-speed-so-that-more-equipment-descriptions-read-in-full).
  The third run (2026-12-22, 1,888 kept pictures and 188 samples kept in play) added `- A E O P W b d f h i n u x`: once names with a "(+N)"
  read, more items named their own Type. Every Type reads now, and 53 of 67 different pieces read in full (23 before).
  "Very Fast" still fitted several ways: it also fits "Fast", with an F as wide as "Very F". Since then a way that contradicts a line
  already taken does not count, which taught `F` (59 of 67). It counts as a contradiction only where the taken line has no other letter
  still unknown, and shows the letter narrower: a wrongly labelled line, whose letter swallowed its neighbour, so never rules out the
  right way. The rule holds for the names' letters too, and changed none of them. V and y have one text only: no weapon in the item data is
  "Very Slow" (checked 2026-12-22). So an Attack Speed's letters are also learned from one text, when two different items show it with the
  same ink and the letters known leave only that one of the five fixed texts; the run says so. That taught `V y`, from a Bazlud and a Sai
  (work item 2026-12-22-windows-descriptions-read-very-fast-by-learning-letters-from-one-fixed-text-on-two-different-items).

The installed game also ships a font of its own (Noto Sans KR Medium, embedded in its interface data) and maps a
font called Moris9 to Galmuri9 on Mac. Milestone 0 found Arial for names, chat, EXP lines and most other text. The full minimap's title
(2026-12-06) is in smoothed white letters with a shadow, on a light blue panel. Each pixel is taken as ink when it is at least
half way from the panel's colour to white, which gives the same letters on any panel. At that level a letter can fall into
several pieces, such as the two strokes of an H, so its letters (`builtin/templates/minimap.json`) are learned with
`cargo dev minimap-font` from recordings whose titles a person names, and matched from their first piece to their last. Single pictures saved with the overlay's Capture button serve as well as recordings. As of 2026-12-07 it has 58 letters, enough for 318 of the 359 titles (the rest need G, ' or Y); the minimized bar's letters cover 358 (all but the one with `*`).

**Where the full title begins** is measured from the right edge of the map's icon: the last column in which at least 20 of the
icon's rows are near black (25 until 2026-12-26). Most icons have 33 there, but the wreath of Forgotten Hollow's stage 4 has white
pixels on its edge and only 23, so the edge was taken a column too far left, and three white pixels of the wreath for a cover before
the title. Both lines must begin 5 to 8 columns after that place, with only the panel before them. A dark box over the icon and the
title's beginning can pass for the edge, but then the street must still be whole after it, since no street ends with another.
A map without an icon, such as Marr's Forest, is known by the panel's left border (2026-12-26): a white column, a darker one, and then
the bare panel for 8 columns in every row an icon would take, where beside an icon only 4 are bare. The ink begins 11 columns right of
the white one, and the same rules hold after it. In a browser's picture the white column counts by its brightness, since the scene's
colour mixes into it.

**Gaps in the full title** (2026-12-19). Two letters of a word are never read when they are further apart than expected. Otherwise
something that is not ink could hide a narrow letter and leave another map's name: "VII" read as "VI", since V and I are 1
column apart and the 4 columns left were a gap the digit 1 also has. The letters file keeps the gap measured for each pair of letters,
inside words and across a space, and `cargo dev minimap-font` adds to them.

Most titles hold a pair no picture showed. Its gap is worked out from the others, as the bold letters' spacing is
(`rust/picture/src/spacing.rs`, which both use). On the Mac this gave the right gap for each of the 136 pairs it could be checked on. A
pair the others do not settle may have any gap letters have; a test hides every run of letters inside every name of the table, with both
font sets, and none may read as another name. A gap narrower than expected is allowed, since something hidden only widens one.

Other characters' and monsters' name tags are the names font (`builtin/templates/names.json`) in white on a box 16 rows
high, with rounded corners, that darkens what is behind it to 3/8 of its brightness. The box is the text's advance plus 4
columns wide, and the first letter's space begins 2 columns inside its left edge, so the last letter's space ends 2 columns
inside its right edge. On 2026-12-10 this was checked across 6,741 recorded frames: 57 tags agreed and none disagreed. That
fixed, for every character seen, its empty columns on the left as a first letter and on the right as a last letter, which
the player shop's check that a seller's name is centred relies on (pairs read exactly in tags and shop lines carried the
values from letter to letter). Q, U, j and 8 at either end of a text, and X at its end, were not seen and stay unchecked.
The values are pinned by the answer books (section 14.4). To repeat the check on new recordings, take a disagreement as real
only when two sightings agree on it and the pixels show the box's own edge, since dark background beside a box makes it
look wider.

## 10. Templates

- **Stored at game size (1×)** as small bitmap descriptions (which pixels are ink, in what colour, how wide each
  character is), like the reference project's font files. They are never stored at a particular window size.
- **Compared at normal size**: the engine brings the picture to normal size first (section 6.2), so no template is drawn.
- **Planned, not built** (milestone 1), with the next point: drawn at the current display mode when needed, enlarged by its
  scale using the same method the game uses (exact pixel copy, smoothing, or smoothing plus the filter's sharpening), then
  compared with the frame. Drawn templates are cached per display mode.
- **The filter needs no templates of its own**: milestone 0 showed it can be imitated closely enough (section 6.2).
  A display mode that drawn templates do not match makes the affected readers return `None` with the reason
  `unsupported_display_mode`, and the engine's `problem` event says so (6.2, "As built"). The doctor tool does not report it
  yet (work item 2026-12-18-the-doctor-reports-the-display-mode).
- **Built from lossless frames** by a tool (`cargo dev build-templates`) from labelled frames. The game's own
  screenshots are JPEG files with colour stored at half resolution, which damages one- and two-pixel letters, so
  they are **never** used to build templates or in tests (section 14.1).
- **Extensions ship their own templates** inside their own package, in the same format. Referring to built-in templates (digits,
  letters) by name, rather than copying them, is **planned, not built** (milestone 1). Gap: an extension's own templates for text the operating
  system draws are not kept per font set (section 9); only the built-in ones are.
- **The pointer's hand** (`leafpeek/builtin/templates/pointer-hand/`, one picture per form the game draws) is cut from lossless
  recordings by a developers' command (`rust/dev/src/making/pointer_hand.rs`), which finds the hand with no picture to start from (a region closed by black
  holding white and the hand's cream colours, seen at three or more places; item pictures known to look like that are named
  and left out), and with `--check` tells whether another computer's recordings show the same forms. A hand whose inside lies
  within another form's (the game draws a small picture of a computer mouse over its lower right) is cut as a form of its own,
  together with what is drawn over it. Work items
  2026-12-13-the-test-picture-of-the-pointer-s-hand-is-see-through-where-the-real-hand-is-white-check-counts-under-the and
  2026-12-14-find-the-pointer-s-hand-when-the-small-mouse-picture-covers-part-of-it-by-cutting-those-sightings-as-their.
- Templates are kept as small as possible: single characters and small anchors. They are pieces of Nexon's
  artwork, so the repository holds only what is needed to read the screen.

## 11. Fixed game data

- **EXP needed per level** (**planned, not built**, milestone 1): needed for the level-and-EXP group check and for EXP progress across level-ups.
- **Every map**: needed to check map-name readings.
- **Every item**: needed to name items in messages, shops, descriptions and the inventory.

**Items and maps** come complete from OSMS Data Explorer (`osmsdataexplorer.com`), whose data files are published under
CC BY 4.0 (decided 2026-12-06; `docs/game-data.md`). The owner ruled out tables that grow as things are seen: a table
that names only what one person happened to see makes LeafPeek unusable for anyone else.
- `leafpeek/tables/items.json` and `maps.json` hold only facts: IDs, names, categories, streets and regions. They are
  keyed by the game's own IDs, and an item's category comes from the first digit of its ID. An item's record also says when all
  the IDs of its name agree in everything OSMS says of them (2026-12-19), without keeping what OSMS says.
- **What an NPC shop pays for an item is kept too** (`npc_price`, decided by the owner 2026-12-28), from OSMS's `items.json`. It is a fact of the game and no market value, and OSMS stays the one source. An item without a price, or
  marked as not for sale or as a quest's, has none, and nothing is shown for it, never 0. What was checked in the game stands in `docs/game-data.md`.
- `cargo dev tables update`, run by a developer, fetches OSMS's files, checks them against the sha256 OSMS publishes, and
  rewrites the tables. The client build and each file's date are recorded.
- **Item icons** are not a table and do not ship with LeafPeek (decided 2026-12-22). They are the game's artwork, © Nexon, fetched when
  first shown. The rule against tables that grow as things are seen holds: no name, reading or price depends on an icon, and an item
  without one shows its name. `leafpeek/tables/shared-icons.json` ships, and says only which
  shared names have one picture, and which items look alike, so that a slot of the inventory is not called by another item's name (docs/items.md).
- Several IDs can share a name, in one category (two Red Potions) or across categories (Leaf, an Etc item and a cash
  hat). A reading names the item but gives no ID when the name is shared, and is never guessed (6.4). The one exception
  is a description's "(M)" or "(F)", which picks the male or female version by the ID's digit for thousands (0 male,
  1 female), checked on the tables and every gendered description recorded (`docs/game-data.md`).
- **Equipment and scrolls** (2026-12-14, for the Market Analyzer's verdict on scrolled items): `leafpeek/tables/equipment.json`
  holds every piece of equipment's gender, standard stats (named as the game's descriptions name them) and slot count, and
  every equipment scroll's effect, success rate, destroy rate and the equipment kind it is for (its ID without the last two
  digits, less 20300, is the first three digits of the equipment's IDs), from OSMS's same `items.json`. The update refuses
  the whole run, writing no table, on anything it does not expect: a stat or effect key in neither its list of stats nor its
  list of keys known not to be stats, a rate or amount out of bounds, a scroll for a kind with no equipment (but pet
  equipment), two scrolls of one name with different effects. One number written as text in OSMS's file (Ribboned Pig
  Headband's Weapon Def. "26") is read as that number.
- **One run's three tables belong together.** `items.json`, `maps.json` and `equipment.json` are written beside their
  places first and moved in one after another; a file system cannot replace three files at once, so a run stopped between
  two moves would leave tables from two sets of files. Each carries the run's generation id (the sha256 of each OSMS file
  read, `meta.json` included), and every loader of the three refuses them, naming each id, unless all three have the same
  one; running the update again puts it right. `pictures.json` is not made from OSMS and is outside it.
- **How a clean item's stats vary is an assumption, not a table**: a stat whose standard is S > 0 can differ by up to
  min(ceil(S / 10), 5) either way, and one whose standard is 0 never shows on a clean item (the game's long-known drop rule;
  it fits every clean description pinned in the tests). It is used for the range the Market Analyzer and
  `leafpeek price` show as information, and to decide when they give no verdict at all (an item marked (+0) is clean
  within it and unexplained by scrolling beyond it; a stat no scroll can add must lie within it), never for the figure or
  for how a price is judged.
- **Links to an item's or a map's page** go to OSMS's site, by the game's ID (`items.osms_url`, `maps.osms_url`). They need no table. `leafpeek items --find` prints them.

**Nothing comes from NiaDB (meowdb.com)** (the owner's decision, 2026-12-26). LeafPeek holds none of its data, so it needs no permission of theirs. Another site's data
comes from OSMS Data Explorer, or not at all. A link to a page of NiaDB's would be allowed, since a link holds no data, but none is used. `rust/dev/tests/repository/tables.rs` checks what LeafPeek gives out.

**Source of the EXP table** (**planned, not built**: milestone 1):

1. **OSMS Data Explorer.** Its site shows the EXP needed for levels 1 to 119, which it says was read out of the game client (`tabs/formulas-cot2.js` in
   https://github.com/ohmi69/osms_datamine_dashboard, seen 2026-12-26). The eleven levels measured in our own recordings, 22 and 40 to 49, all fit it (section 7.2). The table is
   in the site's code (MIT licence), not among the data files offered under CC BY 4.0, so the credit is agreed with OSMS's owner before the table is copied.
2. **Our own recordings,** as a check of it, and in its place should it not be usable. `leafpeek build-tables` (**planned, not built**, milestone 1) reads labelled recordings:
   every frame that shows both the EXP number and the percentage limits the EXP needed for that level to a narrow range (EXP ÷ percentage, allowing for the
   percentage's rounding). Several frames at one level narrow it further. The table records, for each level, the narrowest range found (often a
   single figure), and which recordings it came from.

At a level the table does not cover, the level-and-EXP group check skips the table check (section 6.6), percentage-only display cannot estimate EXP, and
`exp_progress` across such a level-up is estimated from the percentage (section 8.2), or `None` with the reason `table_missing` when that is not possible.

**Pictures of items** are still learned in play, since the inventory shows pictures, not names (`docs/items.md`). Every equipment scroll of one tier shares one picture; `leafpeek/tables/tier-icons` keeps the four tiers' pictures (the sold ones are computed from them), which name a player-shop or NPC-shop row whose shortened name could be one kind's scroll of any tier (the NPC shop draws the picture 2 pixels lower and 2 to the left of the fingerprint part of an inventory-style cut, its slot from 2, 2, so it cuts its slot there, `shop.TIER_CUT`; a count of 10 or more can cover its last two rows, so under one the other 14 rows tell the tier). `item_gained` events carry the full name, the game's ID (None when the name is shared) and `ids`, every ID with that name.

Tables are stored in `leafpeek/tables/`, each with its source, the date taken, the game version checked
against when it is known, and any credit required. The framework fetches nothing while running but item icons
(section 2). Extensions can ship their own tables the same way.

## 12. Developer interface

**What holds from version 0.4 on** (27 December 2026). LeafPeek is written in Rust and is no Python package any more. So of the three ways below the **plugin** stays, in any language and without the Python kit; an **embedding application** starts
`leafpeek host-process` (`docs/displays.md`), in any language too, until that is taken out (12.5); and **extensions** end, since the readers are part of the program. Nobody is known to have a plugin with the kit, so no new one is made. The Python in
sections 12.2 to 12.8 is the interface of version 0.3, kept for the reasons behind what follows it. Its code is at the tag `last-python`. The plugin protocol, the host's rules and the overlay's are the same in both.

### 12.1 Three ways to build on LeafPeek

| Way | What it is | Language | Can it stop other programs? | Added while running? |
|---|---|---|---|---|
| **Plugin** (12.3) | its own process, started by the host, which it talks to through the plugin protocol | any | no: it is a separate process | it is turned on and off while running; adding one is **planned, not built** (milestone 3) |
| **Embedding application** (12.2) | a program that starts `leafpeek host-process` for each player and hands it pictures, such as a web application; in version 0.3 a Python program that ran engines inside itself | any | each host is a process of its own | — |
| **Extension** (12.6), in version 0.3 alone | adds panels, readers, values and group checks to an engine | Python | yes, if it hangs or crashes Python: it runs in the engine's process. Worker processes are **planned, not built** (milestone 3) | no: **planned, not built** (milestone 3) |

Most tools should be plugins. Embedding is for applications that manage engines themselves, such as a hosted web
service. Extensions are only for teaching the engine to read or work out something new.

### 12.2 Embedding the engine

**What existed in version 0.3** (milestone 2 part 2; the engine is now in `rust/engine/`): `Engine` with `LocalCapture` and `Replay`, `start()`, `stop()`, `on()`, `subscribe()` and
`state.snapshot()`. An event's details are in `event.data`, for example `event.data["new"]["level"]`. `wait()` waits for the end of a recording.
`PushInput` takes pictures as PNG or arrays.

```python
import leafpeek

engine = leafpeek.Engine(frames=leafpeek.LocalCapture())   # or Replay(path), or PushInput()

@engine.on("value_changed:level")                # callback, decorator form
def level(event):
    print(f"Level {event.data['new']['level']} at {event.time}")

sub = engine.subscribe(["value_changed:map", "capture_paused"])   # polling, for programs with windows

engine.start()                                   # runs in the background and returns at once

for event in sub.poll(): ...

exp = engine.state.snapshot().get("exp")         # current values at any time, from any thread; None until it was read
if exp: print(exp.value, exp.read_at, exp.visible)

engine.stop()
```

- **Several engines in one process.** LeafPeek keeps no global state: settings, templates in use, extensions
  and subscriptions all belong to an engine. A web application serving many players runs one engine per game
  window it is sent, in one process or spread over many, as it chooses.
- **Pushing frames.** The application makes `pictures = PushInput()`, gives it to the engine as `frames`, and calls
  `pictures.submit(picture)` with each PNG or array it received in its own way (section 5.5). It can name the computer they come from.
- **Planned, not built** (milestone 4): frame streams (`StreamInput`), plugins that connect to an embedded engine
  (`serve_plugins`), and **engine names**. One application can then serve several engines: a frame stream
  connects to `/engines/<name>/frames` and a plugin to `/engines/<name>/plugins`. The embedding application decides
  which names exist; it may create an engine when a stream for a new name arrives, after its own checks.

### 12.3 Plugins and the plugin protocol

A plugin is a program that the host starts (section 12.5). The **plugin protocol** is JSON messages, one a line, on the
plugin's standard input and output, so plugins can be written in any language. LeafPeek's own plugins use `rust/plugin/src/lib.rs`, which wraps it. In version 0.3 a kit for Python did:

```python
from leafpeek.plugin import Plugin, Row

plugin, visited = Plugin(), []

@plugin.on("value_changed")                     # plugin.yaml says which: `events: ["value_changed:map"]`
def moved(event):
    visited.append(event.data["new"]["map"]["name"])

@plugin.draw                                    # several times a second
def draw(state):
    return [Row(f"{len(visited)} maps, now in {visited[-1]}")] if visited else []

plugin.run()
```

The protocol's messages (`docs/plugins.md`, "In another language", has every field):

- **hello**: the protocol version, LeafPeek's version, and the plugin's data folder and settings;
- **event**: delivered in sequence-number order, under the limits of section 7.6;
- **state**: the current values and where they are read, several times a second;
- **settings**: the plugin's own settings, all of them again after the player changed one;
- **click, input, page**: what the player did on the plugin's panel;
- **goodbye**: the plugin has 2 seconds to save and end;
- **draw** (plugin to host): everything the plugin shows now.

**Planned, not built** (milestone 3): the same protocol over a WebSocket, for plugins on other computers, with a token when
one is required, subscribing while connected, and **resume**, reconnecting from a sequence number (section 7.6).

The protocol offers nothing that acts on the game or on the engine's analysis. A plugin can only listen and ask. Which panels are read for it stands in its `plugin.yaml` and not in a message (`reads`, section 12.5),
so that the host knows it before the plugin's program runs.

### 12.4 Using helpers

Helpers run in the engine (section 8). The host turns on every built-in one, so a plugin only names their events in its
`plugin.yaml`. The helper of the gain messages tells nothing while no plugin that is on needs them; one that names its events does (section 12.5). A program that embeds an engine asks for them: `Engine(helpers=["exp_progress", "deaths"])`.

```python
from leafpeek.helpers import RateTracker       # rates are worked out in the plugin itself
from leafpeek.plugin import Plugin, Row

plugin, per_hour = Plugin(), RateTracker(window_minutes=10)

@plugin.on("exp_progress")
def progress(event):
    per_hour.add(event.time, max(event.data["amount"] or 0, 0))   # None when it cannot be worked out (8.2)

@plugin.draw
def draw(state):
    rate = per_hour.per_hour(state.time)       # None when there is too little to work it out from
    return [Row("EXP per hour: " + ("…" if rate is None else f"{rate:,.0f}"))]

plugin.run()
```

A helper **stays on until the engine stops**, even if every plugin is turned off, so its totals are never reset by that.
Turning one on part-way through a stint is **planned, not built** (no work item yet): it starts from the current state, as if
the stint had just begun (its first values are `first`), and its totals say from when they count.

### 12.5 The host

**What exists now** (`leafpeek run`, `rust/host/`, `docs/plugins.md`): the host runs the engine and the plugins, and any number of displays show them (`docs/displays.md`); `leafpeek run` shows them on a web page on the player's computer, and adds an overlay only with `--overlay` (decided 2026-12-16: the owner asked for the overlay to be opt-in, and the page fits the web-first direction below). The host starts the plugins in its plugin folders. Each is a folder with a
`plugin.yaml`, and exchanges the plugin protocol's messages with the host as lines of JSON on its standard input and output, which needs no open port and no token. The WebSocket of 12.3, for plugins on other computers,
installing, separate environments and frames for plugins come later.
**A plugin can also be one file in JavaScript** (since 2026-12-30; docs/plugins.md, "With the kit"). A player loads it on a web page that offers it, where the browser shuts it in (docs/browser-reader.md, "Plugins from files"). Its manifest stands in the comment at its head. The core checks it more
strictly than a `plugin.yaml`, and the kit's function for tests refuses the same in the same words. `leafpeek run`, on a developer's computer, starts the file with Node and a program of the kit, which lies in the repository, so only a LeafPeek built there can.
LeafPeek's start does not wait until Node has said its version: the plugin is on meanwhile, its events wait for it, and it starts, or is turned off with the reason, at the first step after that. The
file is not shut in there: it is the developer's own code.
A `plugin.yaml` that still asks for a stint event by its old name (`session_` in place of `stint_`), and a program
embedding the engine that subscribes to one, get a warning in the core's log naming the new kind, and a Python plugin
whose `plugin.on` names one gets the same warning in its own log (decided 2026-12-10; the warnings are removed at the
1.0 freeze, milestone 5).
**Settings** exist (2026-12-08): the core and each plugin declare theirs (the core in `leafpeek/host/settings.yaml`, a plugin
under `settings:` in its `plugin.yaml`, each with a type, default and description), and the host keeps one file for each, with the
defaults when first made and a comment above each setting: `settings/core.yaml` and `settings/plugins/<name>.yaml` in the LeafPeek
folder for `leafpeek run`, or in the player's folder for a host on a server, where settings marked `local` are left out. The host
checks every value, notices a player's change to a file within about 3 seconds, passes a plugin its settings, and takes a display's
`setting` message (`docs/displays.md`); a damaged file or a value it cannot use is reported and never stops it. **A file that another program holds open is not
a damaged one** (2026-12-25, `rust/host/src/held.rs`): Windows refuses it for a moment, so it is tried for a second, and never moved or written over while what it holds is
unknown. A display's change waits in memory for it, as after any write that fails, a plugin stays off at the start, and `leafpeek run` does not start without the core's file: the usual data folder in
place of the chosen one would split the player's records without a word. Whether the player may not read a file at all, Windows is asked after the last try. A file missing a
setting, such as one a newer LeafPeek added, is saved again at start with valid values for all of them, so a value it cannot use
is reset to its default then. Every plugin has
`started` (whether it starts with LeafPeek, written when the player turns it on or off, and once by LeafPeek itself for the Debugger, below). The core's settings include
`pictures_per_second` (section 5.5; `auto` in the file until the player chooses), `record_moments` and `debug_pictures`, which say whether `leafpeek run` saves
recordings and debug pictures by itself, and `font_set`, which chooses the letters for the text the operating system draws
(section 9). The core's `data_folder` setting can put the data folder (what is collected) somewhere
other than the LeafPeek folder (`LEAFPEEK_DATA` or `~/LeafPeekData`), which keeps the settings, `overlay.json` and the player's own
plugins. The settings window on the overlay (12.8) opens them: its Configure opens the owner's settings file in a text editor.
The plugins that come with LeafPeek are the Debugger, the Progression Tracker, the Market Analyzer and Party Quester. The Market Analyzer is written in Rust (`rust/market/`), and since 1 January 2027
the other three in TypeScript alone (`plugins/`).

**One LeafPeek for each data folder.** Two would write into the same sessions and records. So LeafPeek holds the file `running.lock` in the folder while it runs, and a second one with the same folder says so and ends.

- **Where the folder cannot be locked,** as on some disks of a network, nobody can tell whether another LeafPeek uses the folder. Since 2026-12-29 LeafPeek says that at its start, and the plugins that keep records in the folder, the Market Analyzer and the Progression Tracker, stay off and say why. All else runs.
  - **Their settings stay as they are,** so they run again once the folder is on another disk. Turned on by hand they stay off too, and one that the player has turned off says nothing.
  - **Which plugins these are** is a list (`KEEP_DATA` in `rust/leafpeek/src/own_plugins.rs`), and a test holds it against what the plugins' code uses. Other people's plugins still start, since nothing says yet what they do with their folder.
  - **A system that has no locks left for the moment gives the same error** as such a disk. So the words blame no disk, and say that a new start tries again.
  - **Only where the system says that there are no locks.** Where the file cannot be held for another reason, such as a folder that may not be written, LeafPeek starts as before, and what cannot be written is told on its own.

Work item `2026-12-29-leafpeek-s-own-plugins-are-written-with-the-same-kit-that-other-developers-get-apart-from-the-core-and-not`, step 5c.

**The Debugger is off until the player turns it on** (asked by the owner, 2026-12-24): most players do not need it, and it uses everything that is read. Its `plugin.yaml` says `on: false`.

- **What is read** is told without it: by the Overview, and by the line under the overlay's dock (section 6.4).
- **A settings file from before turns it off once** (decided by the owner, 2026-12-24), also where the player had chosen it: LeafPeek wrote `started: true` into it at the first start, so the value does not tell the two apart.
  - **How such a file is known:** LeafPeek writes each setting's default into the comment above it, and an old file still says `default: true` there. At the start that comment gets the new default, and `started` becomes `false`.
    Every other line stays. From then on the file is like a new one, so whoever turns the Debugger on keeps it on, by a button or in the file.
  - **In a browser** it is the same, since the reader keeps the files themselves there.
  - **A file without that comment,** because somebody took it out, stays as it is: nothing in it says how old it is.
  - **Saved out of an editor that still held the old file** while LeafPeek runs, the file gets the new comment, and `started` counts as the player's word. So where the first writing failed, since another program held the
    file, and the player then changes something else in the old file by hand, the Debugger comes on and stays on until they turn it off.
  - **No other plugin** is looked at (`TURNED_OFF_ONCE` in `rust/host/src/settings/mod.rs`).
- **Development mode changes nothing about it.** To have it on there alone, without writing the player's settings, a plugin would need a second kind of default. A developer turns it on once.

Work item `2026-12-24-leafpeek-reads-only-what-a-running-plugin-or-an-open-page-needs-and-the-debugger-is-off-until-the-player`, part 1.

**Only what somebody needs is read** (asked by the owner, decided 2026-12-24). The status bar, the minimap and the window "Change Channel" are always read. The gain messages, NPC shops, players' shops, the inventory and item descriptions are read only while
a plugin that is on needs them.

- **A plugin says it in its `plugin.yaml`,** in the line `reads` (docs/plugins.md, "What your plugin reads"). An event brings the panels that it is told from, so that nobody can ask for an event that never comes.
- **One that does not say gets everything,** and so does one with a slip in the line. The other choice, to give it nothing, would have broken every plugin from before without a word. The log and the page name such a plugin.
- **So does a program that makes a `Host`** and does not say what it needs, since it can take any value from `host.engine`. LeafPeek's own programs say `reads=()`.
- **It goes by which plugins are on,** a crashed one that waits to be started again included. Who looks at the page does not count: it shows the status bar, the map and what the plugins draw.
- **A change holds from the next picture on.** The host tells the engine after it has handled what the player clicked. The panels are still looked for (6.3), and values from before are forgotten (7.3).
- **The page says it:** "not read, since no plugin that is on needs it", in place of saying that the panel is not in the picture. The log has a line for each change.
- **With the plugins as they are at first nothing changes,** since the Progression Tracker and the Market Analyzer together need all five.
- **A plugin gets only what it names itself** (decided 2026-12-29, work item `2026-12-29-leafpeek-s-own-plugins-are-written-with-the-same-kit-that-other-developers-get-apart-from-the-core-and-not`): until then every plugin was sent whatever was read
  for any of them, so one that asked for nothing learned the sellers' names while the Market Analyzer was on. Now the core leaves out of each state, and of what a plugin is shown between two looks, the values and unread parts of
  the panels that `reads` does not name (`rust/host/src/plugins/portion.rs`). LeafPeek's own plugins are treated alike.
  - **An event brings its panels to be read, and not to the plugin.** No event tells the value of a panel itself, but for those that every plugin gets; a test holds that.
    Some do tell something of the player's own: `item_gained`, `item_not_in_table` and `new_item` name an item, and `mesos_gained` says how many. A plugin gets those that its `events` name, whatever its `reads` says.
  - **The places of the panels stay for every plugin.** They say that a window is open and nothing of what stands in it. The Progression Tracker goes by the place of a player's shop, since what is bought there must not count as gained.
  - **A value or a reader that is in no list is given to nobody** but a plugin that does not say what it reads, and not to one that names every panel, so one that is new and forgotten is missed at once and never passed on by mistake.
  - **The line of a state is made once for each different portion,** when the first plugin with it needs it. With LeafPeek's four plugins these are the Debugger's own message and three states.
- **One thing is lost:** turning the pages of one player's shop is no sign for the Progression Tracker that the player is there. Until 2026-12-29 it was one while the Market Analyzer was on, by chance. Since 2027-01-02 neither this nor the mouse on another item is one: the Tracker's time goes by signs of fighting alone.

Work item `2026-12-24-leafpeek-reads-only-what-a-running-plugin-or-an-open-page-needs-and-the-debugger-is-off-until-the-player`, part 2.

**The overlay keeps its own settings** (asked by the owner, decided 2026-12-23). What the player chooses about the overlay is kept in `overlay.json` alone, which only
the overlay reads and writes: which plugins it shows, the text size, the Capture delay, and which groups of a plugin's drawings are hidden.

- **Before,** hiding a plugin and the text size were settings of the plugins and the core, so the overlay changed their files and the web page listed them.
- **Groups.** A plugin declares groups of its drawings, draws all of them always, and is not told what a display hides (docs/plugins.md, "Groups of drawings").
  Another display may show what one hides, and a plugin's web page and records are the same whatever the overlay shows.
- **Labels that share their room** need more than one group each: the Market Analyzer works out its labels for each of the 16 combinations of its
  four groups, so that the ones left look as they did when it was told. With 6 rows this takes about 1 ms.
- **The text size is the exception:** the plugins must be told, since they place their labels by it. The overlay says it to the host, which only remembers it.
  With two overlays on one host, the labels on the game follow the size said last. One that goes says so, and the one that stays then says its own.
- **A display must know `when`.** One that ignores it draws the Market Analyzer's alternatives on top of each other. The view has no second field for such
  displays, since LeafPeek is not released and every display in the repository changed together (decided 2026-12-23; docs/displays.md).
- **`font_set` stays the core's,** since it says how the game is read.

Work item 2026-12-23-the-overlay-keeps-its-own-settings.

**A plugin's panel is UI parts** (decided 2026-12-15, plugin-architecture item). A plugin describes its panel with the UI
parts of the overlay redesign (`docs/work/2026-12-15-redesign-the-overlay-drawn-on-top-of-the-game-from-scratch/spec/foundation.md`
section 6: rows, pairs, stats, tables, charts, inputs and the rest, each with a
tone), and the web app and the overlay draw them. No plugin ships HTML, CSS or browser code. This reverses the approval of
2026-12-08 of the Market Analyzer's own page: plugin pages (`web/index.html`, `Host.page()`) are removed by part B of that
item. The Market Analyzer brings no page of its own any more (2026-12-22). Displays ignore keys they do not know, and draw a part of an unknown
type as one line saying a newer LeafPeek is needed, since a display may be older or newer than its host.

**A plugin can send parts for web pages alone** (`web_panel`, decided 2026-12-22, the Market Analyzer's page item). The overlay draws a plugin's
`panel` as a small card, so a page's tables and headings could not go there. `web_panel` is a second list of parts in the same drawing, and
a plugin's web page draws it in place of `panel`.

- **One set of rules:** the host checks both in the same way, counts them together against one drawing's limits, hides known folders in the
  texts of both and finds the icons of both.
- **Turned down:** a "web only" mark on each part (a new field on ten parts, and rules for parts inside parts), and folded sections in the
  panel (their titles would still fill the card, and the page would start folded).
- **The Market Analyzer's page** (`rust/market/src/page.rs`) is made of them. A row opens its item under itself, since the
  grid cannot place a table beside another. Its sections always stand in the same places, "Under the mouse" and "Shop open now" too while no shop is open, so that
  nothing jumps under the player's mouse. In the player's own shop no deal is marked: good and bad are the buyer's view.
- **Its page is built in the drawing's own step, and reads only what a write changed** (decided 2026-12-24). A drawing waits for it, so it may not grow with the records.
  The store keeps in memory what the page and the panel ask of all visits (`names.rs`): the older visits summed up by item, and the newest 100 each by itself, since a visit is written
  again and again. SQLite's `pragma data_version` tells of other programs' writes, after which all are read again. Everything else is found by an index, and what counts by days
  reads only those days' visits. After a year of 100 visits a day a write costs 22 to 30 ms, where it was a second. Building it in the background was turned down: the
  browser's reader has no threads, and building was never what grew. Work item `2026-12-23-market-analyzer-the-overlay-waits-while-the-web-page-is-built-longer-with-every-record`.

**A plugin gives its own card on the Overview** (`overview`, decided 2026-12-24). The Overview is looked at for a second, beside the game. Its cards were made from the start of the overlay's panel, so
the Progression Tracker's had one of its four numbers and the Market Analyzer's none of the open shop's items. `overview` is a third list of parts in the same drawing. Work item `2026-12-24-the-web-page-s-overview-shows-each-plugin-s-key-facts-the-deals-in-the-open-shop-and-exp-and-mesos-gained`.

- **Turned down:** more of the panel on the card (the tracker's numbers would be lines of text among others, and the panel has no deal); one section taken out of `web_panel` (the page would have to know that plugin's sections, which
  have notes and rows that open); the deals in the panel (the overlay would grow, where the percent stands beside each row already); a mark on parts of `web_panel` (the card needs other columns and words than any part of the page has).
- **The page's order:** the cards that plugins give, "Status bar" and "What is read", the other plugins that are on, and last those turned off. With the core's cards first, the tracker's figures ended at 1,085 pixels in a window of
  1,000 × 800, out of sight. The player sees level, HP and MP in the game itself.
- **A card keeps its place as long as its plugin is on,** since a crash takes its drawing away for a moment, and one that is turned on again has none yet. The page remembers which plugins have given a card. The Debugger gives none, so it never pushes the deals down.
- **Nothing moves:** a card has room for its fullest usual state, 288 pixels, also after a crash of its plugin, and a table's columns there have fixed widths. Under 1,200 pixels each of these cards takes the whole width, since a figure of seven digits did not fit half of it.
- **After an error in `draw` the card shows that error alone.** It is made from what the drawing kept, so it would show old figures as if they were current.
- **An id may be on the card and elsewhere,** if it does the same there: Pause is on the overlay's panel and on the card.
- **The Market Analyzer's card has all rows in sight, in the shop's order,** and not the deals alone: those would need an order and a sentence about the rest, and would hide that a row waits for a hover.
  It has no market value, since four columns do not fit half a page.
- **It marks fewer rows than the plugin's page.** There a chip is paler from half the threshold on. On the card only a percent that reaches the threshold has one, as the overlay counts its deals, so what is coloured is a deal.
- **The page gives up room for the card.** A drawing's limits hold all its lists, and the host refuses a drawing beyond them whole.
- **The tracker's card has the pace of the last 10 minutes large,** as the overlay shows it under that name, and the session's average below it, since "EXP per fighting hour" can mean either.

**A table's cell can name an item** (`item`, decided 2026-12-22), so that a display can show its icon beside the text. It is an ID or a name and
never a file or an address, so a plugin cannot make LeafPeek load anything. The host turns it into the ID whose icon shows it, or leaves it out
when no picture is certain, so no display guesses or holds a table of names.

- **Who fetches:** `ItemIcons` (`rust/server/src/item_icons.rs`), under section 2's one exception. `leafpeek run` and `leafpeek browser-app` make one
  and give it to their `Host`. `leafpeek host-process` has none, since it may have no network: names show alone there.
- **Only what is shown:** a display sends the IDs it shows and has no icon for (the message `icons`), and the view's `icons` says which are ready.
  Asking the page's server for a picture starts no download, since any web site open in the player's browser could ask.
- **On the web page** every row of a column with items keeps a place of 36 pixels while icons are on, so nothing moves when one arrives. The page sends each
  missing ID at most once a minute, and at once after a lost connection or once icons are turned on again, since the host may have forgotten. A folded section asks for nothing.
- **On the overlay** the place is 20 interface pixels, growing with the text size, and a row with one is that high. It asks only for icons of rows it draws: not
  for what is behind a card's "more", or in a folded or hidden card. It takes the pixels from memory. The overlay for a page in the browser
  gets no pictures and shows names alone.
- **Nothing waits for it.** Views and requests look only in memory. Reading the folder and downloading have threads of their own, no lock is held
  meanwhile, and LeafPeek does not wait for them when it ends.
- **A stranger's file** is checked before OpenCV sees it: size, check sums, form, and how much it unpacks to. Only a picture that LeafPeek has
  written again itself is kept (`<data folder>/item-icons`) or given out.
- **A download ends within 10 seconds,** whatever the other side does: no wait on the connection is longer than what is left. Looking up the site's name
  cannot be ended, so each download has a thread of its own, which is left alone then while the others go on.
- **After a failure** every download pauses, for 1 minute, doubling to 1 hour, and then one is tried alone.
- **The setting `item_icons`,** on at first, exists only on a host with `ItemIcons`. Off, `icons` is `null`, nothing is asked for, and kept icons are
  not shown.

**The status bar's values are the core's** (decided 2026-12-18). The view holds the level, EXP, HP, MP, name and job (`values`,
`docs/displays.md`), each with an age unless it is current (section 7.3), and the web page's Overview shows them in a card of its
own, with "What is read" beside it. That card stood first until 2026-12-24, and now stands after the cards that plugins give themselves ("A plugin gives its own card", above). They are not in the Debugger's panel, for two reasons: the Debugger is off until the player turns it on, and a
panel is also drawn on the game, where they would repeat the game's own text and push out other lines. A computer named with
`--network` sees them too, the character's name included, since it can already do everything else on the page.

**UI parts in the protocol** (decided 2026-12-15, the overlay redesign's part 3). The `draw` message's `panel` holds UI
parts and its shapes are `outline`, `label` and `line`, each naming a tone, not a colour (`docs/plugins.md`, "UI parts",
has every field). A tone on a whole part (pairs, a section, a table, a chart, an input) is shown once, on its heading or first label,
by the tone's mark, or by a small word for `info` and `remembered`, which have none, and in its colour (decided 2026-12-22). A tone
named inside the part wins over the part's own. The host converts the forms from before (rows without a type, `box`, `text`, coloured `line`) so the view
holds only the new ones, turning LeafPeek's own colours into tones and keeping any other; converted rows and labels carry
`mark: "none"`, so an old plugin looks as before apart from colour. Inside a drawing the host is strict: it refuses a
drawing it cannot check whole, keeps the last good one, and puts the reason in the plugin's `problem` by place and with
LeafPeek's version ("panel 2, table, row 14, cell 3: a price below 0 (LeafPeek 0.2.0)"), never quoting the plugin's text,
which may have been read from the game. Displays read leniently instead (`leafpeek.host.ui_parts.read`), and the shared
cases in `tests/ui_parts/` hold both sides to one reading. Long tables are paged by the plugin (a `page` message asks for
another page), so the view holds only what is shown; an `input` message carries what a player typed; `hello` tells a
plugin LeafPeek's version. The limits were measured so a drawing at all of them stays under the 1 MB message limit.
What a plugin can draw is written in one place (decided 2026-12-29), `rust/types/src/ui/elements.json`: the elements, their fields, words and limits, with
the version since which each exists. `cargo dev elements` writes from it what the check, the plugin kit's types, the web library and `docs/plugins.md` need.
Rules between fields stay code, since a table that could say them would be a language of its own.

The same file says what the overlay takes of a whole view, and `rust/types/src/ui/check/view.rs` checks a view by it. The overlay does not use that check yet.
While the plugins' answer books are compared, every drawing in them goes through it as well, so a check that refuses what LeafPeek's plugins draw is found at once.

**Reading a plugin's output** (decided 2026-12-16, after the combined review of UI parts and the overlay canvases). The host
reads each line a plugin writes as it arrives, with no pause after it, and checks drawings on a thread of its own. A `draw`
waits in a box of one place, and a newer one replaces it unchecked, so a plugin's newest drawing never waits behind older
ones; a `collect` is always handled, in order, and a line that is too long or not readable is refused at once. The work
stays bounded by the host's steps instead of by sleeping: between two steps a run reads at most 1,000 lines, and stops once it has
read 1 MB (one whole line may take it to just under 2 MB; the rest of a line that is too long is read to its end and
dropped, and that reading counts in both the bytes and the time), and checks at most two drawings (a click's step brings two), and a step renews those limits only if the run's reading and
checking since the last renewal took at most a fifth of the time since then, on the host's own clock. That keeps a plugin
that writes without end to about a fifth of a core, as the pause did, however fast the host steps and however slow the
machine. The pause it replaces (four times as long as each line took, at least 20 ms) also held back plugins that were not
flooding at all, so replies piled up in the pipe behind stale ones.

**Party Quester counts only what is surely the item** (2026-12-26). In the stages of two party quests it shows how many of the stage's items the player holds. All three items look exactly like others, so their picture gives no name (docs/items.md).

- **The player points at the item once.** The description names the slot, and its place counts from then on. An item that only looks the same is never added; the card asks to point at it too.
- **A number is never shown without its age,** except while it reads. A wrong number is worse than none, so the plugin asks again whenever two such items may have changed places: after a sorting, when both changed, and when the tab comes back into sight
  with another one that looks the same, also when the hand hid that one at first.
- **A number counts only when it was read after the mouse named the item,** and a new one only from a picture in which every place that can be the item reads and the mouse hides no slot. Until then the card keeps the number from before with its age, since the change can be half of a swap.
  A slot that never reads though nothing hides it is not waited for. The first number of a place counts as a change, so whoever opened the tab with the mouse on the item and a look-alike hidden points once more.
- **Places count in one part of a tab that scrolls,** or a stack would count twice after scrolling by a row.
- **0 is read** only with the whole tab in sight and every item in it known. Else the player presses "I have none".
- **Five wrong numbers stay possible,** as the work item's spec explains: a look-alike that was never in sight comes to lie at the item's place while the window is closed; or the two change places while both have the same number, or there and back before the number read at the item's new place,
  or the item is dragged on from a slot that has not read since the tab was opened, or the look-alike does not read though the mouse does not hide it.
- **The party's numbers come from outside** (2026-12-26). A page hands them over ("What a page hands a plugin", 12.5), and the plugin draws a table and a total (`party.ts`). It takes nothing in them for granted and raises for nothing, since an error would stand in its log with names in it.
  It lets the numbers grow old by itself and drops them at the party's end, so that a page that has gone quiet leaves nothing current behind. The total stands alone only when every number is at most 60 seconds old and certain.
  `leafpeek run` sends nothing, and its page says where the party's counts are.
- **On the game each item has a table of its own,** and a name is cut after 12 letters, also in the total: with two columns of numbers the overlay would cut the numbers.
- **On the game the party stands above what the player is asked to do** (2026-12-26). A card shows 14 lines. In Kerning City the two tables, the total and a note of the page can take all of them, so with the player's own part first the total could stand behind "N more". That dust can count twice is said on the card where there is one table.
- **One picture without the inventory counts as closing it** (kept on 2026-12-26). A short wait would treat a real closing as none, and then a look-alike that took the item's place would be counted.
- **The places and what ends them** are `plugins/party_quester/stacks.ts`, which knows no card and no map. `data` hands the numbers on with their age, whether they were read or typed, and whether there can be more.
- **From a browser** the mouse names such an item too (`Pointing` in `rust/engine/src/learning.rs`), after two new pictures in a row.

Work item `2026-12-26-party-quester-the-player-s-own-count`.

**The Progression Tracker counts items from the messages and from the inventory** (decided by the owner, 2026-12-24). The messages miss many gains, most of all in a party; the bag misses none but does not say how
they came. While the inventory is closed each message counts at once. A tab in sight sets its items right, up or down.

- **The rule** is `plugins/progression_tracker/bag/index.ts`, one `Bag` for each of equip, use and etc. It knows no clock, no panel and no file. Each look at a tab is compared with the first one. For what is only
  collected the rise in the bag is the count. In the use tab the larger of the messages and the rise was gained, and what is missing then was used or is gone.
- **What was thrown down and picked up again** is no gain: a message within 3 minutes after as many were seen to go, whatever came between. In etc and equip the whole tab has the last word: what was told beyond its rise was
  only picked up. In the use tab arrows, throwing stars and potions go several at a time and arrows drop by the bundle.
  So there only a stack counts of which more left between two pictures than anybody uses in that time (10 a second), and only a message of as many. Else what was told is always a gain.
- **A look** needs each of the 30 places read alike in two pictures in a row. `looks.ts` gives it each new picture once.
- **A tab of more than 30 places** is compared as a whole when its top and its end were read within 10 seconds and fit in just one way, with 3 different names in common. How far down the end lies is then kept for the session.
  The two are not joined when something was moved or landed between their readings. Else each part is compared with itself alone, and can only raise a count. What the parts had found before the tab was first whole stays counted.
- **What ends the comparing:** a shop, the Pause button, a restart and another character. What was found stays.
- **After End** the bag still counts for up to a minute, and events no longer do. A hand that rests over a tab does not keep it from being seen then: what it covers is taken as it lay in the look before, unless something
  may have been moved since. The things under it are left alone, and beside an empty place under it a look only raises counts.
- **A shortened name** that fits several items of the game counts with the one thing in the bag that it fits. Where it fits several, only what the bag does not show stays under it.
- **What is kept** is each item's count, tab, what was used and what the messages told (`tab`, `used`, `by_messages`); no look is. Each name is there once.
- **A long session takes no longer than a short one.** The messages of each name have running sums, what went is forgotten once its message can no longer come, and what was found before a shop is added up once.
- **Who is not asked for the inventory:** a player who clicked `Not now` and showed no tab, for the rest of that session; and anybody whose LeafPeek runs inside a web page, at the interface's normal size, where none is read.
  `leafpeek browser-app` asks there although it reads none either: no plugin is told where the pictures come from, and `Not now` is beside the line.
- **Where the rule cannot know, it takes the lower number, `at least` and no mark** (decided 2026-12-24, after a second review found five ways to count too high). So a rise that nobody told of is no gain when a thing without
  a name left its place, when some of the item had left a place of a larger tab, and for equipment while the tab stays in sight or when another piece went. A piece taken off while the tab was closed does count: nothing tells it from a drop.
- **`checked in your bag`** stands only beside a difference between two looks at the whole etc tab, the first within 60 seconds of Start and before any message, where everything had a name all the time since Start, and with no message of several.
  What came out of the storage or from a trade is in that difference too.

Tried on 400 made-up grinds of ten minutes a case with 30% of the messages missed, for things that are only collected (the program in the item's `plan/model/` prints them all):

| Case | Right | Too high | Too low | Share of the truth |
|---|---|---|---|---|
| Messages alone, as before | 0% | 0% | 100% | 70% |
| 30 places; also with 60% missed | 100% | 0% | 0% | 100% |
| 40 places | 99% | 0% | 1% | 100% |
| Hand and descriptions in the way | 74% | 0% | 26% | 97% |
| The same, with stacks moved, 40 places | 45% | 0% | 55% | 89% |
| A shop, bag shown before and after | 65% | 0% | 35% | 99% |
| Thrown down and picked up again | 99% | 0.6% | 0% | 101% |
| Handed in or thrown away | 30% | 0% | 70% | 81% |
| Everything at once, 40 places | 2% | 0.1% | 98% | 81% |

In the use tab gained is the messages' 70% in every case, for an archer too, and never below what was told but for what was picked up again.

Work item 2026-12-24-progression-tracker-the-player-shows-their-inventory-at-the-start-of-a-grind-so-that-the-drops-are-counted.

**The Market Analyzer's verdict on scrolled equipment** (decided 2026-12-14). While the mouse is on a scrolled piece of
equipment in another player's shop and its description is read whole, the plugin draws to the right of the description (the owner, 2026-12-22; below it where the worn item's box stands there or the picture ends) what it would
cost on average to buy a clean one of standard stats and scroll it to at least the same stats, starting again with a clean
one whenever that can no longer happen (an exact solver, `scrolling.rs`), the clean price used, the asking price and how far
it is from that cost; the panel says the same in words, with a range for how a clean item's stats vary (an assumption,
section 11). A price far above the cost is a bad deal; one below it is never called a good deal, since every known error in
the cost raises it. Every price is the Market Analyzer's own from its scans over the look-back: a scroll's listed value, since one buys from what is for sale ("Two market values", below), and
for the clean item the lower quartile of the shops' newest listings, since shop rows do not show stats and listings of one
name mix clean and scrolled items. A missing price gives no figure and is named. A name that several of the game's items share
(18 names of equipment: Blue Moon is a top and an earring, Dark Shadow has a male and a female version, Lollipop is also a Cash
Shop item) gives no figure either, and the reason is said, since a shop row does not say which of them it is and the clean price
could be another item's (decided 2026-12-19; `items.several`, which counts game IDs). The percent beside a shop row is left out
less often: only for a name the tables show to be of different items, in two categories or sub-categories (12 names that are not
equipment alone: Leaf is an Etc item and a hat), or a scroll whose IDs differ in effect (none today). A name that the tables do
not show to be of different items, such as the two Lemons, keeps it, since a buyer sees the same thing in every shop. The web page shows
the prices of every shared name, and says that they can be of different items unless the tables show one item (decided 2026-12-19;
`equipment.shared`): ten Lesser scrolls, and 14 names whose IDs agree in every field of OSMS's files, such as the two Red Potions
(`docs/game-data.md`, "Names whose IDs agree"). The description is paired with the shop
row under the mouse at both points the mouse can be on (with and without a line naming the item's maker above the name,
which the reader does not read), and a price is given only when they agree; a box at the picture's edge, or beside the worn
item's box there, a point near a row
boundary beside a row of the same name or an unread one, a sold row of the name, and a remembered row unless the scroll bar
was read and unchanged in both pictures, all give none. Prices are kept a minute at most. `leafpeek price NAME --stats
STAT+N ...` gives the same verdict by hand; it reads the Market Analyzer's database read-only, only in SQLite's rollback mode
(a read-only connection to a database in WAL mode makes files), and changes nothing in its folder. Work item
2026-12-14-market-analyzer-prices-a-scrolled-item-against-the-cost-of-scrolling-a-clean-one-in-the-overlay-and-as-a.

**Empty places and rows taken out in the player's own shop** (decided 2026-12-19). The own shop is cut into parts when the top of its list changes, and a change in place is compared, so its sales are
recorded while it is open. When the whole list is in sight, the places after its last row are known to be empty, while a covered one is only not known: so a cover over empty places changes nothing,
and a row put in at the end joins the visit. A row taken out moves the rows below it up. With those covered, that can look like a sale, so a change that a row taken out explains as well is never
counted as one, in a list of any length (`visits.rows_moved_up`). Some sales are missed for it, when a stack falls to exactly what the one below it shows. The last places in view may have been filled from below
the view: where the item has several rows at that price, a change there is not counted either, so a real sale in the sixth place is then missed.

**One row of the player's own shop is one row, whatever counts were seen of it** (decided 2026-12-19). A part of the own shop's visit used to know a row by all it shows, its count too, so a count that fell while
the scroll bar was not read became a second row; a later sale was then counted too high, or, far more often, not at all. Now stock is believed only to fall (`visits.Stack`): a count no higher than a row's newest one
is that row, and the part lists it at its first count, which the next part is compared with. Rows seen together in one picture stay separate, and a higher count seen again after a lower one shows that there are
two. A second stack with fewer left that was never in one picture with the first is therefore listed only once the first is seen again. Where the belief is wrong, because the player added to a stack, a row can
be listed twice and a sale missed, but none is counted too many: a part counts no sale of an item of which it holds more rows than any one picture showed (`visits.Rows`). Other players' shops are recorded as
before. Counting sales by the place that changed was tried and made up more sales among equal stacks. Work item
`2026-12-19-market-analyzer-a-part-of-the-own-shop-that-holds-two-counts-of-one-row-makes-a-later-sale-too-high`.

**A picture in which a changed row of the own shop is covered says nothing about it** (decided 2026-12-25). A change at the top of the list needs two readings. Since the scroll bar reads through a description, a picture with the
changed row under the box counts as one of the top too, and used to drop the change. Now what was last read at a place waits until that place is read again, also while two pictures confirm other rows. Each reading keeps its own time, so a sale is not dated by another row's misreading. Where the covered rows leave open whether the list moved up or a row changed,
the change waits for them too. Work item `2026-12-25-player-shops-read-the-scroll-bar-through-an-item-description-that-lies-over-it`.

**The player's own shop is recorded from its opening on** (decided 2026-12-26). The button "Open Store" (`own_open`, section 6.5) says whether the shop is open. Before, putting up fewer of an item than the last
shop had left was recorded as a sale. Now a shop being stocked has no record, and its record begins with the opening. That empties every row read before it, since a count can be old when its row was covered or on
the other page while it was changed. The first part after the opening counts no sale against the last shop, and is stored at once and as finished, so that a crash does not bring the comparison with the last shop back.
One grey reading opens the shop, since the two looks share no pixel that is compared. Orange in a recorded shop is always another shop, whatever came before, and is asked for twice, since it cuts a record. The record before keeps its rows, sales and times; only its `slots` can show the new shop's rows, those read before orange was read twice, as before this change.
**That a shop is being stocked is stored**, as its seller and world in a table of its own, `stocked`, until the first record since its opening is written. The next visit of such a shop counts as its opening, however long after, also when LeafPeek was
started again: else the first record would be compared with the last shop. It is no visit, so no list, count or price knows it. An older LeafPeek leaves the table alone; if it records the shop meanwhile, one later record counts no sales. Storing the stocking as
a visit was turned down, since each list and count would have had to leave it out, in an older LeafPeek too.
While the button does not read, the pictures give no rows for up to a minute, since the shop can be another one by then. After that the shop is recorded all the same, or a covered button would leave a whole evening out.
**The whole list is followed while the shop is stocked** (`stocking.Listed`). A new row goes to the list's end, and one taken back moves those after it up, so a row that still stands where it stood on a later page says that the pages before are as they were. While all rows are known with their counts, the first part
lists the shop as it is, all pages, and counts itself what is seen to be sold; the next part is compared with what was left. Where the list is not known, after 2 seconds out of sight or a restart while stocking, a row seen for the first time would pass for one sold from. So for each item of which not every row was surely read, the
part lists one more row with 0 in the column `rows`: the player's last price knows it, it is for sale nowhere, and `compare` counts no sale of the item. What is sold of such an item in sight, from a row whose page stays as it is, counts all the same (`Watched`). Counting the rows that were
seen while stocking was tried first; a page in doubt, a gap or a restart made that number too small. Then a page was in doubt whenever a second stack of an item was put up on a later page: no false sale, but nearly half of the true sales were missed in a shop whose last page stayed in sight, and all of them with such stacks.
**Two LeafPeeks on one database count a sale since the opening once** (changed 2026-12-26). Each keeps its own records of the shop. Each record since an opening that was seen has a row in the table `counted`: when the shop opened, and all that had sold since
then as this record knows it, also what it leaves out of its own sales. A record stores only what the others do not have yet, so together they have what the one that knows most does, in whatever order the two write, close, start again and look again
(`Store._shared`). The first record since the opening gives up no sale that it has stored, since the other one has left it out. Before, each took off what the other had stored, which could itself be reduced already, so a sale was lost; and a later visit that was compared with the record that
had missed a sale counted it twice. One LeafPeek alone stores what it did before.
**When two openings are the same one** (changed 2026-12-27). Those that the two saw within 5 seconds are. One of them can also look much later: then its opening is the other's when that was recorded since this one last knew the shop to be stocked (`Visit.shut`), and
no LeafPeek has seen the shop being stocked again since, which the table `stocked` says. Its record then begins when the shop opened, and what had sold until its first look is taken over from the other's records (`Store._opened_before`). A LeafPeek that stops looking also no longer writes that
the shop is being stocked once another one has seen it open. A LeafPeek that starts marks all records as finished, also one that the other has just begun and that has no rows yet; a visit is not compared with such a one, but with the last one with rows that saw the shop at the same time (`Store._compared_with`).
**What the two can still get wrong:** in 2,400 random orders with late looks and restarts they never had more than was sold, where the version before had it in 495, but in 22 they had less than one of them alone (46 before). And where a lock kept the opening from being written, a LeafPeek that starts in the 10 seconds before the next try takes
it for one of its own, and a sale counts twice. Work item `2026-12-27-market-analyzer-two-leafpeeks-on-one-database-the-rare-orders-that-still-count-too-few-or-twice`.
The records of the version before have no such row, and go on as they did until the next opening; an older LeafPeek leaves the table alone. Other players' shops, and visits before an opening was seen, are as before: while both LeafPeeks have a visit of
one open, a sale stands in both, until the one that closes last is compared with the other. Work item `2026-12-26-market-analyzer-two-leafpeeks-on-one-database-never-lose-a-sale-of-the-own-shop-s-opening`.
**What was still wrong** (solved the next day, below): 45 of 3,604 played evenings have more sold than true, 1,758 items in all; before this change it was 1,509 of them and 71,094 items, 42 of the 45 among them. They are records of an open shop that saw different pages, of an item with several stacks at one price, and have nothing to do with stocking. 68% of the true sales are found, and
66.5% were before, among them some that a false sale hit by chance. Work item for the rest: `2026-12-22-market-analyzer-compare-two-visits-of-a-shop-slot-by-slot-so-that-a-partly-sold-stack-counts-also-when-not`.
**Sales are found by the places of the rows** (decided 2026-12-27; `slot_sales.rs`). A visit was compared with the one before it by what its rows show, whatever their places. So nothing counted when a stack on another page was not seen, and two visits that each saw another stack made up a sale. Now each
visit stores what each place surely showed last, that is in two pictures in a row (the table `places`), and a sale is what the later list needs at least to have come from the earlier one: rows taken out, with those below moved up, or sold from. A list that grew at its end counts; one with rows put up and taken out was set up anew,
and counts nothing. Nobody knows how long a list is of which only some pages were seen, so every length that fits is tried. What sold is counted once, since each visit is compared from the last sight of the one before; one that saw no place surely is passed over. The first part since the own shop's opening counts what it sees sold itself, as
before, and hands on what was left. A record of an older LeafPeek is compared by its slots, or by its rows where it has none. With two LeafPeeks, the other's sum is taken less the most that it can have seen sold after this visit's sight, so that the next visit finds nothing twice (`Store._as_of`).
In 2,000 played evenings of made-up shops, in half of which the seller took out a row now and then, none has more sold than true (before, 168 had, 8,182 items in all). In a reviewer's 2,280 evenings with one LeafPeek, with rows sold, cleared and taken out while the shop was looked at, covered scroll bars and misread pictures, 3 have, 23 items in all; in 1,200 more in which rows went more often, 4 have, 198 items. Of the true sales it finds 35 to 38% in other players' shops (19 to 22% before) and 57 to 58% in the player's own (41 to 42% before).
**Pages from before and after a row was taken out never stand as one list** (2026-12-27). The own shop's visit is cut into parts once two pictures agree that its first page changed, and the other pages can have been looked at in between. Where rows moved, the finished part is the shop as it was
when its first page was last read whole and unchanged (`Checks.together`), and the next part knows of the other pages only what was read since the change (`Checks.part_from`). Before, the old first page was put beside newer pages, and a stack that moved up looked sold from. The first part since the opening counts
its own sales, so it ends with the pages as they are, at what it counted down to. In a list that became shorter, a row that does not read is known only above one that surely still stands in its place (`Listed`). It costs 0.1 to 0.4 in 100 of the true sales in the own shop, and 1.0 in a reviewer's evenings with far more alike rows. **Not mended, and older than sales by place:** where slot 6 is taken out and slot 7 is alike with fewer left, the change looks like a sale in place and can count (item `2026-12-27-market-analyzer-a-row-taken-out-at-the-end-of-the-first-page-with-one-alike-on-the-next-page-counts-no-sale`). Work item `2026-12-27-market-analyzer-pages-of-the-own-shop-from-before-and-after-a-row-was-taken-out-never-stand-as-one-list`.
**What it still gets wrong:** a shop set up anew with the same rows in the same order and fewer in them looks sold from, and two or more rows taken out between two visits can. So does at times a stack that moved up while the pages of one visit were looked at, when the visit ends with one page from before that and one from after. So can a row put up between two visits in a shop full of alike rows.
Two LeafPeeks that did not see the shop's opening leave out what the other has counted at the same time. Both can still keep a sale, in another player's shop about as often as before, and one that only one of them saw can be lost. A LeafPeek from before this change that writes in between can count a sale of the own shop twice. Lost are: a sale whose row, or one before it, is taken out later in the same visit; one on a later page, when a sale near the end of the page before it could also be a row taken out and that later page is not looked at again; a sale at a place that two visits saw and one between them did not; one in the last place of the first page while the next page was never seen;
and those on the middle page of a shop of which two full pages show the same wares. While the scroll bar is covered no place is taken in. Work item `2026-12-22-market-analyzer-compare-two-visits-of-a-shop-slot-by-slot-so-that-a-partly-sold-stack-counts-also-when-not`.
A first design told by a flag whether grey was ever read and wrote over the record of a shop whose button was covered at first; it was dropped, since it could write over real sales. Work item `2026-12-26-the-own-shop-the-open-store-button-says-when-the-shop-is-open`.

**The last price the player listed an item for** (decided 2026-12-19). It is worked out from the visits marked as the player's own shop,
with nothing new stored: the price for one item in the newest record that lists it, from the rows for sale, or the sold ones when all
are sold (`prices.own_last`). Any of the player's characters counts, it has no age limit, and a visit that is not marked never counts. Two prices
at once are both given, the lowest and the highest; a price changed below the list's first six rows looks the same until the shop is
recorded again, since nothing stored says which is newer. The web page always shows it, or why there is none. On the game it stands beside other
players' rows on a line below the percent (after it, where two lines do not fit), which never gives way to it, in the look's colour for the player's own, with its age; the overlay's
switch "Own prices" hides it. Equipment that needs a hover gets none, since a shop row does not show stats, and on the game
neither does a name of different items. It is of the world whose prices are shown (below). Work item
2026-12-19-market-analyzer-remember-the-last-price-the-player-listed-an-item-for-and-show-it-on-the-web-page-and-on-the.

**The worlds' markets are kept apart** (decided 2026-12-25). The core offers the world as `server` (7.4), but no visit from before has one, nor any of a day on which LeafPeek was started after the game. `worlds.rs` alone says for which world a visit counts:
its own, or else the only one in which its seller was ever seen. It stays unknown where the seller was seen in none, or in two; in the second case those visits are a shop of their own. This is worked out while reading, so no stored visit is changed and an older LeafPeek still
opens the database. It decides what are visits of one shop, for noticed sales, for sold pieces and for checks taken over. An open visit, or one that ended less than a minute ago, takes the world when it becomes known and goes on.

A price is of one world: the one the player is on. While that is not known, it is the open shop's: its visit's own, or the only one in which its seller was seen. By the other world's prices a row that is too dear could look like a bargain. Else it is the one of the last visit that has one, which is only assumed. It counts the visits that count for that world and those of sellers never seen in a known one, and leaves out all others. The store does this where it gives its rows
(`Store.listings` and the four readings beside it), so all that works out a price goes by the seller alone. What is kept of a price has the world beside it. The list of recorded items and the newest listings are no prices and stay whole. While no visit has a world, all is as it was.
Once two worlds are on record the web page names the one its prices are of, with "(assumed)" where it is, and the newest listings name each shop's. Before that it says nothing of worlds. The overlay does not name it: its only line with room counts the visits of both.
A stored world that is no valid text counts as none.
A player who trades in both worlds sees the visits from before in both, until they are too old to count or their seller is seen again. Work item
2026-12-06-detect-the-server-and-channel-from-the-change-channel-window-and-keep-them-for-the-session.

**A stack of throwing stars has one price, however many stars it holds** (the owner, 2026-12-25: "A stack of 100 kumbis should be considered equivalent to a stack of 1 when it comes to price"). Stars are always sold as an
entire stack, so a row's price is the price of the stack, for every item with a number from 2070000 to 2079999. `stacks.rs` alone says so, and all that works out a price for one, stock or sales asks it. Other goods sold in bundles have
their price for one as before, and so has a row whose item has no number.

- **The number of stars is stored as the row says it,** and only what is worked out from it changed. So older records count right, and an older LeafPeek still opens them. Two stored numbers came from the price of a single star, the old price
  (`was`) and a noticed sale's, and the store puts them right while it reads (`Store._stack_was`, `Store._stacks_sold`).
- **A sold stack** has a count of 0, and says how many stars it held (40 of the 50 in the owner's records on Windows), 1 (7) or another number (3). It is the same row as the stack for sale at that price, so it is noticed as one sale, in the player's own shop too.
- **A stack with fewer stars** is another one, or was used. It is no sale, and at the same price no new price.
- **What is read** has no "each" for a stack. The page says how many stars it holds, `a stack of 700`, or `a whole stack` where the row says 1. A table with other goods in it too names its prices `Price, each or stack`.

Work item `2026-12-25-market-analyzer-a-stack-of-throwing-stars-counts-as-one-item-in-prices-however-many-stars-it-holds`.

**Two market values** (asked by the owner and decided 2026-12-22). Every item has a **sold value**, what buyers paid, and a **listed value**, what shops ask. Each is made from its own
prices only and always shown with its word. Before, there was one: what shops ask, or the middle of 10 noticed sales, which the records never held.

- **What a shop is:** a seller, or, where the seller's name did not read, a title ("Its prices are kept without a name", below).
- **How they are made** (`prices.sold_from`, `prices.listed_from`): the middle of what 3 or more shops give, one price for each shop, without joke prices. The 3 shops are those left after the leaving out (since 2026-12-30). For the sold value a shop gives the middle of the
  different prices it sold at, from rows that were sold when scanned and sales noticed between two visits. For the listed value it gives its lowest price in its newest visit that had the item, **sold or not**: a
  shop that sold out has no listed price, and before came back with its older one. Both look back `lookback_days`.
- **Spot prices count for nothing** (asked by the owner, 2026-12-30; `spot_price.rs`). Some players sell the place where their shop stands: they put up one cheap thing for a very high price, and whoever buys it closes the shop and gets the place.
  A price is taken for one when the price for one is 100,000 mesos or more and 1,000 times or more what an NPC shop pays, for items of the categories Etc and Use alone.
  - **Why an NPC's price:** it is known of an item that only one shop has. In the owner's records of 30 December 2026 the known spots stood at 5,000 times or more, and the dearest other thing at 886 times. A round price or a single piece tells nothing: real sellers have both.
  - **Never:** equipment, whose price depends on its stats; throwing stars; and things of which an NPC pays 1 meso, as for every scroll. A spot sold with such a thing still counts as a price.
  - **What it moves:** no value, average, count, chart or deal, and not the last own price. The row stays in the lists and says "spot?", since it is a guess. A shop whose newest visit has the item only for its spot has no listed price, and what it really sold before still counts.
  - Nothing stored changes: the rule is asked when prices are worked out, so it also holds for old records.
- **Why 3 shops:** in the records from a browser 22 of 197 items have a sold value so. Two shops would give 50, but cannot show which price is the odd one; four would give 12.
- **The sold value is a low figure by its nature,** since what sells was priced low, and an old one goes before a fresh listed one. So the web page says how old its newest sale is.
- **"Seen sold"** counts what LeafPeek saw, not pieces, which a sold row does not tell: for each shop and price the most sold rows of one visit, or the noticed sales where they are more. "Seen listed" counts the rows for sale in the same way. Equipment
  that needs a hover has the number of its checked pieces and their shops instead ("Price groups of equipment", below).
  Since 2026-12-28 both numbers count the rows on **all pages** of a visit, by the places in the list that are stored with it (the table `slots`, `Store::in_places`). A listing alone says how many such rows one
  picture showed, so the shop recorded on 2026-12-21, whose last two pages are the same, had 12 rows and not its 24. The larger of the two counts. The player's own shop is counted as before: its visit is cut into parts, and a part can have
  one row at two places after another was taken out. What is stored did not change, nor do the sales, the prices and "listings kept" on
  the panel. A visit from before the places were stored keeps its old number. In another player's shop the numbers can still be wrong:
  - **Too high** where the list changes while the visitor does not see it: on another page, or while the shop is closed for less than a minute, which is still the same visit. A row that moved to a page seen later
    then counts at both places. Where rows are only taken out, tests found at most a page (6 rows) too many. Where the seller puts up other rows meanwhile, there is no such bound.
  - **Too low** where full pages show the same wares and each ware stands once on a page (`ShopSlots`).
  - **"Seen listed" falls** when a row sells during the visit, where the places tell of more rows than any one picture showed: of 12 alike rows on two pages, 11 are left. With one page it stays, since the picture from
    before the sale counts. A place is stored as it was seen last, and nothing stored tells a row that sold during the visit from one that was sold before it, so to mend this the database would have to change.
- **The percent, its colour and the deals compare with the sold value alone,** on the game and on the page (the owner, 2026-12-23: "Sale price or "-" if not enough sales data"). Where there is none, `-` stands in the
  percent's place, in black on white, unless a mark or the name of a price group stands there, which says more. It is the first label to give way, and a sold row, which has no percent, does not get it.
  The name stands there in the player's own shop too, and first on a sold row: else nothing would say what the listed value beside it is for.
- **Another player's shop shows the sold value alone,** its few prices too, and the player's own shop shows both (the owner, 2026-12-22; `GroupPrices.beside`). The page's list and an item's details, which are no shop, have
  both everywhere. The verdict and `leafpeek price` go by prices of rows for sale all the same.
- **The player's own shop shows what an NPC shop pays as well** (the owner, 2026-12-28; `npc.rs`), so that the player sees whether an item is worth a place in the shop. Beside a row it is added last and gives way to every other
  label: it ends the upper line, or stands below the only line, which goes up for it, or is left out. The item under the mouse has a line on the card with it and the two market values, since an item in the inventory has no row yet.
  No price below it is marked: that needs a colour of its own and rules for bundles and throwing stars. All that is known of a price by an item's name alone is asked in `analyzer/known.rs`. Work item
  `2026-12-28-market-analyzer-in-the-own-shop-it-shows-what-an-npc-shop-pays-for-the-item-too`.
- **Equipment that needs a hover has them for each price group,** on the game and on the page ("Price groups of equipment", below), and so has a name that needs a hover but is an Etc item too
  (Hero's Gladius). The "~" price on its page went, a mix of clean and scrolled pieces. Any other name of different items has no value beside a row, and both on the page with a warning.
- **Known limits:** a visit that saw only an item's sold row, with another for sale further down the list, leaves that shop out of the listed value until it is seen again. A row that sells while
  another player's shop is open still counts as for sale until the next visit.

Work item `2026-12-22-market-analyzer-two-market-values-sold-and-listed-in-place-of-one`.

**Each row's recorded value and market value** (decided 2026-12-21). Beside a row of another player's shop stand the percent, then the price
recorded and the market value, both for one item; the own last price is on a second line. One line for all was not taken: at text size 1 it does
not fit the 273 interface pixels right of the scroll bar, and three prices in a row are easy to mix up. Two lines are used while they fit the
row's 36 pixels, up to text size 1.32. Above that there is one line, on which each text takes its longest words that fit; the percent never gives way
to them, only to the lines of what a scrolled piece costs to make (2026-12-23), under which it could not be read. The panel counts such a good or bad deal all the same.

- **The recorded price** is shown as soon as it is read. It can be one that is never stored: in the own shop until two pictures agree, and in
  another player's shop when a row comes into view while the seller's name is covered and the shop then closes.
- **The market value has its word:** `1,050, market sold 1,190` (2026-12-22). "market" goes where text is too large for it.
- **Not known:** the row says `market -`, with the sign that stands for a missing percent (`prices.UNKNOWN`; `?` until 2026-12-23). Equipment that nobody hovered always does, with its recorded price, since a row does not show its stats.
- **Prices** are in full below 100,000, like the price in the row, and in three figures from there (`prices.brief`), as UI parts write them.
- **Widths** are counted from the letters (`main.wide`), since a plugin cannot measure: 0.73 of the text size a letter plus 1.1 for a percent, 0.62
  plus 1.0 for words. The older count was too narrow, so the own price covered the end of the percent. A test on the Mac holds the count to its font.
- **An open description takes no label away** (asked by the owner and decided 2026-12-25; until then the labels gave way to it). All stand in their usual places, over the description, so that each of the six rows has its prices.
  They hide some of its text, mostly the requirements. Only the verdict's lines (what a scrolled piece costs to make) are kept free, since two texts of ours on each other cannot be read.
- **A row that is there and not known has `?`** in place of its labels until it reads (`main.NOT_KNOWN`), once it was so for 0.3 seconds, since a moving mouse hides rows for a picture or two.
  A covered place past the list's end looks like a covered row, so `?` stands only where a row surely is (`main._there`): above a row that is read or remembered, that is under the mouse, or in plain view; or anywhere while the list goes on below. The page's rows count only while the scroll bar and the seller read.
  It is hidden only with both the percent and the values. `-` is another sign: the item is known, and too few were seen sold.
- **A row that the web page still knows has its labels in place of `?`** (2026-12-25; `main._from_page`). One picture without the scroll bar makes the overlay's own memory forget the covered rows, and `RememberedShop` (8.4) does not.
  A price beside a wrong row is worse than `?`, so the row is taken only while the bar reads and names the page on which the row was read, by the bar too (`RememberedRow.by_bar`), and never once the page or the shop was perhaps left (`left`). Where no row reads at all, an open description must explain it.
  Such a row is for the labels, and for the shop's line, which counts the deals that stand there. The verdict, the checks and all that is stored never come from it. Its check is the one of the slot where it is remembered.
- **Labels go once the open description names another item** than the row remembered under the mouse (2026-12-25; `RememberedShop.moved_from`, 8.4), for that row and those below it, whichever memory they come from. One picture is enough, since a price beside a wrong row is worse than `?`.
  And the overlay's own memory keeps nothing over two pictures without the scroll bar (`unknown_differs`): a page can have been turned between them.

  Work item `2026-12-25-market-analyzer-the-labels-beside-a-shop-s-rows-stay-while-a-description-lies-over-them-and-an-unknown-row`.
- **The web page** shows the shop open now, from the same market values, for the player's own shop too, whose percent has no colour. The shop goes 2 seconds
  after it is out of sight, or longer where pictures come further apart: one picture without the shop does not end its visit, at any pace. It is not in the plugin's panel, which is drawn on the game too and would repeat what stands beside the rows.
- **On one line** the own last price is left out where a known market value finds no room (decided 2026-12-22): a bundle at 200% text showed the
  percent and `yours 429 each`, and no market value.

Work item `2026-12-21-market-analyzer-shows-each-shop-row-s-recorded-value-and-market-value-beside-its-deal-percent-on-its-web`.

**A shop whose seller does not read** (decided 2026-12-24, the owner away). Its rows are shown on the game and on the web page with the same values, and one sentence says whether its prices are kept.

- **Only the rows that read in this picture are shown.** Without a seller nothing tells two shops apart for certain: they can share a title and a row. So a covered row says "Not read", and the rows go at once
  when the shop is out of sight.
- **Nothing is said of whose shop it is,** since it can be the player's own: the percent is black, no deal is counted, a scrolled item gets no verdict, and the labels give way to the game's "To sell" dialog.
- **The market value can hold what was recorded with the shop's seller,** since nobody knows who that is. The page says so. What was recorded under its title alone is left out.
- **There is no visit to keep a hover for.** So equipment asks for none, and "Under the mouse" says that nothing is kept; an item opened there does not ask for one either. A visit that is still open is of the shop before, and lends nothing.
- **A piece that is set in an item opened there** is kept for that list (`ShopSlots.number`), so it does not stand in the next such shop, and goes along once the seller reads, and stays when the name is covered again. It is gone once the shop was out of sight.

Work item `2026-12-24-market-analyzer-a-player-s-shop-whose-seller-cannot-be-read-still-shows-its-rows`.

**Its prices are kept without a name** (asked by the owner, decided 2026-12-28; until then nothing was recorded). A **look** is one such window for as long as it stays in sight under one title (`rust/market/src/looks.rs`). Looks count towards both market values.

- **Two tables of their own** hold them (`unnamed`, `unnamed_rows`). A visit with an empty seller would make one shop of all of them wherever a shop is found by its seller, and make up sales between them. An older database gets the tables when it is opened; a full disk that refuses them leaves all old prices in view.
- **A row counts only from a picture that shows "BUY ITEM" too** (`PlayerShop::buy_item`), since the player's own shop, with its name covered, has "Open Store" there. The picture before or after says nothing, and after the own shop no look begins until the shop was out of sight. In the Mac's stored pictures, also those
  from a browser, the button was seen in 79 of 81 shops of others, on 169 of 171 of their pages, and in none of 1,983 pictures of the own shop. To let the neighbouring pictures count would have saved none of the 10 rows that were lost. The recordings on Windows were not counted.
- **Looks with one title are one shop** (`ShopId`), which has the price of its newest look. Where a seller has the item under that title, the looks give way, and for what was sold only to a seller of whom something was sold. The player's own shop takes no look away. This rule stands in one place, `prices::Recorded`, for the values, the history, the averages and "Seen sold".
  Nothing stored is changed by it.
- **Why the title alone:** the owner's records were played again with every fourth visit hidden. Of 1,000 values the Mac's lost 554 without looks and 35 with them, and those from a browser 356 and 19, with none made up. To join shops by price and map as well gave the same figures, and would make one shop of three honest ones that ask the same. The records are few: 5 values on the Mac, 39 from a browser.
- **The open shop is left out as its seller and as its title,** or a look in which it had sold something would judge its own rows. In the player's own shop the seller alone is left out, since others' shops can have that title.
- **Nothing goes to a seller when the name reads later.** Two pages of a list have no row in common that would prove them to be of one shop. So visits and sales are exactly what they were, which 2,000 made-up evenings show, and no sale is noticed between two looks.
- **A name that was covered for less than 2 seconds leaves no look.** A shop whose title never reads is not recorded either. The seconds are those of the pictures' own times, so the computer's clock can be set back meanwhile. A state that is older than the last picture changes nothing.
- **The panel says "prices kept without it" only while the look has every row in sight.** So a page that never showed "BUY ITEM" says that nothing is recorded. It goes by the rows and not by the button, or the line would change each time the mouse is on the button.
- **The look's own writes, every 10 seconds, drop no kept price:** its title is left out of all prices beside its rows, also while the title is covered, and the pieces of equipment come from visits alone.

Work item `2026-12-28-market-analyzer-a-shop-whose-seller-cannot-be-read-still-gives-its-prices-to-the-market-values`.

**Its name can come from the window "Character Info"** (decided 2026-12-29; `rust/market/src/analyzer/window_name.rs`; the reader's side is in 6.5). The name is put into the shop's value before anything else sees it, so visits, deals and sales go as if it had read in the shop. Nothing of the rules below is stored.

- **Three conditions** beside the reader's proof. A picture showed the shop without the window, and a later one has both, so a window left open from the shop before says nothing. Two new pictures in a row gave the name; one that a browser sends again is no second one. "SELLER INFO" was seen, and the name is not the player's own.
- **It is forgotten** when a picture has no shop, when none came for 2.5 seconds, when the title is another one, and when the shop's own line reads. 2.5 seconds, since a player can choose one picture a second and one can be missing. A hidden coin keeps it.
- **A letter that disagrees puts the name in doubt:** a letter that is whole in the shop, and that the name does not have there. It can be another shop, opened without a picture between. The name is out until that place is seen again and fits, and a second such letter forgets it. Rows read meanwhile go to no seller, also when the name comes back.
- **The same holds for a name that the shop's own line gave,** which the visit still open would lend to the next shop with the same title and a row in common. `Analyzer::seller`, the world whose prices are shown and the page of the shop before all ask `WindowName::refuses`.
- **What was kept without a name in the same shop counts once.** The look stays as it is stored, and gives way to the seller by its title for each item that the visit has (`prices::Recorded`). An item that only the look has, from a page not seen again, counts by the title.
- **What the player is told** comes after 2 seconds without the name, in two pictures at least, and only where "SELLER INFO" was seen, so never in the own shop. No line promises that the name will read, and none names another player.

Work item `2026-12-28-player-shops-a-seller-s-name-that-the-game-cuts-at-both-ends-is-taken-from-the-window-character-info`.

**The same in the player's own shop** (asked by the owner and decided 2026-12-22). Its rows show the percent, the recorded price and the market
value on the game by the same rules, with these differences:

- **Both market values** (the owner, 2026-12-22) stand on a line below the recorded price: `market sold 1,190, listed 1,300`, with `-` for one that is not known. So both stay up to text size 1.32. Wherever the two
  lines do not both fit, above that size or beside the verdict's lines, there is one line: the recorded price gives way, then "market", then the percent before one of the two values. The value that is
  left alone is the sold one, which the percent compares with, or the listed one where no sold one is known.
- **The percent is black,** as the web page keeps it without colour: cheap is good for a buyer and not for the seller. The panel counts no deals.
- **The own last price is never drawn there.** The open shop is itself recorded, so that price would differ from the row only until the shop is
  written, about 10 seconds, and then vanish, or, for an item standing there at two prices, repeat the rows.
- **The game's window "To sell"** lies over the chat box and about four rows while the player types a price, and covered rows are remembered. So nothing is drawn beside the rows while it is open. The reader finds it (section 6.5), in every shop and whoever's
  it is said to be, since the game opens the window only in the player's own.
- **Beside that window stand the prices of its item** (the owner, 2026-12-28; `analyzer/to_sell.rs`): its name, both market values, the player's own last price and the NPC price. Work item
  `2026-12-28-market-analyzer-the-market-values-your-last-price-and-the-npc-price-stand-beside-the-game-s-window-to-sell`, whose spec has the trials.
  - **Which item it is** is worked out by a rule over several pictures (`to_sell.rs`), since the window does not say it:
    1. A description reads while the mouse is on a slot: that item is noted. Any other description ends the note. One that was drawn before the inventory was scrolled or its tab changed, or comes first in the picture that shows the change, counts for nothing, until it is gone in one picture or surely has another item.
    2. In each picture after it the hand is closed, the same part of the same tab is in sight, and the slot fits and shows the picture from the description. While something covers the slot, nothing is said yet. Anything else ends the note.
    3. The first of these pictures shows the closed hand on the slot, or the last one rules out every other slot. Else it can be another item that looks alike. At the picture's edge, where the box stays behind the mouse, the first way needs two pictures in a row with the same description.
    4. The window opens in the next picture, and its box is ticked for equipment and throwing stars and for nothing else.
    5. Two pictures more than 0.6 seconds apart end everything, also the item of an open window. So does a closed hand with a slot that fits, on a slot of the inventory, or with a description in sight: something is being dragged, and by the next picture it can be another window. Until 2026-12-31 only the slot that fits counted, and the last item's prices could stand beside the next one's window. A click on the window itself ends nothing (2026-12-31): the window covers the slots under it, so a hand on it is on none, and the reader says so. The game draws a pointing or a leaning hand there anyway, and a closed one in none of 254 pictures with the window open.
       From a browser a picture has the time at which it is read, not the one at which the browser took it. After one that was read late, up to about 1.2 seconds can lie between two pictures that seem 0.6 apart. A wrong item would need a cancelled window, a new drag and its drop in that time with no picture of the drag. A lower limit would leave no room at 2 pictures a second.
  - **Where one of these fails nothing is drawn.** Another item's prices would be worse than none, since the player goes by them.
  - **On the owner's three recordings** it knows 6 of 6 openings at 4 pictures a second and 11 of 12 at 2, and none below that. None was wrong, also with one picture, any one stretch of pictures, or up to three quarters of them missing. On Windows, in eight cuts, it knew 7 of 12 and none was wrong; the other five have no picture from before the window opened.
  - **From a browser** (2026-12-30) two pictures of one item are never quite the same. They count as one item when the mean difference in brightness is at most 2.4 and the mean of blue, green and red differs by at most 10, 3 and 6. Over the 101 shipped pictures and 81 learned ones no two items pass, in eight ways of sending. Brightness alone took a Speed Potion for a Sniper Potion.
    At the picture's edge a description counts only when two pictures in a row show it, also where no other slot fits.
    The three recordings, sent as Chrome on Windows and on a Mac would: 6 of 6 openings at 4 pictures a second and 7 of 12 at 2, none wrong, also with pictures missing. With each picture up to 0.1 seconds early or late, 94 of 100 at 4 a second, 80 at 3 and 21 at 2. In 22 real openings from Chrome on Windows, whose pictures came every 2 seconds and were played as if they came faster, 7 are known and none is wrong. No drag was followed in play.
  - **The NPC price waits** until two pictures in a row read the name, as for the item under the mouse. The other lines do not: in one of the six drags only one picture had the description.
  - **The lines never lie on a window that stands still.** They are above it or else below, and only once it was at the same place in two pictures.
  - **With pictures between the looks** (5.5) all of this goes by looks. The lines have no `follows`: when the window closes or moves they stand until the next look, 0.2 seconds later at the usual pace. The labels beside the rows, the NPC price among them, stay as long after the window opens. From the first look with the window on none is drawn, so no picture between can bring one back (`rust/dev/tests/pace.rs`).
  - **`each`** stands also where the box does not read, since every value is for one.
  - **The typed price is not compared.** The player sees both numbers, and a number is not finished while it is typed.
- **Other windows, and pictures from a browser:** nothing is drawn while three or more rows are covered and no description is read (`DIALOG_COVERS`); the pointer covers two at most. A row with a short name and a price from 10,000 to 9,999,999 is read
  although a window lies over the end of "mesos", and counts as covered (`price_end_covered`, section 6.5; 2026-12-25). Known limit: with a price below 10,000 all of it stands left of such a window, so the row does not count, and with two or more of
  them labels can lie on it.

Work item `2026-12-22-market-analyzer-in-the-player-s-own-shop-show-each-row-s-recorded-value-and-market-value-on-the-game-too`.

**Sold rows** (asked by the owner and decided 2026-12-22) show their recorded price and market value too, in every shop, by the same rules, on one label
that is light on dark: the look's `vellum` on its `bark`. So the price of every row that is read stands beside it, and a sold one is told apart at a glance.

- **"market" always stays** beside the word: `880, sold 1,190` would read as this row's own price. In the own shop, where the lower line is too short for both values, the sold one moves up beside the recorded price.
- **No percent and no own last price.** Both help to judge an offer, and a sold row is none. The panel counts it as no deal.
- **Why these colours:** the text is 8.1 to 1 on its fill, the fill 10 to 1 on the white chat box. `canopy` is nearly black and draws the eye more than
  the rows for sale do; `lichen` as a fill is too light beside white.
- The known limit under other windows, above, holds for sold rows too.

Work item `2026-12-22-market-analyzer-the-overlay-shows-a-sold-row-s-price-too-in-a-darker-label`.

**Checks of equipment** (asked by the owner and decided 2026-12-22). A shop's row does not show a piece's stats, and its price depends on them. So every row
of equipment that can be scrolled, sold or not, in every shop, says `hover to check` until its description was read under the mouse. What was read, a *check*,
is kept with the shop's visit and shown on the web page. It says in which price group the piece is ("Price groups of equipment", below).

- **Which row a hover belongs to** (`hovers.rs`) is decided so that a wrong price is never taken, at the cost of some hovers that count for nothing:
  - When the page or a row changes and the description still says the same, it belongs to no row until it is gone (not only unread in a picture) or says something else: after a turned page the game shows the old
    one for a moment, over a row of the new page. So a hover on a piece with the very same numbers needs the mouse to leave the list for a moment.
  - Two different pictures must show the same description at the same place, with the mouse at the same point.
  - Where the pointer's hand says where the mouse is (`mouse` in `equipment_numbers`), the row under that point is the one, if it can be the item's. The rest of this list is for
    when it does not; then a description that the picture's edge has moved belongs to no row.
  - The verdict's own rule (`verdict.pair`) must name one row, with the rows told apart by their place and not by their price.
  - The numbers must fit the item; without a name, exactly one of the rows the mouse can be on.
  - A description covers its row, so the row may be read a little later: within 3 seconds of the description, or, when it was read at that place before and
    reads the same, within 3 seconds of the last description of the list. So a player can go up a list row by row. A row read only before the hover never counts.
    "At that place" is the page the scroll bar shows, mostly also through the description. Where the thumb is hidden, the page is the one before, while every row read is one that page had. Where
    the page is not known, only rows read alike in both of the hover's own pictures count.
  - No row well above may be unread, since another window may lie over the list then. A row that never reads would so stop every hover below it. It does not count (2026-12-26, work item
    `2026-12-26-market-analyzer-a-row-that-does-not-read-stops-every-hover-on-the-rows-below-it-and-nothing-says-why`) where neither picture reads it, the mouse is
    on the rows' text, the row under the mouse reads in both pictures, and from the unread row down to the one under the mouse the text of every row is in plain view (`text_in_view`), but for the pointer's hand. A window is a rectangle with the
    mouse on it, so one that begins above the hovered row would lie over one of these. The hand never covers the row above (none of 3,168 places of it).
    The description itself begins 23 pixels below the mouse, so with the mouse in a row's top 10 pixels it lies over the end of that row's own price, and the row still reads. The hovered row is not asked then: a window begins well above its items, and shows over the row above.
    Where the hand is found, every column from the text's first to the row's last counts as on the text; where only the box says where the mouse is, 3 columns less at each side.
    With the mouse on the row's picture nothing is certain, since a window can hide the pictures alone: the hover is refused, and the reason says to hold the mouse on the right end of the row.
  - No row that reads, at or above the hovered one, may have something other than the hand or the description over the end of its text (2026-12-26). The inventory's first slots lie 44 pixels below its top, so its item can be under the mouse while it covers only
    the ends of the lowest rows; that made a wrong check before, also where every row read.
    In 3,600 random shops with the box, the hand and the windows drawn where the game draws them, 38,780 pictures of a hover have its check instead of 35,908, and 443 checks are of a wrong piece instead of 641, none of them new. Eleven pictures lost theirs: the list had become shorter or longer by a
    row, which is now noticed also where its last row does not read, and the checks of that page end as they do where it reads. A first build took the description for a window at the top 10 heights of every row and lost 2,852; its simulation had drawn the box 13 pixels too low.
    Where an edge moved the box up, a line naming the maker makes it begin 24 pixels above where its name says, and that line is not read. So only rows more than that above it are asked.
    With nearly all pieces alike, and the shop changing often, 124 of 8,566 checks were wrong instead of 123 of 8,183. The new one: a row was taken out between two pictures of one hover, below the row that never reads, and the row that moved up under the mouse looks the same.
    **A limit that stays,** as before: a window that leaves every row well above readable is not told from the hand and the description, where it hides the hovered row or the hand is not found. Most of the wrong checks that are left are of such a window's item.
    **In a browser's pictures** the hand is found only beside the counts, so the hovered row is not in plain view while the mouse is on its text. A hover below an unread row stays refused there, and the advice of the right end is not given.
    **Decided against:** to take a row as harmless because it did not read without a description either. A window can stay open while the mouse is on none of its items.
  - All is forgotten with another seller or title, another number of rows on a page, a row that reads otherwise at its place, or a shop out of sight.
- **What the player is told of a hover** (`under_mouse.rs`; decided 2026-12-24). The page's section "Under the mouse" has the item's name, its stats, what is and what to do, always on four lines, so that the tables below stay where
  they are; the overlay's panel has a line while something is missing, or when the row is checked already. The sentences and the rules are in section 2 of the spec of `2026-12-23-leafpeek-says-what-it-is-reading-now-and-exactly-which-part-of-it-cannot-be-read-and-why-on-the-web-page-and`.
  - **It decides nothing.** `Places` says beside its ties why there is none (`why`), and what is told changes no check and nothing stored.
  - **A reason is given only where a row in question can be the hovered item.** Else the item can be one of the player's own inventory, and to do as told would change nothing. An edge moves a box only up and to the left, so rows
    above or left of it are in no question.
  - **Numbers that cannot be kept come first:** stats that did not read, or that fit no such item. Whatever is done about the row, nothing would be kept.
  - **A hover that is refused has a reason** (2026-12-26; before, nothing was said where no advice would help): a row further up does not read, and whether the right end of the row would help; something lies over the end of a row; the row does not read although
    nothing lies over it; the scroll bar did not read in the last two pictures without a description either; or the list changed under the open description, from its third picture on, since an old one stays for a picture or two while pages are turned.
    The reason rests on the last two pictures, so that a cover seen in every other one is always called that. A scroll bar that begins or ceases to read is no change of the list: where it comes into view with the page it had, because the mouse went to the row's right end, the hover counts,
    and else the reason is that the page is not known. "The list changed" goes with the mouse.
  - **Two are left without,** as the item is then mostly one of the player's own inventory over the list, and a report alone names them: every row in question is known as another item (`no_row_can_be_it`), or none reads, also without a description, and
    nothing proves it uncovered, before the hover and during it (`row_never_seen`). In doubt between a reason and silence, nothing is said. While the page is not known, the rows of the page before count as known, until a
    picture speaks against it.
  - **"Kept" is asked of the row and not of the tie,** and its check must have the numbers shown. With alike rows and an unknown page a check of no slot is made, and the row still asks for a hover. It goes with the check.
  - **The advice for an unknown page is the right end of the row,** after a moment off the list. The box begins 6 pixels right of the mouse, so there it lies beside the rows. In 495 pictures from Chrome the hovered row read in 33 of
    36 hovers 180 pixels or more from the window's left, and in 3 of 78 under 150. The empty section names it from the start. To hover the first row again as before fails each time, since the box covers the whole list.
  - **It names the part that does not read** (2026-12-24), from `State.unread`: one part by its name, more by the first and how many more. A stat's name is one of LeafPeek's own list. With an older host the sentence is the general one.
  - **Where the pointer lies on the name** it says to move the mouse up or down, since only that moves the box off the hand. Where nothing of a box reads, the section says so in place of the item before.
  - **A line comes with the second picture and belongs to its item:** it goes with the first picture of another one, or of the same one over other rows. It stays for 2 seconds after the box has closed.
  - **A row that is checked already says so, and asks for nothing** (asked by the owner, 2026-12-25; work item `2026-12-25-market-analyzer-hovering-a-shop-s-piece-that-was-checked-before-says-so-on-the-overlay-and-the-page-and-asks`): `This row is checked already`, on the
    overlay and the page, before every other reason. It is said where one row alone can be the item, the row has a check, and no number that reads speaks against it. Where all numbers read it comes with the first picture.
    Where the page is not known, every slot must have been seen and only one row can have the name. A check made while the name did not read knows neither the (+N) nor the gender, so these do not speak against it.
    A number that spoke against the check counts until that hover ends or the row has another check (`UnderMouse.spoke_against`), so a swapped piece is not called checked once its stats do not read any more.
  - **A scroll bar that begins or ceases to read during the hover has turned no page there,** if the page is the one before, or if every slot was seen and only one row can have the name (after the code review, 2026-12-25). The ties stay
    stricter: for them each such change leaves an old description (`Places._old` beside `Places._turn`).
  - **It is said of the row and not of the item,** since the box can be of a piece in the player's own inventory. `Kept for this row.` stays for the hover that made the check, by its slot: the numbers and the rows in question change while the mouse moves.
    The overlay says it only once a part did not read that LeafPeek's own line would name, and then until that hover ends. With no database it says `Kept until the Market Analyzer stops`, since the page's words have no room there.
  - **A row that has not read in this visit** can say `Checked on an earlier visit` (`later.seen_then`). The row last seen in that slot is put there, the rules for the checks of earlier visits are asked as always, and the check must have
    exactly the numbers of the description. It makes no check. The page must be known, and one single row in question; else all is as before.
  - **LeafPeek's own line gives way there** for every part of the item that does not read, since nothing is missing. After another item of which the same part did not read, it can still stand for one picture.
  - **An item without stats says on the page alone that it needs no check,** if its name is in the item table and no piece has it too.
- **How long a check holds** (`checks.rs`): for the visit, also when the shop is opened again within a minute, and into the next part of the own shop's visit. It
  belongs to a **slot** of the shop, a page and a row on it, while that shows the same item, price and bundle; when the piece sells there, the check goes with it. Two
  rows alike in all three are two pieces and each needs its own hover (the owner, 2026-12-22).
  - **A sale that one picture alone showed is taken back** when the next picture that reads the slot has the same row for sale again: that picture was misread (2026-12-23). Before, its check was sold for good. The
    sale counts from its first picture all the same, since the shop can close or the row be cleared right after. It stays when another page was looked at since, or the page has another number of rows: the piece can have gone then.
  - **Pages** come from `ShopSlots` (8, "The true place of a row in a player's shop"), which the Debugger numbers the rows by.
  - **A page turned while the bar is hidden** cannot be seen where two pages look alike. When the bar next shows another page, what was taken in since it was last read
    is undone, and the checks made since are kept without a slot.
  - **A piece taken out** moves the rows below it up, on later pages too. A check goes along with its piece where every way of taking pieces out that explains the rows
    agrees, and ends where they do not; the only piece of its kind is taken for itself. A later page says it with its own rows when it is seen again.
  - **A page that is another one now**, since the list has another number of pages or its last page grew or shows other rows: its checks are kept without a slot. A check without
    a slot counts for a row only once every slot of the shop was read and just that one has such a row.
    It ends where another slot showed such a row, since nobody could tell the two apart. Rows added to the last page leave its checks, unless the page is full now or a row is alike.
  - **More pages than thought** (2026-12-25): where another place of the bar shows that the shop has more pages, and every place seen between the ends is a page of so many too, it is the same list. Its checks and rows stay at their places, and
    their numbers follow from the new number of pages. Place 93 is page 2 of 3 and page 3 of 5, so it stays with five pages, but not with four.
    What the visit showed before (`Checks.sights`) gets the new numbers too. No place stays once the shop was out of sight, or another shop or no picture came, since one of these places was seen: rows can have been put up meanwhile.
    **Known limit:** seven rows or more put up while the shop stays in sight look the same. Then a check can stay at a place that is another page now.
  - **Known limits:** in a shop of two pages a check without a slot never counts, since nobody can say that no page lies between: no check is better than a wrong one. From five
    pages on, a page that was skipped can give a wrong number without a question mark. When the bar moves for a list that became shorter and no row of that picture reads, the
    numbers are those of the page the bar shows. And a piece taken out among alike ones, with an alike one moving up from a page not in sight, changes nothing that can be seen; the check then stays
    with the slot.
- **A later visit of the same shop** (`later.rs`; decided 2026-12-23) asks for no hover again on a piece that was hovered before, for sale or sold since. A check on a wrong piece is worse than a
  hover too many, so where a row can be one of two pieces it asks.
  - **Kept is what was seen, never what was concluded.** Each visit stores what its own slots showed and what was hovered in it. The shop now is compared directly with each earlier visit, the newest first.
    Conclusions kept from visit to visit lost a removal that only one visit saw, and a guessed page became certain.
  - **Which visits:** that seller's with the same title, and the same map where both were read, back to the first gap of more than 7 days (`Store.earlier`). So a check lasts as long as the shop keeps
    being visited. A visit in between with another title or map ends them. One whose title was never read can be of the same shop: it speaks against a check, gives none, and does not count for the gap.
    The same holds for one dated later than now, since the computer's clock was set back: nobody knows how long ago it was. So they are taken in the order they were written in, not by their dates.
    So are the visits that sales are worked out from (`Store.previous`, `Store.sold`): else one sale was counted again at every visit until that date had passed.
  - **A wrong date is no gap** (`store.Dates`, 2026-12-23). A date that steps back, or more than 7 days forward, is a gap or a change of the clock. Where two visits, one on each side of the step, are dated
    within 7 days of each other, less the days that passed in small steps between them, the clock was wrong in between and the shop goes on. The time now counts as the last visit. So on days 100, 1, 101
    it is one shop, and on days 100, 1, 120 it is two.
    - **A sale first seen on a wrong date** has the date by the clock of the visits around it, or it would be outside the days looked back on. Prices of items that need no hover still go by the dates as written.
    - **What it gets wrong:** wrong dates before all others, or up to now, look like a true gap, so a sold row that still stands counts again. So it can where a true gap lies within a time of wrong dates.
      A wrong date within 7 days of one across a true gap hides that gap, and a sale after it can be missed.
  - **Only visits that count the pages alike are compared past the first page** (2026-12-25). The number of pages is the fewest that fit the places seen, so page 3 of a shop of five can be numbered 7 to 12, and nothing in a picture proves
    that a shop has only three. Each visit stores the number it counted with (`visits.pages`). Where it is another one than now, every row past the first page asks. A row of the first page keeps its check only where the
    first pages alone and all slots together, by the numbers they have, give it the same piece: a later page can show that rows moved up onto the first. Where too much differs for all slots together to say anything, the row must also be the only one of its kind in both visits. A visit that an older LeafPeek stored has no such
    number and agrees with none. So a shop that went from three pages to four asks again past its first page, once. In made-up shops a finer rule, which tried the larger number too, saved hovers in shops of five pages and more, but gave more wrong checks. Work item
    `2026-12-25-market-analyzer-a-check-made-on-the-middle-page-of-a-five-page-shop-is-not-given-to-another-slot`.
    **Known limits:** a visit that asks again ends no old check and stores the piece's stats a second time, so among alike rows a later visit can give the old one to the row below. Made-up shops in which every row is alike showed it three times, in some 900,000 rows. Two visits that both count too few take pages that lie apart for neighbours when a piece is taken out. A last page at `7?` can still get the check of an alike row of a middle page.
  - **The fewest changes that explain the difference count** (`ways`): a piece taken out, which moves those below it up; another item or price in a slot, or a sold piece for sale again; two hovers that read
    other numbers in one place. A sale, and a piece put up at the end, are none. A row gets a check only when every way with so few changes puts that piece there.
  - **A visit in between can only speak against a check:** its slot showed something else, the row can be one of two pieces, the check ended, or the list was seen to its end without the row. A slot
    not seen or not read says nothing. A visit with neither slots nor listings saw the shop empty, and every row asks; one in which nothing read looks the same in the database, which costs hovers only.
  - **What sold does not come back** (decided 2026-12-23): a check that any later visit had as sold is never given to a row for sale. Before, a shop of two alike pieces, of which one sold, was cleared and had another put up at its
    price, gave the sold one's check to the new one.
  - **What the open visit itself showed before** speaks against a check by the same code (`Checks.sights`), since a piece can go and one alike be put up while the shop is open. A check that only this speaks
    against is stored as ended: the visit's slots keep only what they showed last, so no later visit could tell.
  - **A last page at `7?`** is tried as each page it can be. Of two equally good places none is taken, and a number found so is never stored as certain. So in a shop of two pages, after a piece was taken out,
    the row that moved up to the first page asks until the last page is seen.
  - **More changes than a third of the rows known** mean a shop set up anew: a check then goes only to a row that is the one alike to it, then and now. A check without a slot
    needs that too, and that every page was seen, then and now, since its piece can be on one that was not. A visit from before slots were stored speaks by its listings.
  - It is worked out anew with each row read, so a check that no longer fits is gone, without an end. A hover wins over what was taken over in its slot.
  - **Measured on made-up shops only** (the item's review round 6): over 4 visits with all kinds of change, 3 to 13 of 100 rows hovered before ask again and up to 1.8 of 100 checks taken over have another
    piece's numbers; in shops that are often set up anew with every row alike, 11 to 20 of 100. The owner's records on the Mac hold 13 visits of a shop
    seen before, all from before the first hover.
- **While the database cannot be read,** since another program holds it, everything that needs no reading is drawn all the same: the marks, each row's recorded price, and prices worked out less than a minute ago. The
  panel says that the records cannot be read, also in the drawing in which that begins. A row whose prices could not be read has no `-` and no `market -`, and the panel no count of deals, since these would say that there are no
  records. One place knows it (`Store._ask`, through which every read goes): after a refusal every read fails at once for 10 seconds, and then the next one asks again. So the drawing waits for the lock once
  in 10 seconds, at most 5 seconds the first time and 1 second after that. A catch around each read would have waited at each. Nothing is kept from a read that failed, so all comes back by itself. A write asks the same place first, and what it could not write waits as before.
- **A database that is locked when the Market Analyzer starts** is waited out in the same way (2026-12-26): after the first 5 seconds the store refuses every read and write as above, and opens the file at the first try after the lock has ended. What was seen meanwhile is written
  then, and compared with the visits from before. Until then the whole run was kept in memory only, and lost at its end. That a shop was being stocked before the start is known only then too, so the first visit seen of such a shop counts no sale against the last shop. A file found damaged
  then is set aside as at a start. Only one that cannot be opened for another reason still leaves the run in memory. Work item `2026-12-23-market-analyzer-records-again-once-a-database-that-was-locked-at-its-start-is-free`.
- **Kept** in the table `checks` of the plugin's database, written with the visit, those that ended too, with its slot's number in
  the shop (`slot`, from 1), empty while that is not certain. An older database gets the column when it is opened. A check that is taken over is written with the later visit too, with its first time
  and sold or not as it is then: one piece, read once.
- **The slots** themselves are kept too, in the table `slots`, every row and not only equipment: for each slot that was in sight what it showed last (name, ID, price, bundle, count, sold; empty where it was never read), when
  (`seen`), whether its number is `certain`, and the time of the check that holds there (`read`), only of one hovered in that visit. Later visits are compared with it. A page that nobody looked at since a
  piece before it was taken out is left out, since its rows have moved up under other numbers, and so is one before a page whose rows moved up from its top: the piece can have been taken out there. An older
  LeafPeek leaves the table alone. How many pages the numbers were counted with stands in `visits.pages`, empty while not known.
- **In the player's own shop** a sale on the first page ends one part of the visit and begins the next. The finished part's check says for sale, as its listing does, also of a piece that sold in it on another page, and the
  next one's says sold. Only a piece that was cleared before the part ended stays sold there. A slot nobody hovered says for sale only when it was first seen sold once the next part had begun: of a sale before that, on another
  page, the next part may see nothing. So a sale past the first page has the time its part began, which can be hours before it.
- **On the web page** (decided 2026-12-23) "Shop open now" has the stats and enhancements left under each piece's name, or `not checked`. An item in full, where it needs a hover, has a column "Stats" and a table "Sold in the last 30 days", each with the pieces of one price group, and a table "Not checked" with all others.
  - Alike rows of one shop are one listing in the records. Each checked piece gets a line of its own, with its slot where the number is certain, and the others share one line that says how many they are.
    A piece that sold while its shop was open is in the records for sale and sold; the page has it as sold only.
  - **A sold piece is one line, however many visits saw it** (`sold.rs`, `Store.sold`). The rule is the fewest sales that explain all that was seen.
    A check is one piece in all visits of its shop. A row that was sold when it was hovered is a piece seen before where an earlier visit has a sold one with the same stats and slots left.
  - **A shop set up anew is another one,** whose sold rows count from nothing: another title or map, or more than 7 days without a visit, wrong dates left aside. One function says so for this and for the checks of earlier visits (`store.same_shop`).
  - **Pieces nobody hovered** are counted: each rise in how many sold rows of one price a shop shows is a sale. Fewer means that rows were cleared only when the visit read the whole list, or as far down as any
    visit before it, since rows only move up. Otherwise a page not looked at would make the same row a second sale when it is seen again. A last page whose number is not certain (`7?`) counts as the second, but says nothing where a
    visit before or after it shows that the shop had three pages.
  - **A checked piece takes the place of one such sale:** the newest that is not later than the first visit with its check as sold, and later than the last with it for sale. It has that sale's time, so a piece that was seen sold
    ten days ago and hovered today is not shown as sold today. Where the check's slot is certain, that slot says more: the first visit that shows the piece sold there, while the item's rows stand where they stood. The pieces last
    seen for sale choose first, since the fewest sales can be theirs. A piece that finds none is one more sale, which no later visit counts again.
  - **Where new rows go matters.** A rule that follows every sold row by its slot would lose a third fewer sales in made-up shops, but counts many twice when a seller's new row stands between the others and not last. So sold rows are
    counted, not followed, until play has shown where new rows go.
  - **How many lines:** a table has at most 10 in the item opened last and 5 in the others. When the page holds more than 17,200 letters or 1,410 entries (18,000 and 1,450 until the card on the Overview needed 800 and 40 of them), it is cut to 5 in all, then 3, then 3 in the last item alone, then to a line in place of each item, with nothing read again, since the host refuses a drawing of more than 20,000 or 1,500 whole.
  - **Known limits:** an open visit is written every 10 seconds, so an item in full says what "Shop open now" says up to 10 seconds later.
- **Covered rows on the web page** (decided 2026-12-24) stay in "Shop open now" by `RememberedShop` (8.4), and each row's slot, check and open details go by its page alone. Once a row was
  covered for a second, or at once where its page was left, its name and price have the look's `remembered` and "covered now", then "10 s ago", stands below the price: there no row gets higher. A bundle, which has its own words
  there, has the tone, and the words when pointed at. The deal's chip keeps its colour. The labels on the game are unmarked. They go by the stricter `covered.remember`, and take from this memory only what is certain (`main._from_page`). Nothing stored comes from either.
- **Colours:** `canopy` on the look's `unknown`, on its `warning` for `could not read`, and a sold row's own colours on a sold row. The mark is the first label
  of its row and stays over an open description, as all labels do (2026-12-25).
  With the mouse on the first row no row may be read at all. The rows keep their labels then too, as long as the scroll bar is read whole and says the same as before
  (`main._all_covered`; the shared rule in `leafpeek.helpers.covered` wants a row that is read). The overlay's switch "Checks" hides marks and hints; checks are made all the same.
- **Known limit:** a window over the hovered row, with every row well above it still read, that showed a piece of the row's name just there: its stats are tied to
  the row if the window goes within the 3 seconds.

Work item `2026-12-22-market-analyzer-the-overlay-marks-shop-rows-whose-stats-need-a-hover`.

**Price groups of equipment** (asked by the owner on 2026-12-22, decided 2026-12-23). Pieces of one name differ in price by up to 26 times for one point of a stat. So a price of equipment that
needs a hover counts only among pieces of the same **price group**: the item, the total of each of its primary stats, and the enhancements left (`groups.rs`).

- **Primary stats** are on one list in the plugin, by the Type a description shows, as the owner gave it: STR, DEX, INT, LUK, Critical Rate and Critical Damage for all armor; also Speed and Jump for shoes, Accuracy for hats, and
  Weapon Def. and Accuracy for shields; Magic Attack for wands and staves; Weapon Attack for every other weapon. All other stats change no price. Accuracy on gloves and Evasion on shoes are not on it, though each
  made a piece about twice as dear, until the owner decides otherwise.
- **Gloves also have Weapon Attack and Magic Attack** (the owner, 2026-12-31). Scrolls add both to gloves, and gloves with 10 attack shared one value with gloves that had none. The two stand first in the names of their groups: `10 attack, crit 1, 0 left`. In the
  other order, `crit 1, 10 attack` could be misread. Gloves have more groups since then, so fewer of them have a value.
- **Nothing of a group is stored.** The stats a hover read are, so a changed list regroups everything already read. A stat that a description does not show is 0, since the reader gives numbers only when it read every line.
- **Every row is still recorded, and only checked ones count.** Not recorded, a price would be lost for good. What sold and what is for sale is decided for the whole item first, by the rule of the page's two
  tables (`prices.pieces`), and the group only sorts that. So a shop's newest visit that had the item comes before the group: what it showed before, with other stats, is no price any more.
- **30 days** (`prices.EQUIPMENT_DAYS`), or the player's `lookback_days` where that is more (its setting ends at 30 today): in 7 no group of the first records was seen in 3 shops. So each value says how old its newest price is, from one day on.
- **Fewer than 3 shops make no value and no percent,** but this is the usual case. So the row shows what there is, with its number: `1 shop sold 241K`, and in the player's own shop also `2 shops list 320K-410K`.
- **The group's name** stands where the mark stood until the group has a sold value, in every shop, so the player sees that the hover worked and what a listed value is for: the primary totals and what is left, `71 attack, 0 left`. Only the piece with every
  standard primary stat and all enhancements left is `clean, average`. Where room is short only the totals that are not standard stay (`DEX 6, 7 left`), never less, or two groups would look alike. A piece whose standard one
  has no primary stat is `average, 0 left`, since `0 left` alone would read as the shop's stock.
- **A second line** beside any other piece says what a clean, average one goes for: `clean, average: sold 15,000, 3d ago`. A row not checked does not get it, since beside unknown stats it would invite the wrong comparison. In
  the player's own shop both values of the piece's own group come before it. The percent never stands alone above it, since it would seem to compare with that price.
- **What gives way** where room is short: the age, the row's own price, the longer name, `sold -` in the player's own shop, the name; last the group's prices and the percent. A name that is shorter than the
  group's prices stands alone where they do not fit. The second line is there only where two lines fit.
- **One check for each row,** found once for each drawing (`Checks.held`), gives name, prices and percent, so that they are never of two groups. A check whose sold piece is gone from its slot is nobody's.
- **Cosmetic pieces,** which take no scrolls and have no record in the equipment table, need no hover and are priced by their name as any other item, with the own last price. A name that needs a hover goes by its group also where another
  item shares it (Hero's Gladius). Blue Moon, a top and an earring, has its group by what the check read.
- **On the web page** (`page.rs`; decided and built 2026-12-23) the list and the search have one row for each name, with the prices of its clean, average piece alone. **An item's details open on that piece everywhere,** also from a row of
  "Shop open now" that shows a piece with other stats (the owner: "Only upon clicking an item and tweaking the stats").
  - **Another piece is set** in one of two tables: "Prices by stats" has a line for each group that was seen, and "Or change one number" the next lower and higher number that was seen of each stat. Below each
    button stands the price it leads to. A number that was never seen cannot be set.
  - **Everything there follows:** the figures, the chart, who lists such a piece and which were sold, each with all its stats. Without a checked price there are dashes and a sentence that says so, never a mixed price.
  - **What is set** (`Page.chosen`) is kept by the item's name; in "Shop open now" by the seller, the item and the slot's number, or the place in sight while that number is not certain, and it goes along when the number is known. The
    button back, a new search and a new start of LeafPeek undo it.
  - **"Not checked"** holds the item's other rows, at most 5 of them, and says how many there are and that they count for no price. A row whose stats fit no piece of its name is there too, and says so.
  - **"Shop open now"** has each row's own group's value and percent, as on the game, or its few prices, or why there is none. "Newest listings" names each row's group.
  - **Of how many days:** the lowest price has its own age from one day on, the chart's two values are called "Sold, 30 days" and "Listed, 30 days", since its points are of 7, and a line below the list says which prices are of 7 days and which of 30.
  - **Read once:** an item's records are read once for the list and all its pieces (`prices.checked`), until a seller who ever had the item is written (`Store.written_of`), and for a minute at most. So a click reads none of them, and a
    shop's write only those of its own items. What the page shows is never older than two minutes: a section stands for a minute too. With 1,100 recorded visits a click takes 9 ms and the page after a write 20 ms; in a made-up year of
    36,500 visits 0.41 and 0.77 seconds. Once a minute all items in sight are read, which takes 44 ms and 1.04 seconds, since `Store.sold` reads all visits of a shop for each piece of equipment in the list.
- **The clean price** of the verdict and of `leafpeek price` is not from a group.
- **Known limits:** few values at first, and fewest for shields. A piece in a shop that nobody opens again counts as listed for 30 days. The six items of a page are read when a shop
  is opened, and again once a minute or when another shop was written: about 25 ms with 1,100 recorded visits, but half a second in a made-up year of 36,500, mostly since `Store.sold` reads all visits of
  the item's sellers. The writes of the open shop itself, every 10 seconds, ask for no new reading, since its own prices are left out beside its rows.

Work item `2026-12-19-market-analyzer-record-the-price-of-a-piece-of-equipment-only-after-its-stats-and-upgrade-slots-were-read`.

**The Development plugin** (decided 2026-12-10) is for LeafPeek's developers, not players. `leafpeek run` finds it only when started
with `LEAFPEEK_DEVELOPMENT=1` (read once, at start; another value is warned about in the core's log) and only when the program itself
lies in a copy of the repository, whose `tasks/` folder it needs. The program that players download holds the plugin's code too, but
lies in no such copy, so there the setting turns nothing on and the core's log says why (`rust/leafpeek/tests/run.rs`:
`a_program_that_lies_in_no_copy_of_the_repository_has_no_development_mode`). Somebody who puts the program into a copy of the repository can turn it on. It
shows the collection tasks in the repository's `tasks/` folder that fit where the game's pictures come from, one at a time, and asks the host to record or capture for them
(docs/recordings.md, "Collection tasks"). For that the protocol has two more messages, honoured **only for this plugin**: `collect`
(plugin to host: `task`, `kind` `capture`, `record` with `seconds` from 1 to 600, or `stop`; with `capture` and `record`, `amount`,
the task file's, from 1 to 50, without which the request is refused) and `collected` (host to plugin: `task`,
`kind`, `status` `started`, `saved`, `refused` or `failed`, `name`, `text`), and its `hello` gains `tasks_folder`, the absolute path
of `<data folder>/tasks`, and, when its frame input can tell, `pictures_from` (`mac` or `windows`: the computer the game's
pictures come from, so the plugin shows only the tasks for it, and counts the others; decided 2026-12-12). The plugin reads no disk
(decided 2026-12-31, so that it can be the same one in a browser): the host tells it of the tasks in a third message, `tasks`, when it asks with `collect` and `kind` `tasks`, which it does at each
start, and right after every `collected` but a `stop`'s. It is made from the disk on a thread of its own (`rust/host/src/collecting/board.rs`) and holds `folder` and `missing` (the task files' folder, and
whether there is none), `pictures` (`exact`, or `browser` when they come through a browser's screen sharing), `collects` and `why` (whether anything can be saved, else the reason), `tasks` (each with its task file's fields, `count`, and `newest`, the newest result's `name` and `about`, or
null), `problems` (a sentence for each wrong task file) and `leftovers` (folders of results without a task file). Between a `collected` and its `tasks` the panel offers no Discard Last.
One program alone collects into a data folder, since two could give two results the same number: it holds `tasks/collecting.lock` there. Another one, or one on a disk without locks, refuses every
request that would write something and says so in `why`; it looks again at each start of the plugin. The system frees the lock when its holder ends in any way, and the file stays. The collector also appends one line of JSON to `<data folder>/tasks/events.jsonl` for each result
of a `capture` or `record` (saved, failed or refused), one for each discard, and one when a task's count of results reaches its
amount (again only after a discard took it below), so that
agents can watch it (decided 2026-12-11; docs/recordings.md, "Watching for results"); a failure to write it is warned about once
and never stops a recording. The host gives leave to collect, through a field of the manifest that no `plugin.yaml` can set, only to a
plugin found in `leafpeek/devtools/` while it has a collector (`rust/host/src/collecting/mod.rs`); a `collect` from any other plugin is
dropped, with one warning per run in the core's log. Only this plugin, because whole frames show other players' names and chat
(14.5), a plugin that could save pictures at will could fill the disk, and frames for plugins come later. It sends `stop` when it
starts, so that a task recording left by a run of it that crashed ends. The host also ends any task recording when a run of this
plugin ends while LeafPeek runs, turned off or crashed (`Running._forget`), so that none goes on to its longest with no panel to
stop it; it is then saved as usual. A task recording that fails part way keeps the pictures written before the failure, as a
moment recording does, is counted by the panel once it holds a picture, and is named with its folder in the core's log.
`leafpeek host-process` never looks for it.
**In a web page of a site that runs on the developer's own computer** (decided 2026-12-31) the plugin is there too, in a reader that is made only for development (docs/browser-reader.md). The page saves nothing: its program (`rust/web/src/development.rs`) hands each request out with the picture that was read
last, a worker of its own sends it to the site, and the site has the program `leafpeek-keeper` (`rust/keeper/`) save it, with the same collector and into the same folders as `leafpeek run`. Why in this way: a page cannot write there itself, and the developer's agents need one place and one kind of files. The
right to collect stays with LeafPeek's own plugin when a file stands in for it. The files that players get hold none of this, which three tests look for. Such a page makes no recordings: at ten pictures a second they are too much to send.
Its panel also has **Discard Last** (decided 2026-12-13; docs/recordings.md, "Collection tasks"): after a confirmation, the
plugin sends `collect` with `kind` `discard`, the task, `name` (its newest result) and `amount`, and the collector moves that
result into `<data folder>/tasks/<task>/discarded/`, where it is never counted and its number never given again, adds a
`discard` line to `tasks/events.jsonl`, and answers `collected` with `status` `discarded`, `refused` or `failed`. LeafPeek never
deletes a result. The host moves it, not the plugin, since the host is the only writer of results and of the events file and
alone knows which results are still being written; and it does so on a thread of its own, one at a time, as for a report,
so that a move retried on a Windows lock does not stop the host reading the plugin, which would stall the plugin near the
time after which it is ended as hung. While a discard of a task is being done, a capture or
recording of that task is refused, and a discard is refused while any result of its task is being written, so that no
result is saved during the move and the count a `complete` line reports is never one a failed move made false (decided
2026-12-14). A minimum length for recordings was not built: Discard covers
both an accidental short recording and one that shows the wrong thing. `leafpeek recording task-folders` lists the folders in
`<data folder>/tasks/` with the space each would free, and marks those with no task file in the checkout it reads (matched
without regard to case, as the Mac's and Windows' disks are); the panel counts them in one row.
Its panel also has a **Report** menu (decided 2026-12-13; docs/recordings.md, "Reports"): Report, Unrecognized element (or Hover not counted), then
what was not recognized, and after a 5-second countdown the plugin sends `collect` with `kind` `report`, `about` (the kind's
id) and `readers` (the readers it concerns), and no task. The collector saves the engine's newest picture, at most 2 seconds
old, as a recording of one picture in `<data folder>/reports/`, with `readings.json`: everything read from that same picture,
and other players' words withheld (14.5); since 2026-12-26 also why the Market Analyzer made no check (`report` in its drawing, beside `data`): only from LeafPeek's own plugins, and only fixed codes, numbers and yes or no, so that no player's name can come in by it; it adds a `report` line to `tasks/events.jsonl` and answers `collected` with `kind`
`report`. For this the engine keeps its newest picture with what was read from it (`Engine(keep_last_picture=True)`, held
privately for the collector and never given to plugins), and only when the host has a collector, that is in development
mode. In the same mode the engine keeps samples of the bold name letters (`Engine(keep_samples=FOLDER)`,
`rust/engine/src/samples.rs`; section 9): on the windows set, when a description's name is `unreadable` but the row under
the mouse names its item, the name line's exact-white ink alone, as a black-and-white picture, with the row's text and the
names it can be, in `<data folder>/samples/bold14/`, when the frame before showed the same line over the same text, and not
from a browser's pictures; once per line and names, at most 500, kept until a person deletes them. A sample that cannot be
read is skipped and logged; its description is written under another name and renamed, so a crash never leaves half of one.
When a sample cannot be written (an OSError: the data folder is full or cannot be written), it is said once in the log and no
more samples of that size are tried until LeafPeek starts again, so a broken folder does not start a writing thread every
frame; any other error is a defect, logged, and samples go on being kept.
The owner does nothing for it; an agent runs `cargo dev description-font` over that folder (docs/recordings.md). The owner asked for the menu under the Debugger; it is in this plugin instead, since both are shown only to the
developer and this one already has the leave to collect, the countdown and the events file, so no second leave or messages
were needed.
The panel waits for each `collected` only for a time (decided 2026-12-14; docs/recordings.md, "Collection tasks"): 30 seconds
for a capture and for a recording to start, a recording's longest time and then as long again, at least 2 minutes, for its
`saved` (pictures queue with no limit while it runs), and 60 seconds for a report or a discard. Then it shows a red line,
`No answer from LeafPeek …`, saying what to check, and gives its buttons back; a later answer is still shown and counted. It
matches an answer to its waiting state by the request's `number` alone, which the plugin gives each request and every answer to it repeats (decided 2026-12-31; until then by kind, task and result name).
The numbers count up from one drawn anew each time that the plugin's program starts, so an answer to a request of an earlier run is shown and ends no wait.

`leafpeek run` is the program that a developer runs on their own computer, much like RuneLite's client (section 16.2). Until version 0.4.0 it was for players too.
It runs an engine with local capture (receiving a frame stream is **planned, not built**, milestone 4) and manages plugins while
it runs:

- **install** a plugin from a folder that the user names, **remove** it, and **list** them (**planned, not built**, milestone 3);
- **start, stop and restart** plugins at any time, without restarting the engine or other plugins;
- **restart** a plugin that crashes (one that a page shuts in by other rules: "The view waits for plugins that run shut in", below), waiting longer after each crash, and stop trying after 5 crashes in 10
  minutes, which the view shows as that plugin's problem (built for plugins: when a plugin ends, however it ends, the programs it started in its
  process group end with it; on Windows, in its job object, which also ends them if LeafPeek itself is ended; a program leaves
  either only on purpose, in a session of its own or with breakaway; plugins never get console control events, section 5);
- keep **each plugin's log** separately (built: the core's log is `logs/core.log` in the host's folder and each plugin's is
  `logs/plugins/<name>.log`, every line with its time, each kept to `log_file_kb` with `log_files_kept` older parts, and none
  keeps other players' names or chat; docs/plugins.md, "Logs");
- **check first** (`Host(checking=True)`, `leafpeek host-process --checking`): the pictures are read and every plugin is held off until
  `begin()`, or the message `S`. All are then subscribed to events before the first program starts, so none misses one;
- **hide the computer from a player who is not at it** (`Host(hide_computer=True)`, always in `leafpeek host-process`): one object
  (`rust/overlay/src/hide.rs`) cleans every line of the logs, the view's notices and problems, the texts of the plugins' panels and the problems told to
  plugins. Folders LeafPeek knows are written by name. They are looked for in the text and in copies of it with the codes of web addresses and of JSON
  decoded, so that no pattern has to list what a code can put beside a path. In a plugin's own lines and panel that is all; other paths in LeafPeek's own lines keep their last part, which is a second net and no promise. Only the start of a long text is read, since no other thread runs meanwhile. Standard error stays whole;
- show **each plugin's settings**, built from the settings the plugin declares in its manifest: the web page does, and the
  overlay's settings window opens the file. Changing them in that window is **planned, not built** (work item
  `2026-12-15-the-new-settings-window-switches-per-plugin-and-on-off-and-number-settings-changed-in-the-window`);
- the same for **extensions** (section 12.6; **planned, not built**, milestone 3).

**LeafPeek's own controls on the page** (decided 2026-12-21; `rust/overlay/src/own_controls.rs`, `docs/displays.md`, "LeafPeek's own
controls"). The page can capture, open the captures, logs and settings files, and shut LeafPeek down.

- **They belong to the program, not to the host.** `leafpeek run` and `leafpeek browser-app` give them to the page's server. A host inside
  another program, and so the hosted server, has none of them without doing anything.
- **Only a connection from this computer may use them**, told from the address the system gives for the connection and never from a
  header, besides the checks of `Host` and `Origin` that every message passes. Another computer at home could not start LeafPeek again,
  and a folder would open where nobody looks.
- **So nothing may forward the page's connections on this computer.** A program here that passes on connections from elsewhere, such as
  a proxy that gives a home page HTTPS, would make every computer at home count as this one. Whoever builds one must first give these
  controls another way to tell.
- **A message never names a path**, and its owner is compared with the host's own plugins before anything is looked up.
- **No secret in the page's address.** It would protect only against another person's account on the same computer, and the player would
  have to open the printed address each time. Another program of the player's own can already do all of this without the page.
- **Ending goes in one order in both programs**: from the moment it is asked every message is refused, then the host stops, and only
  then does the page's server close. So no message is taken and lost, and every open page learns why LeafPeek ends.
- **A capture from the page has a note of its own** ("saved with Capture on LeafPeek's web page"), and counts for `screenshots_kept` like
  the overlay's.

`leafpeek run` stops gracefully, as with Shut down on the page's Controls or in the settings window (which is there only with `--overlay`), when Ctrl+C is pressed in its console or another program asks
it to stop: `SIGTERM` on a Mac, `CTRL_BREAK_EVENT` on Windows (`leafpeek.platform.stop_requests()`). The first request also
puts back the system's default handling, so a second one ends it at once: a `leafpeek run` that hangs while stopping can still
be ended from its console. After Shut down on the page or in the settings window, no request has been made yet: the first Ctrl+C is
only noted, and the second ends it. `leafpeek browser-app` does the same. Once stopped, requests are ignored, unless the console has said by then that Ctrl+C ends LeafPeek (below).

**How long the end takes** (LeafPeek in Rust, decided 2026-12-27). It has no limit of its own: LeafPeek ends when all that it has taken is on the disk, since the program's end would cut a recording off.

- **After 2 seconds the console says so,** counted from the first step of the end, and Ctrl+C then ends LeafPeek at once. This is the one limit that always holds. It is said on a thread of its own that needs neither
  the log nor the disk, so it comes also when both hang. It names the recordings while any are written, since those would be cut off.
- **Before the recordings** each step has a limit, so on a healthy computer all of them take about 25 seconds at the very most, and usually less than one: 5 for the host's own step, 5 for a task's report, 2 for all plugins, 1 for the
  settings files, 10 for the recordings while the engine stops, and about 2 for the engine. A plugin that the system cannot end costs up to 7 more. A disk that hangs in the middle of a write, the log's too, holds up any of them for as long as it hangs.
- **Then LeafPeek waits for the recordings** without a limit, and closes the log after them.
- **Nothing is taken any more from the first step on:** the host refuses each message with "LeafPeek is shutting down.", and does what it took before.
- **After a closed console window,** and when the player logs off or shuts Windows down, Windows itself ends LeafPeek after about 5 seconds, so the waits are shorter, and nothing is said. This holds also when it comes while LeafPeek
  stops already, and after Ctrl+C was given back.

Each plugin has a small **manifest**, `plugin.yaml`: its `title` and `short_title`, the `command` that starts it, the `events`
it gets, whether it is `on` at first, and its `settings` (each with a name, type, default and description). Its name is its
folder's. The host starts the command in that folder.

**What follows every picture** (decided 2026-12-28, section 5.5, work item `2026-12-28-the-setting-for-pictures-a-second-goes-higher-and-1-reads-as-fast-as-possible`). Plugins get looks alone. Two things go faster:

- **`every_picture: true`** in `plugin.yaml` is for a plugin that only shows something. It gets the message `now` in place of `state`, never both, with each new picture. In the kit `now` has a type of its own, which a function that takes a `State` refuses. Only the Debugger asks for it.
  Any plugin may ask for it (decided 2026-12-29, built 2026-12-30): it gives nobody more than the looks do, only sooner, and in a browser each picture is a look already. Until then a plugin of somebody else was refused for it.
- **`follows`** on a shape says which row of a player's shop, or which description, it belongs to, and from which look it was made. The Market Analyzer draws from looks, and the host moves its shapes with each picture (`rust/host/src/following.rs`). Displays get them in their places and never see `follows`.
  Every plugin may use it (decided 2026-12-29, work item `2026-12-29-the-overlay-only-draws-what-a-fixed-checked-description-says-and-tells-the-plugin-what-was-clicked`); until then only LeafPeek's own could.
  It tells a plugin nothing new: the host moves the shape, and the plugin does not learn where to.
- **In doubt a label is hidden,** since a player could buy by one that stands at the wrong item. It moves with its window. It goes to another place in the list only where at least three rows, its own among them, went the same way and nothing speaks against it.
  Once the list has surely moved and the row is not found again, the label goes at once. Where nothing shows that the list has not moved, or only the label's own row reads as something else, it goes with the second such picture, so that one misreading does not make it blink. It comes back as soon as its row reads again. That the row does not read is no sign that it is the old one: once something else was read there, only the row itself brings the label back, also in later looks.
- **A row that just came into sight** needs its price first, so its label comes with the next look.
- **The lines beside a description** go with its box, and are hidden once another item's description stands there, or one that reads just the same but can be of another row at another price, since the box or the list moved under the mouse.

**Whom a plugin has to be trusted by** (changed 2026-12-29). For players, plugins run in the browser, shut in: none reaches their computer, the network or another plugin's data, and one that did not come with
LeafPeek is marked "file". What such a plugin shows can still be wrong. How plugins of others are looked at before players get them belongs to the item that lets them onto the official site, which is not built. In local
development the host runs what the developer adds, with the developer's own rights on their computer. A web application that embeds engines (12.2) does not need the host at all.

**The parts and where they run** (decided 2026-12-03). The core, the plugins and the displays are separate parts that exchange JSON messages. Only the overlay has to run on the computer with the game, and it is optional. A page and an overlay can be used at the same time. One core and its plugins serve one player and one
game. Consent, accounts and privacy are up to whoever makes a site. `docs/displays.md` says how to build one.

**Two ways to run LeafPeek** (decided by the owner, 2026-12-29, for security and simplicity). The same core and plugins run in each:

| | The browser reads | All local |
|---|---|---|
| **For** | players | developers |
| **On the player's computer** | nothing to install; `leafpeek-overlay`, for drawings on the game | the program `leafpeek`, built from the source |
| **Takes the pictures** | the browser, by screen sharing | LeafPeek itself |
| **The core and the plugins run** | in a worker of a web page, compiled to WebAssembly (`DrivenHost`, below) | in the program |
| **Saved data** | in the browser | in the data folder |
| **On a server** | nothing of LeafPeek: it gives out the files | nothing |

- **Why:** some people were worried about running software on their computer. A program that takes pictures of the screen asks for much trust, and on a Mac for a permission that every other program in the Terminal then has too.
- **No longer for players:** `leafpeek run`, whose last version given out is 0.4.0, and a server that reads the players' pictures. This ends the ways "Server only", "Local overlay only" and "All local" for players, decided on 2026-12-15 and 2026-12-22.
- **The official web app** works by the first way. It gets a picture only when a player adds one to a problem report.
- **The overlay** draws what such a page reads when both run on the same computer and the player has joined them once (decided 2026-12-23). Nothing of it goes through the server. It is a program of its own since 2026-12-30: with one program for everything, a player who wanted only the overlay had to trust all of it.
  Up to 0.4.0 it could also draw views from standard input, for a host on a server. Nobody used that, and it is gone.
- **Why a program and not the browser's own small window** (Document Picture-in-Picture): that window cannot be see-through, a page cannot lay it on the game, and it takes clicks. So it could show cards, and never a mark on a shop's row.
- **Less is read** from a browser's pictures than from LeafPeek's own ([compatibility.md](compatibility.md)), and the player has to choose the game's window anew each time: no browser lets a page keep that.

**The local web app** is prebuilt and served by `leafpeek run` with no Node (since 2026-12-16 the page is always served, and `--page` is no longer needed). It is built in the repository with `npm run build:app` into `leafpeek/host/web/app/` and committed, with `built-from.json` holding the hash of every
input (the files Git tracks under `web/library/` and `web/local-app/`, and the root's `package.json` and `package-lock.json`) and every output. A test fails, naming that command, when the build is older than its sources, and the server reads that list on each load of the page, so a rebuild shows on the next reload (decided 2026-12-16, web redesign part 3).

**The web library and the workspace** (decided 2026-12-16, web redesign part 1). The web code is an npm workspace rooted at
the repository's root (`package.json`, one committed `package-lock.json`, Node 24 as `.nvmrc` says), and
everything in it belongs to the library or, in `plugins/`, to LeafPeek's own plugins that are written with the plugin kit. Its package `@leafpeek/web` in `web/library/` holds everything that the
local web app shows, for any other web app to show too: one React component for each UI part, the lenient reader and the value formats in
TypeScript (giving exactly the shared cases in `tests/ui_parts/`), and the `Connection` seam, through which a page gets the
newest view, its state (connecting, connected, reconnecting, lost, or no game shared) and a way to send. `PollingConnection` asks the
host's `/view` (50 ms after each answer; 200 once every answer was the same for 2 seconds; a second while the last view's text is over 300,000 bytes) and posts to
`/send`; another web app can write its own, over a WebSocket for example. The library is compiled by `tsc` to
`dist/` (not committed), keeps React as a peer dependency and `"use client"` on its stateful modules, imports no style sheet
and touches no browser global when a module loads, so both a Vite app and Next.js import it as it is. `panels.json` lists the
eleven panels and the view's `areas` keys that stand for each, checked by a test in Rust against the built-in readers.
**An app in which a game first has to be shared** (decided 2026-12-22): its connection says `not_shared`, and `App` draws the whole shell with a sentence on each page. An
empty view would have said that pictures are awaited. One kind of page is drawn all the same (decided 2026-12-31): that of a plugin whose entry in the view says `without_game`, as the Market Analyzer's does, so that a
player can look up a price with the game closed. Only a reader made with `looking` gives such a view. It opens what the browser keeps, takes no share, and holds back every plugin but LeafPeek's own that say `without_game: true` in
their manifest. It is a reader of its own, and not the one that later reads the game: a plugin that ran already would get the pictures of the check, and record a shop before the player has pressed Start. `App` also draws a page of the app's own, given as its children with no route, so that such an app needs no second
sidebar. The local app uses neither ([displays.md](displays.md) says how).
`web/next-check/`, a Next.js application of one page, proves Next.js builds a page that imports the library
(`npm run check:next`). Playing needs no Node, and neither do the tests in Rust, but for those that start a plugin's file. The narrowest window the pages are meant for is 700 px wide
(decided 2026-12-18): at that width no page scrolls sideways.

**The share kit** (`@leafpeek/web/share`, in `web/library/src/share/`; decided 2026-12-23) lets a page in the browser get the pictures of a window that the player chooses.
What it asks of the browser and what it never does stands at the top of `share.ts`; how a page uses it, in [displays.md](displays.md).

- **Two halves:** `chooseWindow` on the page, and `NewestPicture` in the worker, which reads every picture and keeps the newest. So all code that reads the shared stream is in the kit.
- **An entry of its own,** without React, so a worker can import it.
- **The end is a promise** that is settled once, whatever ended the share, so a page cannot miss it. The browser does not say whether the player stopped the share or the window was closed.
- **It says what it knows and guesses nothing:** each picture's size, the kind of share, and the screen's scale if the browser tells it. All three can change during a share.
  A window's picture holds its title bar; the kit neither cuts nor mentions it.
- **The pace is the reader's.** The kit always asks for 10 pictures a second, since Chrome gave 1.5 when asked for two.
- **The page stays in front** after the choice, as in the first trial, because the check of what is read comes next.
- **Turned down:** a way for browsers without `MediaStreamTrackProcessor` on the page. It would double the code to review, for browsers in which LeafPeek was never seen working.

**The page's end of the overlay's connection** (`@leafpeek/web/overlay`, in `web/library/src/overlay/`; decided 2026-12-23) lets a page that reads the game in the browser draw on it through `leafpeek-overlay`.
The messages and the proofs are in [displays.md](displays.md), "The overlay for a page in your browser".

- **Only the port can be chosen,** never the address: it connects to 127.0.0.1 and nowhere else.
- **Another program at the port gets random bytes and no more,** since the overlay proves itself first. The secret is turned at once into a key that the browser does not give back to any script.
- **It leaves out what the overlay does not draw,** and does not pick what it draws. So a key that a later overlay needs is not forgotten here.
- **An older overlay gets what it knows** (decided 2026-12-29). Both ends say the version of the description of what can be drawn: the overlay in `joined`, the core in each view. `web/library/src/overlay/older.ts` leaves out what is newer, by the written
  list `elements.ts`, and names no element itself.
  - **Leaving out never changes the meaning of what stays** (decided 2026-12-30). Only what the description calls harmless is left out alone. Else the notice stands in the place of the whole part, and a shape goes whole, since "744K" in the place of "about 744K" is worse than nothing.
  - **At most 20 notices stand in one panel** (decided 2026-12-30). Many newer parts whose groups differ in turn would each have one, and the overlay would refuse the drawing for its length. Past 20 a newer part is left out without a notice.
  - **How to make version 2:** in `elements.json` raise `version`, and give each new element, field and word `since` 2. A field or word that comes to something older also says `without`: `harmless`, or `the part goes`, which is right when in doubt. Then run `cargo dev elements`, and write the print
    that it names for version 2 into `prints`.
  - **The command refuses what an older overlay would refuse:** a changed or loosened thing of a released version, a raised limit, and a new word in the frame of a view. Each of the last two needs a change of `older.ts` first.
  - **A loosened rule between two fields is not found by the command,** which knows rules only by their names. `tests/node/older-overlay.test.mjs` shows with a made-up version 2 how to try one: what goes through `older.ts` is given to the overlay's own check.
- **What a view says is compared as it is sent,** without the ages of values, so a game that stands still costs one short message a look.
- **It never brings up the browser's question by itself.** That takes the player's press.
- **It says "blocked" only when the browser does.** A question closed with X looks the same to a page as a program that does not run, so one sentence covers both.

**LeafPeek's reader in a web page** (`@leafpeek/web/reader`, in `web/library/src/reader/`; decided 2026-12-23) runs `DrivenHost` in a worker of the page, as a program compiled for the browser. In version 0.3 that was Python; since 0.4 it is LeafPeek's own code in Rust.
How a page uses it is in [displays.md](displays.md), and its files are in [browser-reader.md](browser-reader.md).

- **The program's side is small** (`rust/host/src/in_browser.rs`) and runs on a computer too, where its tests are. Only plain values and JSON text pass between it and the worker, so nothing in its memory has to be freed from outside.
- **The pace:** a picture is due a second divided by the player's `pictures_per_second`, of which 5 is the most here, after the last one was due, but not before the reader has rested for half the time of its last look. The rest leaves the computer some time, and during it the pictures that
  waited while the reader read all arrive. Without it the oldest of them was read next. An arriving picture wakes the reader; a timer alone would not do, since browsers slow the timers of a hidden page.
- **A slow computer is told by the usual time for a new picture,** not by how many were read. Otherwise a window that stands still would look like one.
- **The title bar is not cut.** The browser does not say how high it is and the picture's size cannot tell, while the readers find each panel wherever it lies.
- **A page can check before the plugins start** (`{ checking: true }`, then `begin()`): it is the host's own checking ("check first", above). The view has the map's name for it, beside the status bar's values.
- **The log reaches the page through the worker's console:** the worker puts a function around `console.log`, `warn` and `error`, so the program's lines and its own come through one place. The page keeps the last 2,000 (`lines()`), also when the reader has failed.
- **One reader of a browser holds a player's data** (`keep`, `hold.ts`). The reader's worker holds a Web Lock for as long as it lives, so whatever ends the worker frees the lock, and no page has to tidy up. The host is made only once the lock is held.
  - **The program is loaded only then too.** With the large files of version 0.3 this was needed: of two downloads of one large file at once, Chromium breaks one off when the file does not fit into its cache (`net::ERR_CACHE_WRITE_FAILURE`; seen each time in a browser context that keeps its cache in memory). When two tabs shared at once, that was the winner's in every second trial. A free lock costs no time.
  - **Nobody takes the lock by force** (the browser's `steal`): the reader that lost it would go on, and write over what the new one saves.
  - **The holder is asked instead** (`take()`; decided 2026-12-23), over a channel between the tabs that knows two words, "let go" and "mine". Its worker hears that itself, also while its page is hidden. It ends LeafPeek, saves, and frees the lock only when the save is confirmed. When the save fails or hangs, it keeps the lock, and the player decides.
    - **Only one asks at a time,** which a second lock decides (`leafpeek-asks:<part>`). With messages alone two that ask at once could both give way.
    - **"mine" is said once its sender can hear.** One that asked too early to be heard asks again then, so no asking is lost.
    - **The one that asks loads LeafPeek first,** and asks when it needs only the part. So the other one reads on meanwhile, and nothing has ended if the loading fails.
  - **A reader waits 5 seconds before it says that another one has the lock,** since a worker that is ended in the middle of an endless loop frees it only after 2 (measured in Chromium on a Mac and in Edge on Windows).
- **What it keeps** (`keeping.ts`, `store.ts`; decided 2026-12-23): LeafPeek's files lie in memory, and the reader copies them into IndexedDB between two steps of the host. Then no plugin runs, so the files fit together.
  - **A file above 64 KB lies there in parts of 4,096 bytes, and a save writes only the parts whose bytes changed** (decided 2026-12-30, work item `2026-12-30-leafpeek-in-the-browser-saves-only-the-changed-parts-of-a-large-file-so-that-a-full-market-analyzer-database`). 4,096 bytes are SQLite's page, so nothing beside the changed pages is written.
    - **Before, each file was one value.** Chromium refuses most values above some 133 MB, and then nothing at all was saved, not even the settings. Now LeafPeek's own limits are reached: 180,000,000 bytes for records, and 220,000,000 bytes and 2,200 files for everything of LeafPeek's own ("One store that is full", below).
    - **The keys:** a path for a file of at most 64 KB, which is one value as before; a path and a number for a part. A path with a value of its own is read as that value, so what 0.4.0 kept opens as it lies. A file changes its form when it is next written, in the same transaction.
    - **A file in parts is whole** when its parts are numbered from 0 without a gap, each has the length that the listed size asks for, and there is none more.
  - **LeafPeek's folder in memory counts its changes** (`rust/files/src/memory.rs`). The counter goes up first, and the change gets the number that it then has. Each part has the number of the change that last gave it other bytes, and each file the number of its last change of any kind and of the one that brought it to its path.
    - **The file's own two numbers are needed too:** a cut at the end of a part, an emptied file and a new name change no part.
    - **A write compares the bytes,** so a plugin that writes its whole database again costs only its real changes.
    - **What counts as saved is the number that the folder had when the save was taken,** and not the one at its end: LeafPeek goes on while the browser writes. After a fault a new program counts from the beginning, so everything is written once more.
  - **What a save puts into a copy** depends on what lies in it:

    | The copy | What it gets |
    |---|---|
    | has the last confirmed save, and the file in parts | the changed parts |
    | has the last confirmed save, and the file as one value of 0.4.0's | all parts of the file, from LeafPeek's folder. The old value is not read |
    | is behind | every file whole: what the other copy holds, with the waiting changes over it. The changed parts alone would leave out what it missed before |

  - **Files lie in memory in pieces of 64 KB,** and go in and out at most 1 MB at a time. A file that grows moves nothing and leaves no hole; a program in the browser never gives memory back. A file that comes in lies beside the old one and takes its place in one step, with its last piece. So a program that breaks in between still has the old file, whole.
  - **Opening:** where there are two copies, each is read once, to see whether it is whole. While the first one is looked at, its files already go into LeafPeek's folder, and are not read again when that copy is taken (`Into` in `pair.ts`; since 2026-12-31). When the second one is taken, the folder is emptied first, and that copy is read once more. The folder is emptied too when the opening fails or what is there is from a newer LeafPeek.
    Reading both copies at the same time was tried and saves nothing: each then takes twice as long.
  - **What it brings,** measured on the development Mac on 2026-12-31 with a made-up database of 110 MB, two copies, and 157 seconds of a recorded shop, in three rounds (the opening in five):

    | | 0.4.0 | Now |
    |---|---|---|
    | Handed to each copy in that time | 3,539 to 4,423 MB | 19 to 22 MB |
    | A save into both copies, in the middle | 403 to 438 ms | 3 to 4 ms |
    | A save into both copies, 95 of 100 | 424 to 691 ms | 5 to 6 ms |
    | Opening | 272 to 344 ms | 1,017 to 1,047 ms; measured again later, 1,122 to 1,341 ms (the table below) |
    | The first save after the update | 422 to 448 ms, as any other | 1,276 to 1,631 ms, once |
    | The program's memory over that first save | 779 MB, then 1,221 | 560 MB |

    - **On both computers with made-up data alone,** by `node tests/browser/measure/saving.mjs`, three runs each on 2026-12-31. The Mac had other work beside it, the Windows PC nearly none:

      | | Mac (Apple M5 Max), Chromium | Windows 11 (Ryzen 7 9800X3D), Edge |
      |---|---|---|
      | Opening 110 MB, middle of five visits | 1,135 to 1,258 ms | 1,465 to 1,494 ms |
      | Each of the 15 visits | 1,122 to 1,341 ms | 1,415 to 2,147 ms, 4 of them above the limit of 1,500 |
      | A save into both copies, in the middle | 4 to 5 ms | 13 ms |
      | A save into both copies, 95 of 100 | 5 to 6 ms | 15 to 17 ms |
      | The reader stands still for a save, in the middle | 0.6 ms | 1.2 to 1.3 ms |

      Its changed parts lie all over the file, so a save takes a little longer than in the table above. On a very busy Mac an opening took 2.4 to 3.7 seconds.
    - **The price** is the slower opening, and the first save after the update, which stops the reader twice for less than 0.2 seconds. With a small database neither is noticed.
    - **With a database of 136 MB** the program has 687 MB after the start and after 50 seconds of a shop. 0.4.0 could not save that one.
    - **Not measured:** the opening when the second copy is taken, and a computer with little memory.
  - **One save is one transaction for each copy,** with what changed and a list of all files and their sizes. It counts as done only when the browser says so (`strict`, which writes to the disk). So a killed browser leaves one whole save, or nothing: a kill in the middle of a write can damage the database's file, and Chromium then deletes the whole database at its next start. That happened after about one of twenty kills during saves of 6 MB without a pause (2026-12-23, 14 of 307); how often at LeafPeek's own small saves is not known.
  - **So everything lies there twice** (`pair.ts`; decided 2026-12-23): in the site's usual database, and in one of the same name in a storage bucket (`navigator.storageBuckets`), which has files of its own. In 1,800 kills Chromium on a Mac deleted one of the two 68 times, and no confirmed save was lost. While only one copy works, a confirmed save can be lost as before.
    - **The two are written one after the other, and a save is done when both have it,** or when one has it and the other failed. Done with the first one would not do: the browser sometimes deletes the very copy that was just written.
    - **A copy that is behind is written first, and whole.** So the only whole copy is never the one that is being written. One that fails is tried again after a minute.
      A file that the good copy cannot give for it comes out of LeafPeek's folder in memory: with the next save whole into the good copy, and up to a minute later into the one that is behind (2027-01-01). Before, one refused save and one file that could not be read kept the second copy old for the whole visit. What is held back for want of room is never taken from there, since what is kept of it can be older.
    - **At the start the copy with the higher count is taken.** If it is damaged, the other one is, but only when that is whole, one save older at most, and of the same format or a lower one (a lower one since 2026-12-31: the copy that 0.4.0 left is a whole state of its own). Else the player is asked, as with one copy. The time of a save does not decide, since a clock can be set back.
    - **An older whole copy is offered, and not lost without a word (2027-01-01).** The question says from when it is and what each answer loses. If the second copy did not open, the question warns of that. Before, going on without the lost files overwrote such a copy, and nobody had been told of it.
      - **The player chooses between two whole copies, and nothing is mixed.** The files of one copy were saved in one step and fit each other. Files of different ages do not: the Progression Tracker ends a session in three steps over two files, and an old list beside a new `current.json` can lack a session.
      - **Nothing is written by the choice itself.** The next save makes the damaged copy whole first, and then goes into the older one. Until a copy has taken that save, the choice holds also when the copies have to be looked for again, and a visit that ends before it asks the same at the next one.
      - **The older copy is written even if the damaged one refuses the save.** To wait for the damaged one would mean that nothing at all is kept if it refuses for good. A save is whole or did not happen, so what remains is the risk of each visit in which only one copy works: a kill in the middle of that write.
    - **A reading that fails is tried once more, at once (2027-01-01).** One failure would otherwise count as damage: the save before would take the place of a whole newest copy, or a whole older copy would not be offered. A file that is missing or has another size is not read again. After a silence the browser is not asked again either.
      Whether a browser ever fails one reading and not the next is not known. In made-up runs in which single readings fail, this removed each loss that one such failure had caused.
    - **One copy that is gone at the start counts as damaged, not as deleted.** Clearing the site's data takes both. Who deletes the data in another way must delete both: first an empty save into each, so that nothing comes back when the browser is killed in between.
      If one is deleted while LeafPeek runs, the reader deletes the other one too, and it never makes one anew during a visit. What comes back all the same: data of which somebody deletes only one database by hand between two visits.
    - **A question that the browser never answers ends after 10 seconds,** and for one file after 30, at the start and when a lost store is looked for. Chromium leaves an opening without an answer while a deletion waits for an open connection. The second copy's silence means
      going on with the first; the first one's means `off`, since it may be the newer one.
      When the first goes on alone like that, its count jumps ahead by a million. Else a second copy that had been ahead would win later, with older data than the player saw last. A save has no limit: no other write may begin beside it, and the page asks the player after 10 seconds of leaving.
    - **The version with one copy was online from 2026-12-23,** and its lists have no count. When one of two lists has none, the time of the save decides, since a tab can still have that version and save later.
      Such a tab's "delete" takes only the first copy, and the page's mark. The reader then deletes the second one at its next start. It does so only when the first copy is empty, a small database beside it says that it held something, and the page, asked at that moment, says that its mark is gone.
      The mark alone would not do: it reaches the disk 5 seconds late, so a crash can lose it together with the first copy.
      The small database alone would not do either: Chromium 159 can already keep each database in a file of its own, though that is not on yet. A damage then takes the first copy and leaves the small database.
      `deleteKept` takes the small database away too, and so does a reader that finds neither copy.
    - **The bucket itself has to be held** as long as it is used. When only its `indexedDB` is, saves into it stop for ever after some 60 MB (Chromium 140 and 159).
    - **Why not the private file system (OPFS):** it outlived the kills too, but needs a file format of ours, and an open file goes on taking writes without an error after the site's data were cleared. Looked at again for the parts on 2026-12-30: it would save 1 ms for each save and a few megabytes, and a journal that makes a save whole or not at all would be ours to build. A plugin's SQLite that runs shut in could not reach those files either.
    - **It costs** twice the room, and twice the time. Firefox and Safari have no buckets, and keep one copy.
  - **Why not Pyodide's own `syncfs`:** it leaves out files that the browser refuses without a word, and it reads and compares everything each time.
  - **The list tells damage.** A file that is missing, unreadable, of another size or not in the list is named to the player, and nothing is changed before their answer. Files without a list count as damaged too, never as an empty start.
  - **A failed save changes nothing of what counts as saved,** so the next try holds all of it. When it did reach the disk all the same, everything is written anew.
  - **The first reason of a failed save is told,** in plain words when there is no more room or a file is too large (`words` in `keeping.ts`). A browser that gives no answer gives no reason, and the page then says that the save has not ended.
  - **A disk that runs full is not covered:** in three trials on 2026-12-30 Chromium then deleted confirmed data by itself, once in both copies. Asking it to spare them (`navigator.storage.persist()`) did not help in the one trial that did so. That has an item of its own, `2026-12-30-the-browser-can-delete-leafpeek-s-data-when-the-disk-is-full-warn-the-player-before`.
  - **Data that are deleted while LeafPeek runs are not written back.** The player may have cleared the site's data on purpose. The page says that nothing is kept any more.
  - **Data that somebody deleted are no failed save.** The last save then answers that all is well, so no page asks whether to leave without saving. `keptParts` and `deleteKept` in `store.ts` count and delete what is kept, without the lock (decided 2026-12-23). Deleting first puts an empty save into each copy, newer than all before, and then deletes both. So a browser that is killed in between leaves nothing that could come back.
  - **A connection that the browser closes does not prove that:** it also does so after one failed write of its own. So the reader opens the database again, without making one, and goes on if the newest save is still there. It looks for
    this after each step, so it does not wait for a file to change.
  - **The pause after a save is ten times its length, and 30 seconds at most,** since a computer that sleeps in the middle of a save makes it seem to have taken hours.
  - **The format's number** (`KEPT_FORMAT` in `in_browser.rs`) is raised when an older LeafPeek could no longer read what a newer one keeps, also when that is one of our plugins. An older reader then opens nothing. It is 2 since files lie in parts, for every player, also one without a large file. A plugin that only adds what an older one
    passes over does not raise it.
  - **The logs are not kept:** they are for a fault that is there now, and the page can save them as a file.
- **A program that could not be loaded is a failure,** and the page says so. It never says "loading" for ever.
- **Nothing but the player ends a reader that is silent:** it may only have been put to sleep, and what it holds would be lost.
- **`worker.js` is built and committed** (`npm run build:reader`), so that a change of it is seen in Git. It begins with a checksum of each source, of its build's configuration and of itself, which a test of `leafpeek-dev` compares. `npm run build:app` builds it first. The scripts that shut a plugin in are built and checked in the same way ([browser-reader.md](browser-reader.md#how-a-plugin-is-shut-in)).
- **Plugins of strangers are not loaded in Safari at first** (decided 2026-12-30, work item `2026-12-29-leafpeek-s-own-plugins-are-written-with-the-same-kit-that-other-developers-get-apart-from-the-core-and-not`): in its engine all plugins share the browser's `caches`, for good. LeafPeek's own run there. The browser is asked what it can do, and not for its name (`keepsPluginsApart`).
- **LeafPeek's program keeps, starts and removes plugins from files** (built 2026-12-31). How it works stands in [browser-reader.md](browser-reader.md#plugins-from-files). Why it is so:
  - **They are changed while LeafPeek runs.** To make LeafPeek anew for it would be simpler, but would interrupt the player's session and all other plugins at each try.
  - **Everything of one plugin lies in one folder,** which the browser saves or holds back as a whole. So after a page that closed in the middle there is the old plugin with its things or the new one with its own.
  - **A copy for one that stands in is made as late as possible,** when LeafPeek's own has ended. At loading, what that one saves last would be missing.
  - **LeafPeek's program looks at what the player agreed to,** and not only the page: a page of somebody else's that forgets to say what is new cannot load the file.
  - **What the player agreed to is kept beside the file** and compared at each start, not only at loading. Else a newer LeafPeek, or a turn of the switch below, would give a plugin more than anybody was asked about.
  - **The library has a page for it, "Manage plugins", and an app asks for that page** (`plugins` of `App`). What strangers wrote stands there in marks and in a frame of its own, so that a title cannot pass for a sentence of LeafPeek's.
  - **Why something was stopped is noted among LeafPeek's own files.** In the plugin's folder the note would be held back when that is full, and the plugin would start again with each page.
  - **Other players' names stay out until the owner has decided.** The switch is one constant, and both positions are tested. What a page hands over is left out with them, since the official site hands Party Quester the names of the party; the page is told that the plugin did not get it.
- **A plugin may run WebAssembly** (since 2027-01-01; from 2026-12-30 until then none could): SQLite in the kit's database needs it. The reason against it was that an endless loop in it went on for more than 40 seconds after its plugin's end in Safari's engine. Measured on 2027-01-01, a loop in JavaScript goes on
  as long in Chromium and Firefox, and every plugin has JavaScript, so keeping WebAssembly from strangers' plugins would protect nobody. In Safari's engine, where JavaScript ends sooner, no plugin of a stranger runs. LeafPeek's own do there, and the kit ends each statement after 5 seconds.
- **A plugin may keep a database** (built 2027-01-01, work item `2026-12-29-the-plugin-kit-has-a-database`): SQLite as a program of its own in WebAssembly, in the plugin's worker, so that it answers at once. Any plugin may ask for one in its manifest, and each reaches its own alone.
  - **Only the changed parts go to LeafPeek,** and not the whole file: after each change that would move all of it, 15 ms in the plugin and 16 in the reader with 122 MB. The changed parts are found by a checksum of each, with SQLite's own table of its pages, which needs no `unsafe` of ours.
  - **What a plugin deletes is overwritten** (decided 2027-01-01, work item `2026-12-29-the-market-analyzer-is-written-with-the-plugin-kit`): SQLite by itself only notes that the room is free, and a seller's name would stay in the player's file. A plugin cannot turn it off. What another program deleted before in a file that it made is not overwritten by it until the room is used again. It costs larger saves: of 20,000 rows of 200 bytes, 1,000 that lie one behind the other bring 54 parts of 4,096 bytes when they are deleted, in place of 6. Where the deleted rows lie spread over the whole table it makes no difference. Until the statement is over the memory holds each freed page twice. The 180 MB that LeafPeek keeps of databases at most can still be emptied by one statement; a file of 200 MB and more could not.
  - **The file lies in memory, twice:** SQLite needs it, and LeafPeek saves it. The owner decided on 2027-01-01 to keep it so and to sum up old market records, by which a year has 10 to 14 MB in place of 45. The browser's private files, by which the records would stay on the disk, wait until a plugin really needs them.
  - **No room is set aside beforehand.** So a change can be refused after the plugin made it. The plugin is told by `saved()`, and the player by the plugin's page.
  - **With Node** the kit writes the whole file anew beside the old one and gives it the old one's name. A journal of our own would save writes, and would have to be right after every power cut, for the few who develop a plugin.
- **How much a plugin may send** is counted over 10 seconds by its guard and over 20 by the reader, so that an honest one is not ended because one of them stood still ([browser-reader.md](browser-reader.md#how-a-plugin-is-shut-in)).
- **A plugin that runs shut in may keep files** (built 2026-12-31; the Progression Tracker keeps its sessions so since 2027-01-01): 5 MB, 200 files, 1 MB each, in `plugin-data/<name>/` for LeafPeek's own, and in `loaded/<name>/data/` for one from a file. It reaches them by messages alone, each with a budget over time, and LeafPeek's program checks every name and length as if neither the kit nor the guard had
  ([browser-reader.md](browser-reader.md#a-plugins-files)). When LeafPeek ends, it tells such plugins first and waits up to 2 seconds for what they still save.
- **One store that is full does not end the saving of all others** (built 2026-12-31). In 0.4.0 nothing at all was saved from 200 MB or 2,000 files on, so a full Market Analyzer also cost the player their settings and sessions, and ten plugins with 200 files each would have done the same.
  - **Four rows say who gives up room first:** plugins from files, databases of LeafPeek's own plugins, new pictures of items, and small files, which go on up to 220 MB and 2,200 files ([browser-reader.md](browser-reader.md#who-gives-up-room-first)).
  - **What plugins from files have takes nothing from LeafPeek's own** (decided 2026-12-31): the player's own records come first. They have 50 MB and 200 files besides, and get nothing new once everything together would pass 180 MB. To keep 50 MB of the records' room free for them would refuse while most is empty, and to push them out for the records would take from a player what was kept. Everything together has at most 270 MB, which a browser opens in about 2 seconds.
  - **What is held back stays as it was last saved, whole,** and comes back by itself with all that changed meanwhile. The player is told what is full, what still works and what they can do.
  - **Only databases are held back, by their names, and no other large file** (2026-12-31, after a review). A list of sessions above 1 MB counted as one at first. It was held back while the session's own file was removed, so a finished session was lost.
  - **All databases of one plugin are held back together,** not each by itself: a damaged database that was put aside under another name would else be deleted under its old one before the new name has room.
  - **Why not a smaller share for each plugin from the start:** nobody would gain by it as long as there is room, and a store that is larger already could not grow at all.
- **The view waits for plugins that run shut in, and LeafPeek does not** (built 2026-12-30; Party Quester has been one since 2026-12-31, the Debugger and the Progression Tracker since 2027-01-01). Their drawings no longer come within the step in which the picture was read.
  - **The view is made when all have answered, or after 50 ms,** and once more at most for those that are late. One that owes an answer from an earlier look, or still loads, is waited for in neither, so a plugin that hangs holds up one look and not each.
  - **Without such a plugin nothing waits,** and each step tells what it did before.
  - **Only a part of a flood of lines for a plugin's log is read** between two steps, and the log says how many are missing. The limits are above what an honest plugin sends, also after a standstill of 5 seconds ([browser-reader.md](browser-reader.md#how-a-plugin-is-shut-in)).
  - **Only one state is on its way to a plugin,** and only the newest waits behind it. A plugin that stood still would otherwise answer all of them at once and be ended for it. Events are never dropped for that.
  - **A plugin hangs when it owes something,** a drawing or the word that it is ready, while its guard has answered ten questions. A living plugin that never draws for a state is ended too, since it would get no further one. A hang blames no other plugin: the answering guard shows that the process that all share lives.
  - **LeafPeek's own that run shut in are never turned off for an end that another plugin can have caused** (decided 2026-12-29, built 2026-12-30). All share one process of the browser, and one that fills its memory ends every other. Those from files are the suspects: they are stopped, and LeafPeek's own come back at once. Only five ends in ten minutes for what it sent, or an error while it starts, turns off one of LeafPeek's own. The price is that one of ours that fills its memory goes on for ever, which its page shows by how often it was started again.
  - **One from a file that does not answer is off at the first time** (decided 2027-01-01), and its page says what helps if the computer stays busy: to close all tabs with LeafPeek. The browser may go on working on such a run after its end, also after the page was loaded anew, and no page can see it. Until then it was started twice more, so that three processor cores could be busy. The price is that a good plugin which needs more than ten seconds at one go stays off until the player starts it. Time in which the computer slept is not counted.
  - **After other ends one from a file waits 45 seconds and is off at the third in ten minutes,** or at once when its process ended or it could not start. One with a database that was not ready in time is off at the third time in a row, however long that takes. In 45 seconds the browser is mostly done with the old run, but not with every one. So one that is made for it can still keep up to three cores busy within ten minutes.
  - **Silence is no proof of an end.** A new guard beside the silent one decides, and when none answers the plugin counts as one that could not be loaded ([browser-reader.md](browser-reader.md#when-a-plugin-goes-wrong)). That takes 83 seconds, so about 5 seconds after a frame that does not start the player reads that the browser does not seem to start it (since 2026-12-31). The sentence ends nothing: a slow computer must not count as an end.
  - **The rule is one function without a clock** (`rust/host/src/plugins/blame.rs`), and programs keep theirs: five crashes in ten minutes, with pauses of 1, 2, 4 and 8 seconds.
  - **The host does not know what shuts a plugin in.** It has them started by whoever embeds it (`Outside` in `rust/host/src/driven/outside.rs`), and in a page that is `rust/web/src/shut_in.rs`. A plugin's number, not its name, says whose a message is.
- **An error while a picture is read** is caught and logged by the engine, as on the desktop. The reader hands it on to the page and reads on, however many come in a row: one screen of the game may cause it. A fault of the program itself starts LeafPeek again, three times within 5 minutes at most ([browser-reader.md](browser-reader.md#when-it-breaks)).
- **What a page hands a plugin** (decided 2026-12-26, for a party's numbers): `reader.hand(plugin, data)` takes a value of at most 4,000 bytes to one plugin that runs, by `DrivenHost.hand` and the message `handed`, and the plugin is drawn at once.
  - **It is general and names no site.** What is in it is between the page and the plugin (docs/plugins.md).
  - **It is no message of a display,** so `Host.send` does not take it: that one quotes what it refuses, and this can hold other people's names. Nothing is logged, saved or answered with it, and what is refused is dropped without a word of its content.
  - **Nothing is held for a plugin that is off.** It gets nothing, and the page hands it over again. One that is on and shut in gets the last of it once more with each new run (since 2026-12-31): the page would otherwise have nothing new to hand over for up to a minute. It is kept in memory alone, and goes when the plugin is turned off.
- **A picture for somebody else** (decided 2026-12-24, for a report of a fault): `rust/reader/src/showable.rs` says which parts of the last picture may be shown. Other players' names stand in it, who agreed to nothing (14.5).
  - **It lists what may be shown, not what must be hidden.** Everything else is covered, so a name that nobody thought of is covered too. A test fails for a panel that nobody has decided about.

    | Panel | Shown, each piece only in plain view | Covered also in the picture for a frame |
    |---|---|---|
    | Status bar | the badge, the level, the job, HP, MP and EXP with their labels | the character's name |
    | Player's shop | the coin, each row, and the scroll bar | all the rest of its window: title, seller, visitors, chat |
    | Character Info | nothing | the whole window with a margin, also where only a corner or its title is in sight |
    | Shop of the game | the coin, the mesos, the tabs, and each row | nothing |
    | Inventory | the title, the tabs, each slot, the mesos, and the scroll bar's arrows and handle | nothing |
    | Item descriptions | nothing | the line with the name of the item's maker |
    | Gain messages, minimap | nothing | nothing |

  - **A piece is shown only when its own pixels prove that nothing lies over it** (`rust/reader/src/plain_view.rs`). A window that LeafPeek does not know or did not find can hold a name, so nothing asks which windows are there. What cannot be proven is covered, also below the mouse and at the picture's edge.

    | Piece | Its proof |
    |---|---|
    | A slot of the inventory | the whole light gap between it and the slots beside it, four columns wide and two rows high, and the slot's own edges just inside. For the chosen slot its blue frame: on every side a light, a blue and a dark line, but for the dark one below, over which the frame of the next slot can lie. The blue line alone is not enough, since the game's dialogs have a ground of that blue |
    | A row of a shop | the gap on both its sides, as wide as it is, two of its rows above and two below, the gap between picture and text, the slot's edges, and beside the picture nothing but text on the row's own colour, on its two lines |
    | A coin, an arrow, the scroll bar's handle, a title, a label | every pixel is that of LeafPeek's own picture of it |
    | The scroll track of a player's shop | each line is that of the empty track or of the whole handle, in more lines together than a line of text is high |
    | The mesos | the box's dark border, and a number that reads |
    | A tab | five pixels of one colour, too few for a letter |
    | The level, the job and the numbers on the status bar | they read, and beside the level and the numbers is the bar's own colour |

  - **An item's picture may reach over a slot's border,** over at most four pixels away from the corners. On the slot's own edges it may cover more where nothing in it is as light as the gap. A window, a plate and nearly every letter are higher than four pixels. A larger number let names without a plate through, a smaller one costs over 5% of the slots.
  - **The gap's colour is taken more strictly than others,** at most 20 off in a channel where 40 is allowed elsewhere. At 40 a name in a pale ink such as a light cream passed for the gap. In 1,164 pictures of the game from Chrome, 20 cost no slot and no row.
  - **More is covered than has to be:** the slots beside the one that the mouse points at, since its yellow frame lies over their gap, and those beside a large picture or a count that reaches over it.
  - **What is covered in both pictures** are the names whose place LeafPeek knows. In the picture for a frame nothing else is covered.
  - **Where it is not sure, it covers.** A coin alone does not make a window a shop: a second mark has to be there. A box in the colours of a description that LeafPeek did not find covers the whole panel it lies over.
  - **To cover, it looks more loosely than to read.** At normal size from a Mac a player's shop does not read, but its coin still tells where its names are. So do the two arrows of its scroll bar when something lies over the coin.
  - **The places are looked for in the very picture.** Those of the engine can be of the picture before: after an error in a step the newest picture is there with the old places. So nothing may be shown after an error, after a refused picture, or when the search for a panel failed.
  - **A page asks for it** (`takePicture`), and no other message of the worker holds pixels. The worker makes two pictures out of the last one that the program has read, which it asks for only then: the covered one, and the whole one without the known names, from which the player can add a part by hand.
  - **The countdown is in the worker,** since browsers slow the timers of a hidden page, and the page is hidden behind the game. It goes by the clock, looked at when its timer fires and with each arriving picture. Tried in Chromium behind another tab: the page's own timer of 100 ms came once a second, and the picture at most 0.7 seconds after its time.
  - **When it is due, the reader rests first,** as after every look. The oldest of the pictures that waited would be taken otherwise. It does not wait for the next turn of the pace.
  - **Only of a window that is shared alone,** and the reader itself refuses the rest, so it holds for every page. In a shared screen another program can lie over a part that is shown.
  - **The view and the look are told just before the picture,** so a report's words and its picture are of one moment.
  - **What stays possible:** in the picture for a frame, every name whose place LeafPeek does not know, such as those of a shop whose coin and one arrow are hidden. In the covered picture:
    - **What lies wholly inside one slot,** away from its edges, up to about 30 pixels wide: a short name, with or without a plate. Nothing tells it from an item's picture. The same holds for the picture of a shop's row.
    - **Letters in a row's own ink and on its own colour,** without a border, just where the row has its text.
    - **Very small text without a plate,** straight on the picture, across several slots or rows. A gap may be broken over four pixels, and small letters of a text 6 or 7 pixels high are no higher. Of 400 black names of each height, laid over the gaps of the inventory at places drawn by chance, more than half of the letters showed in 199 at 6 pixels, in 126 at 7 and in 10 at 8. At 9 to 11 pixels, which is how high the game writes, it was 8 of 1,200. That holds for letters that stand close together: with a space, a hyphen or a dot just at the gap it was 8 of 150, and 23 of 150 for a name of thin letters and dots alone. On a plate as tight as the letters it was none at any height.
    - **Text in an ink of the gap's own colour,** without an outline. Nothing breaks the gap then. We have not seen the game write in one.

    No window of the game that we know draws any of these. Whoever sends a picture has to look at it first.
- **The way to a picture's pixels is chosen on the player's computer** (decided 2026-12-30). A plain canvas is right by definition, but the browser keeps some 550 MB of the pictures drawn on it. A straight copy
  (`VideoFrame.copyTo`) spares that, but which way is the quickest depends on where the frame lies, which no browser tells. So the first pictures go more than one way, and are compared with the canvas's
  ([browser-reader.md](browser-reader.md#how-a-picture-reaches-the-program)).
  - **LeafPeek makes the colours itself where it can** (the same day, after the measurement of a real share). A copy as the browser holds it takes 0.1 ms, the browser's own conversion 5 to 7. The browser follows one of two
    rules for the colour that video holds once for 2 x 2 pixels, and does not say which: the comparison tells. With the graphics chip's rule, which real shares follow, a value may be off by 1. Every other way must give the very same colours.
  - **A look has a pause in it now,** while the browser copies. No other look begins then, and what the worker does meanwhile uses another room of the program's memory. After the pause the look goes on only for the same share and the same program.
- **A shop visit ends by pictures as well as by seconds,** because a browser's pictures come unevenly: 2 seconds without the shop, and a second picture without it, or none at all.

**A host without threads or programs** (decided 2026-12-22, for the web app, where LeafPeek runs in the player's browser): `DrivenHost`
(`rust/host/src/driven/mod.rs`) is a `Host` whose owner calls `step()`. Its plugins run in the same program, each through `rust/host/src/driven/direct.rs`, a second kind of
run beside a program of its own. `leafpeek run` and `leafpeek host-process` keep their threads and programs. One thread of theirs changed its kind: the one that ends a plugin
turned off by a click is waited for when LeafPeek stops (for about 8 seconds at the very most), so a plugin that ignores its goodbye does not outlive LeafPeek.

- **The same code** reads, checks and refuses a drawing in both ways, and every message goes through JSON in both, so a plugin can never change the host's
  values.
- **One set of tests** holds the two together: the tests of the bridge run both ways, unless a mark says why one needs a program, and the answer books
  hold what the four plugins draw (section 14.4).
- **Kept apart in one program:** each plugin's log and its counts of repeated errors. Not kept apart: time, memory and an endless loop. So only the plugins that come with LeafPeek run this way.
- **A damaged file is moved aside without a second name for it** (a hard link), which a browser's file system does not have: an empty file takes the new name first, and the damaged one is
  renamed over it. Turned down: to look and then rename, which would not notice a name taken in between; and to ask which system it is.

### 12.6 Writing an extension

**Extensions ended with version 0.3** (above). A new reader is a change to LeafPeek itself, in `rust/reader/`. What follows is what they were and how they were meant to go on.

An extension is an ordinary Python package that adds panels, readers, value definitions and group checks to an engine. An
embedding application gives it when it makes the engine: `Engine(extensions=[...])`. The host gives none. The
framework's own panels, readers and group checks are registered through exactly this interface.

**Planned, not built** (milestone 3; templates and analyzers, milestone 1): extensions that also add templates, helpers or
analyzers, `engine.add_extension(...)`, and installing and turning one on in the host, before or while the engine runs.
**This is open:** goal 6 of the plugin architecture (the owner, 2026-12-08) says that readers are part of LeafPeek and not
added from outside.

**What existed in version 0.3** (the built-in panels are now in `rust/reader/src/panels.rs`) is smaller: extensions run inside the engine's process and see the interface at its normal
size. A panel's `locate` gets the frame's pixels. A reader gets its area's pixels and returns a reading for each value it
produces. A reading can also name the parts that did not read, in words that the extension declares in `reasons` (section 6.4). Both may ask `from_browser()`, which is True while a picture from a browser's screen sharing is read: its colours are near
the game's, never exact, and only then should rules that tolerate that be used. A cached function must not depend on it unless it is
part of the cache's key. Group checks get the values read from one frame. Display modes, template tools, analyzers in an extension and
worker processes are not built. An extension that reads the character's name gives `character_name_folded` with it, or it
takes no part in telling characters apart (7.1).

In this example `EDGE` and `ICONS` find the extension's own pictures, and `clear` is its own check that nothing covers the area:

```python
from leafpeek.extend import AreaSpec, Extension, PanelDefinition, PanelPlace, Reader, Reading, ValueDefinition

class BuffBar(PanelDefinition):
    name = "mybuffs.bar"
    areas = {"icons": AreaSpec(x=0, y=0, width=240, height=32)}

    def locate(self, pixels):
        found = EDGE.places(pixels)
        return PanelPlace(*found[0]) if len(found) == 1 else Reading.none("not_open")

class ActiveBuffs(Reader):
    name, panel, area = "mybuffs.icons", "mybuffs.bar", "icons"
    produces = ["mybuffs.active"]

    def read(self, area):
        if not clear(area):
            return {"mybuffs.active": Reading.none("covered")}
        return {"mybuffs.active": Reading.of(frozenset(name for name, icon in ICONS.items() if icon.places(area)))}

extension = Extension(
    name="mybuffs",
    panels=[BuffBar()],
    readers=[ActiveBuffs()],
    values=[ValueDefinition("mybuffs.active")],
)
```

**Planned, not built** (milestone 3), with every point below down to "Separate Python environments": **each third-party extension runs in its own worker process.** Every piece of extension code the engine calls
runs there: panel `locate`, readers, analyzers, group checks and their rules, value-definition rules, and
helpers. The engine shares the pictures each one needs with that process (through shared memory, so nothing
large is copied; `locate` and analyzers get the whole frame) and waits for the answer, up to a time limit:

- **Time limit.** 50 ms per call by default (configurable). A reader or analyzer that needs longer says
  `slow = True`, and the engine collects its results when they are ready, keeping the time of the frame they came
  from.
- **What happens without an answer in time**, or if the worker has crashed. Each kind of call has a safe default
  that never accepts anything new:

  | Call | Default without an answer |
  |---|---|
  | reader or analyzer | `None` with the reason `timed_out` |
  | panel `locate` | the panel is absent for this pass |
  | group check | all of the group's readings are `None` |
  | `is_unusual` | the change is unusual (held) |
  | `resolve` | undecided (so after 3, the held change is thrown away) |
  | `identity_signal` | no signal; `continuity` | no answer |
  | helper `on_observation` | no events from that helper for this observation |

- **Helpers and sequence numbers.** The engine gives an observation's events their sequence numbers only after
  every helper has answered or reached its time limit, so a late helper never splits an observation's block.
  Helpers that require one another are called one after another, and the time limit applies to each call.
- **Restarting.** A worker that crashes or stops answering is **stopped and restarted** (a process, unlike a
  thread, can always be stopped). A restarted helper starts from the current state as if the stint had just
  begun: its first values are `first`, so the death helper starts **dead** without announcing anything if HP is
  0 and can never announce the same death twice. Its totals restart, and a `helper_restarted` event says so.
  After 5 failures in 10 minutes the extension is turned off. A `problem` event says which, and the engine, the
  other extensions and every plugin carry on.
- **Adding an extension while running.** Its values appear with a `value_added` event; their first readings are
  `first`, exactly as at the start of a stint. Re-adding an extension that was removed is the same as adding
  it.
- **Removing an extension while running.** Any change of its values being held is thrown away, its values
  disappear with `value_removed`, and helpers that require it are turned off, with a `problem` event. Programs'
  subscriptions to its values stay but receive nothing. Its process is stopped, so nothing is left behind in the
  engine.
- **Separate Python environments.** The host installs each third-party extension, and each plugin, into its own
  Python virtual environment (a separate set of installed packages), so installing one can never change the
  numpy or OpenCV version another depends on. Pictures pass between processes as plain memory buffers, which
  does not depend on matching package versions.
- **Inside the engine.** The built-in extension runs inside the engine process, because it is part of LeafPeek
  and tested with it; so does every other extension today. Later a user may also mark an extension they trust to run inside the engine, for speed; such an
  extension **gives up isolation**: if it crashes or hangs, the engine does too.

What an extension can and cannot do:

- Its readers receive pictures of their own areas, and its panels' `locate` the whole frame (both read-only).
- Its values go through the same acceptance rules, stints, gaps and events as built-in ones.
- It never receives the window handle or any way to act on the game (section 2).

### 12.7 Whole frames for programs

**Planned, not built** (no work item yet). **This is open:** goal 6 of the plugin architecture (the owner, 2026-12-08) says that
plugins get values and events, never pictures.

A plugin or embedding application that does its own picture analysis can ask for whole frames at a stated rate
(never faster than the engine receives them), as read-only copies. Frames sent to plugins over the network are
lossless and large, so an engine sends them only to plugins whose manifest asks for them and only if its settings
allow it. This is offered for experiments and recording; anything that should be shared with other programs
belongs in an extension.

### 12.8 Drawing on top of the game

`leafpeek.Overlay(draw).run()` shows boxes, lines, text and buttons over the game's window. Text is on a see-through backing in the look's glass colour, or on a backing of a colour the program chooses (`Text.background`), drawn solid; a plugin can send it too (`docs/plugins.md`). Plugins send `Outline` and `Label` (and `Line`) with tones instead of `Box` and `Text` with colours; the host turns both into the same shapes, and the overlay gives each tone its colour from the shared look (12.5, "UI parts in the protocol"). `draw()` returns shapes (now in `rust/system/src/drawing.rs`) placed in pixels of the game's picture, and is called
several times a second on the program's main thread. The core's own drawing (not a plugin's: the protocol keeps its fields, and
a plugin that sets one of the others on the overlay's own `Box`, `Line` or `Text` gets an error) can
also use filled surfaces with two corner radii and a border (`RoundedBox`), dots and rings (`Dot`), thicker, dashed and
see-through boxes and lines, and text in the system or the fixed-width face at a chosen weight, with or without a backing, centred
in a line of a given height, and a small picture (`Picture`) whose pixels it is given, for items' icons. A `Button` with `drawn` shapes shows those in place of its own look and still takes the mouse in
its whole rectangle; a `Dialog` that is not `framed` draws no background of its own. `Overlay.measure(text, size, face=,
weight=)` gives the width the canvas draws a text at, in pixels of the game's picture, for laying text out. Sizes are in pixels of
the game's picture, scaled once by the canvas (`base.canvas_scale`), which alone rounds (`docs/look.md`, "Units").
In version 0.3 a developers' command drew every shape, face and weight with the system's own canvas, to compare
the Mac's and Windows' (overlay canvases item, 2026-12-15). Its results are in the answer books. The window follows the game, stays above it when it is clicked, lies below any other program's window that covers it, lets clicks through, except on its buttons and settings window, never takes the keyboard or becomes active,
and is not in LeafPeek's own pictures, which are of the game's window alone. The host (12.5) uses it for what plugins draw; `engine.state.areas()` says where each value is read. The host also saves recordings of level-ups, deaths and unreadable levels
(`rust/frames/src/clips.rs`), and a picture when something could not be read for 5 seconds (`rust/frames/src/debug.rs`).
Neither holds a picture from before play (6.3a), nor one from before the game's window first showed its status bar: the login shows part of the login ID, and the characters their names (decided 2026-12-25).
A picture goes into such a recording only once the engine has read it and it shows play, and a debug picture is the newest of these. What the player asks for (Capture, a collection task, `--record`) holds every picture.
So until the window has shown a status bar, nothing counts as a failure at all: one that counted would be noted as saved, without a picture. A failure that lasts is saved 5 seconds after the first status bar.
Only clicks on a button or the settings window do not reach the game, and the keyboard always stays with the game. Nothing is ever sent to the game. A button can also be dragged, which the host uses for the dock's mark and the cards' title bars. `Overlay.pointer()` gives where the mouse pointer is, in pixels of the game's picture, from `Canvas.pointer` (`NSEvent.mouseLocation` on the Mac, `GetCursorPos` on Windows): it is only read, on the game's computer, never moved, and nothing is sent (section 2); the host uses it to draw a faded card solid while the pointer is over it. A button may have a `detail`, drawn at its right with its text at its left.
Mac and Windows have one: on the Mac, each button is a small window of its own; on Windows, one see-through controls window
holds every button and the settings window, and takes the mouse only where they are drawn (section 5.3a). On the game's own
computer, all plugins share the host's overlay.

**A browser's share** (decided 2026-12-15, built 2026-12-23, `rust/overlay/src/placing.rs`). When the pictures come from a browser, the view's `share` says what is shared:
`{"surface": "window"}`, `"monitor"` (a whole screen), `"browser"` (a tab) or `"unknown"`. It is `null` for all other pictures.

- **A window share lies on the game window's whole frame** (`GameWindow.frame`: `kCGWindowBounds` on the Mac, the visible frame on Windows), and not on the drawing area, since Chrome's picture of a window includes its title bar.
  It does so only when the picture is the frame's size times the screen's scale, within 2 pixels on each side. Nothing guesses the game's place from the picture's size.
- **Any other share leaves the dock alone,** with a warning that says what to share: no shapes, no cards, and no account of what was read. A drawing in the wrong place marks the wrong thing, so it is hidden and not stretched. The
  cards go too, since they would move back and forth with areas that lie somewhere else.
- **A size that does not fit is told after 2 seconds,** because a window that is being resized does not fit for a moment. The drawings go at once.
- **Only `leafpeek-overlay` does this.** `leafpeek run --overlay` takes its pictures itself.
- **Not measured yet:** that Chrome's picture of a window on Windows is just the visible frame. If it is not, nothing is drawn on the game in a window. In full screen both are the
  whole screen.

**The overlay for a page in the browser** (decided 2026-12-23; the program is `rust/overlay-program/`, its side of the connection `rust/link/src/page_link.rs`). `leafpeek-overlay` draws what a page on the same computer reads. When nothing has come from that page for 5 seconds after
a view, or the connection ends, all drawings go and the dock stays, with one line that says what to do. An overlay joined to a player's sign-in on a server, planned before, is not needed for this and is not built.

**How much of the game the overlay's windows cover** (decided 2026-12-31, work item `2026-12-31-before-a-game-is-shared-the-overlay-covers-no-more-of-it-than-its-handle-so-that-the-game-can-be-picked-on-a`). When a browser asks for a window, macOS lets the player pick the topmost one
under the mouse, also one that lets clicks through. So a drawing window over the whole game stands in the way of sharing the game.

- **While `leafpeek-overlay` draws no view of the game,** its drawing window on a Mac is only as large as what it shows, the dock and the notices, with 2 points round them (`Cover::Shapes`, `rust/mac/src/covering.rs`). That is so before a game is shared, after a share has ended,
  when the page is gone, and when something else than the game's window is shared, since the player then has to pick again. At 1366 × 768 it is about 4% of the game, and less than a third with the settings window open and the notice below that.
- **While it draws a view,** the drawing window covers the whole game, as before (`Cover::Game`). Drawings come and go all the time in play, and a window that changes its size with each of them can show the old picture at a wrong place for a moment.
- **One window is enough for both parts,** since the notice always stands beside the dock, wherever the player drags it.
- **On Windows nothing changes:** both windows always cover the game. The browser shows pictures of the windows there to choose from, so nothing has to be picked under the mouse.

**The shared look** (decided 2026-12-15, the overlay and web redesigns). LeafPeek's colours, tones, type, spacing and
corners live in one file, `leafpeek/look/look.json`, so that the overlay and the web pages look like one product. The
overlay reads it through `rust/look/`; the web pages through `look.css`, which `cargo dev look`
writes from it, with the plain mark `mark.svg`, `docs/look.md`'s tables, and the web library's copies of `look.css`,
`look.json` and `mark.svg` in `web/library/look/`. Tests fail when anything written from it is
out of date or when text falls below its contrast floor. Sizes are interface pixels; the host applies the interface
scale and text size, the canvas its own scale, and only the canvas rounds (`docs/look.md`, "Units"). The overlay's
dock, cards and notices are drawn with it (`rust/overlay/`), the canvases take their faces, weights and their
own default colours from it (a backing and a framed window on glass, a plain button on Understory with a Bark border and Vellum
text), and the local web app reads `/look.css` and `/look.json` each time it loads, so a look change needs only
`cargo dev look`, never a rebuild of the app; the web redesign's parts draw the web pages with it.

**What a plugin drew can only be clicked** (decided 2026-12-29, work item `2026-12-29-the-overlay-only-draws-what-a-fixed-checked-description-says-and-tells-the-plugin-what-was-clicked`).
A button of a plugin, or a row of its table, tells that plugin its id and does nothing else. The code says so by a type of its own, `FromPlugin` in `rust/system/src/actions.rs`, which has this one kind.
What draws a plugin's parts (`rust/overlay/src/from_plugin.rs`) takes no other action and nothing that can be dragged, so a mistake there does not compile. A plugin's shapes on the game take no press at all, and lie below everything of LeafPeek's own.

**Whose drawing it is** (decided 2026-12-29, the same work item). A plugin chooses its title freely, so the overlay says which plugins did not come with LeafPeek.

- **The core alone says it,** in the view's `from`: `leafpeek` or `file`. It goes by who found the plugin (`Manifest::own`), never by its name, its title or its plugin.yaml.
- **What the player sees** of a plugin from a file: the word "file", small and quiet, before the title on its card and in the dock; "file ·" before its title in the settings window's list and in the line about its problem;
  and "Loaded from a file" where its button "Report issue" would be. A title that is too long is cut, and the sign never is.
- **The web pages show the same sign** wherever they say the title of such a plugin (`web/library/src/pages/Named.tsx`), and "Loaded from a file" on its page. A screen reader hears "from a file". A test draws every page and looks for a title without it.
- **A title that is taken is refused:** "LeafPeek", and those of the plugins that come with it, without regard to capitals, spaces and letters that nobody sees (`told_apart` in `rust/host/src/plugins/manifest.rs`). Different letters
  that look alike are not compared: no list of them is complete, and the sign tells the two apart. One that takes an own plugin's place gets that one's title; in
  `leafpeek run` the own plugin still wins, so none does yet.
- **A title that shows nothing, or turns the writing direction, is refused too,** by the core and by the overlay's check (`rust/types/src/ui/check/titles.rs`). A short title like that is left out, and so is a group with such a description.
- **In doubt it is a stranger's:** without `from` the overlay shows the sign, but for a view of 0.4.0, which has neither this nor its number.
- **Shapes on the game have no sign.** A plugin can draw a label that looks like anybody's. They take no press, lie below everything of LeafPeek's own, and "Show on game" hides them.

**The dock, the cards and the notices** (decided 2026-12-15, the new overlay layout). At the top of the game, 10 interface pixels right of the minimap's real edge (the view's `minimap_right`; 182 when it is not found), the host draws the **dock**: LeafPeek's mark, which drags it, with the pictures read each second beside it; a dot, a power sign and the name of each plugin (below); a quiet "Capture in N" during a delayed capture; and Settings and Hide (hidden, the dock is the mark and Show alone). Each plugin's UI parts are a **card**: one glass surface with a title bar that folds and drags it, the parts drawn with their tones' colours and marks, at most 14 lines and then "N more"; the cards stand in columns from the left under the minimap, and together draw at most 30 of the plugins' buttons (the Mac pays a window for each), shared in card order. Problems and reports are **notices**, one line each with a coloured stripe and mark, the worst first, three at most and "N more in Settings". Everything is measured by the canvas, never guessed.

**A plugin's two buttons in the dock** (decided 2026-12-30 by the owner, work item `2026-12-30-the-overlay-s-plugin-buttons-hide-and-show-all-that-a-plugin-draws-and-have-a-power-button-that-turns-it-off`; until then one button folded the card, and marks on the game stayed).

- **The name hides and shows** all that this overlay draws of the plugin, its card and its marks. It is the settings window's "Show on game", kept in `overlay.json`, and the name is paler while that is off. For a plugin that is off, or stopped by a problem, it opens the settings window at it: there is nothing to hide.
- **The power sign turns the plugin off and on,** with the message of Stop and Start. It is blue until the plugin's answer, at most 5 seconds, and no second message goes out meanwhile.
- **Folding is the arrow's alone,** in the card's title bar. A folded card that is hidden and shown again is still folded.
- **The dot only shows:** red for a problem, a grey ring for off, a green ring for on but hidden, a grey dot for a folded card, a green dot for on and shown. A press on it does what the name does, which is harmless. The name's button is the whole chip, and the power sign's lies on it, so no press on a chip falls through to the game.
- **A problem is never hidden:** the notice and the red dot stay.
- **Every plugin of the view has both buttons,** whatever it draws now. So none comes and goes, and one with marks and no card can be hidden here.
- **Where the dock has no room** right of the minimap, the plugins' names are cut, all to the same width, and where that is not enough until it fits in the picture. With seven plugins at 1024 × 768 that happens at the usual text size. Where the shortest names are still too wide, plugins are left out from the end, those with a problem last, and "+N" before Settings opens the settings window, which lists them all: with seven plugins at the largest text there, and with thirty at the usual one. Settings and Hide are always in the picture; in a very small one Settings goes too, and the mark and Hide stay. What is left out does not change with a countdown's seconds.
- **On a Mac each plugin costs one small window more,** so seven plugins take 14 and not 7. The limit of 30 is for the buttons that plugins draw on their cards; these two are LeafPeek's own and do not count in it.

**The pictures read each second** (decided 2026-12-28, work item `2026-12-28-the-overlay-s-toolbar-and-the-web-page-show-how-many-pictures-a-second-leafpeek-reads`) stand small beside the dock's mark, such as `4 FPS`, and on the web page under the version. It is the view's `reading.per_second`, so it counts every picture that is read.

- **On the dock** it has the room of its widest text, so that no number moves a button, and a number stands for at least a second before another one. `– FPS` says that nothing is read, or not yet for 5 seconds. That reading stops or begins shows at once.
- **On the page** nothing stands there while nothing is read, since the line below says why; its room stays. The page's connection line says only "Reading": a screen reader speaks each of its changes.
- **A view without `reading`**, as from an older host, gives the mark alone.

**How often the overlay draws** (decided 2026-12-28, work item `2026-12-28-the-setting-for-pictures-a-second-goes-higher-and-1-reads-as-fast-as-possible`): 20 times a second whatever the player chose, and 30 with no limit. Until then it was 10.

- **Shapes that did not change** are not drawn again (decided 2026-12-29, work item `2026-12-29-the-overlay-is-drawn-anew-only-when-what-it-shows-has-changed`). They are still made and compared at each look, so nothing that moves with the clock can be missed. 10 times a second the overlay looks at the game all the same, so that it stays above the game and goes when the game does.
- **On a Mac they are drawn again** when something may have spoiled what stands there: a window that is not where it was put, another screen or another height of the main screen, a font or a picture that macOS did not give, or a window that has not drawn yet (`rust/mac/src/keeping.rs`). And every 2 seconds in any case, since LeafPeek cannot see everything, such as waking from sleep. So an old picture is gone after 2 seconds at the latest.
- **On Windows** the same shapes were never painted again. There the two windows are only put on top less often (section 5.3a).
- **The view for the overlay** of `leafpeek run` leaves out what the overlay never reads (`NOT_DRAWN` in `rust/host/src/core/view.rs`). It is made anew at each look, so nothing in it grows old.
- **After a drawing it rests** at least as long as the drawing took, up to 0.1 seconds, so a slow computer draws less often.
- **What it costs a Mac's processor**: in ordinary play 14 drawings of the same shapes in 30 seconds, where there were about 260, and 0 to 3 while a player's shop is open, where there were about 225. The drawing takes 0.01 to 0.02 ms for each picture that is read in play (0.19 to 0.38 before) and 0.08 to 0.16 in a shop (0.37 to 0.72), and the view 0.03 to 0.06 (0.09 to 0.15). Measured 2026-12-29 without a limit on the pictures, with recordings in place of the game and the drawing in memory, without the buttons' windows; the larger numbers of the drawing are for a Retina screen. What macOS itself needs to put the windows together is in no number.

**Before play** (decided 2026-12-25; 6.3a). While the view says `before_play`, the overlay looks as after Hide: the mark and Show alone, with a dot where something is wrong. It does not go altogether, since the player must be able to
reach Settings and Shut down. Show opens it until play, and Hide or "Hide all drawings" there minimizes it again; neither changes what the player hid in play, which counts again once the game is in sight. The settings
window closes when the overlay is minimized by itself, and a capture's countdown goes on. A view whose picture has no place for a moment keeps `before_play`; the overlay of a page that went silent forgets it.

**Keep-out areas.** The dock, the cards and the notices are placed clear of what LeafPeek reads: the view's `areas` (the readers' own rectangles, grown by 4 interface pixels), the minimap cut at its real edge, and a band across the whole width from 24 interface pixels above the status bar. A column over the chat box (its first 500 interface pixels) also ends 150 interface pixels higher, since the chat box is not read. An area counts once it has been there for half a second and is held for 3 seconds after it goes, a card goes back to an earlier column only once it has fitted there for 3 seconds (and 3 seconds after it last changed column), and a card's size grows at once but shrinks only after 3 seconds, so that nothing jumps with a window that flickers. A card is never kept in a column past that column's end: when it no longer fits there, it moves on at once (decided 2026-12-16, the mid-column line cap item's code review). A closed card's held size never carries it past its column's end either: it is cut back to that end, so it keeps a steady height there; a card with "N more" open reaches past that end, down to the band, on purpose. Nor does a held size carry a card onto what lies below it: it is cut back to 8 interface pixels above that thing, in the same way (decided 2026-12-16, the column-hold item). A card with no free place open is folded to its title bar (decided 2026-12-15, the layout's first review), which usually finds one; it unfolds again once it has fitted open for 3 seconds, and the player can unfold it at once, when it is placed open anyway. The title bar keeps its column by the same rule as an open card, so it does not go back and forth between columns (the column-hold item); on the picture where the card folds for want of room, or opens again, it takes its natural place, so its title bar never keeps the room a later card would open in. A title bar fits in a column where its top lies before the column's end, and the cards in a column never move its end down, so at most one title bar reaches past it, by less than its height, unless no column has room before its end: a title bar then goes past a chat-box column's end, over the chat box, rather than being drawn dimmed (decided 2026-12-16, the item after the column-hold item). A title bar that lies past its column's end stays there for 3 seconds before it goes to a place before a column's end, in an earlier or a later column, as long as it still fits where it is (decided 2026-12-18, the dimmed card item). A card that went back to an earlier column, behind the card above, is held there by the same rule too. A card with no place at all is drawn dimmed in the column it is held in, or, when it has none, in the column of the card before it, and counts in that column's width; the cards after it go on from there. While it is dimmed its height is held like any other: it keeps no height from while it had a place, and a held height is cut back only by what it would newly lie on. A card shows fewer lines, never fewer than 4, to stay above a read area or another item in the middle of its column, rather than going below it (decided 2026-12-16, the mid-column line cap item): going down its column, it takes the first place where its fewest lines (4, or all it has) fit, and the room above something it meets counts as a place, ending 8 interface pixels above that thing or at the column's end, whichever comes first. The column's end follows the same rule (decided in that item's code review): where nothing is in the way, the room ends at the column's end. Whether a card fits in its room is judged by its fewest-lines height, held like its other sizes so that it does not come and go; how many lines it shows, by their heights now. So when the room shrinks, because an area opens over the middle of the column or a card above grows, the card gets shorter in place, and it is folded only when not even its fewest lines fit. When a card meets two things at once it moves past the one that ends highest, so no free place is skipped. Opening "N more" keeps a card where it is and shows the lines that fit below it, down to the band or the first thing under it; above an area that is no more lines than the card shows closed, since the card already ends just above the area. When even those are not all its lines, the card **scrolls** (decided 2026-12-16, the Development panel item): at the same height, it shows a window of whole lines from a position the host keeps per card while it runs (never saved; back to the first line when "Fewer" closes it, and never past the last full window when the card loses lines), and its foot holds "Fewer ▴", "Lines a–b of n" (left out where the card is too narrow for it) and LeafPeek's own Up and Down, which move a line and are not among the 30 buttons; a plugin's button outside the window is neither drawn nor counted. Over its body lies a `ScrollArea`, LeafPeek's own shape: it takes every click and drag that is not on a button, and the wheel where the system gives it to the overlay, a whole step a line, smaller steps added up. Only this state takes the mouse, so every other card, and every closed one, lets clicks and the wheel through as before. A plugin's `row` part may ask to be **wrapped** (`wrap`): when it does not fit on one line it is drawn on as many as it needs, broken at spaces (a word longer than a line between letters; a button never split but moved to the next line), with no "…", each line counting toward the 14, and the card is then as wide as a card may be. Rows that do not ask are cut with "…" as before, since plugins line columns up with spaces. Where even a title bar has no free place, or where the player dragged something over a read area, it is drawn at 40% until the pointer is over it; an item description, which follows the mouse, fades what it meets instead of moving it. The places the player dragged things to are kept per picture size, and the folded cards for every size, in `overlay.json`. What is not read (the chat box, game windows no reader knows) is not kept clear, except the minimap's map picture.

**The minimap's map picture** (decided 2026-12-22, work item `2026-12-15-read-the-minimap-s-height-so-cards-start-below-its-map-picture`). It is not read, but a card over it hides what the player looks at, so the cards keep clear of the whole open minimap:

- The first column starts 12 interface pixels below the minimap (the view's `minimap_bottom`), and never above 142. A second column moves only when it crosses the minimap.
- The cards move **down at once**, and **up only after 60 seconds** in which no minimap reached as far. Walking through several maps therefore moves them to the lowest edge met, not up and down at each portal. The minimap's width is held in the same way.
- **After 3 seconds** of a minimized minimap, or of none, the cards go back to 142. A change of map darkens the screen for only about a second.
- Another picture size or interface scale drops what is held at once, and so does a minimap moved up or down by more than 2 interface pixels.
- The dock, the notices and the quiet line under the dock follow the minimap's edge as it is now, never the held one.
- A card the player dragged onto the map picture stays fully drawn, since nothing LeafPeek reads is covered.

Settings opens the **settings window**, a `Dialog` shape: a rectangle with its own boxes, lines, texts and buttons, which a canvas draws above every other shape, buttons included (its background, then its boxes, lines and texts, then its buttons), and which takes every click and drag inside it, and on a Mac every wheel turn, so none reaches the game or a button beneath it (a scrolling card's body takes them the same way, through a window of its own on the Mac ordered above the drawing and below every button, which hands the wheel to the card: see "The dock, the cards and the notices"); it never takes the keyboard. (On Windows a wheel turn goes to the window with the keyboard focus, which is the game: section 5.3a.) Only one is drawn at a time; it is LeafPeek's own and no plugin can send one. On the Mac it is one more window that takes the mouse, ordered above every button window at each drawing, on the overlay's level, so that whatever covers the game covers it too. The window can be moved by its title bar, keeps its size whatever the text size, and lists the plugins with Configure, Start or Stop, Open logs and Report issue for the one chosen; under "On this overlay" it holds the overlay's own settings (Show on game and a switch for each group of the chosen plugin's drawings, the text size, Capture with its delay, and Hide all drawings); for LeafPeek itself it holds View screenshots, Configure, Open logs, Report issue and Shut down, and, at the right end of its first line, Open web UI, which opens LeafPeek's own web page at the address `leafpeek run` prints (decided 2026-12-22; not there where the page is not on this computer). Configure, Open logs, View screenshots, Report issue and Open web UI start the player's own programs (a text editor, Finder or Explorer, the browser), on the player's click, with nothing sent to the game and none of the game's files touched (section 2); Report issue opens a fixed address and sends nothing with it. With the core on another computer, the window says where the settings and logs are instead.

## 13. Tools for program and extension authors

`leafpeek-overlay` is for players, and the only program that is given out. The commands of `leafpeek` are for people who build on LeafPeek or develop it: they build it from the source. Those of `cargo dev` are for work on this repository, in a working copy (CONTRIBUTING.md).

- `leafpeek-overlay`: shows on top of the game what a page in the browser on the same computer reads (`docs/displays.md`). It has no command, and five options. `tools/build-program.mjs` builds it for a site.
- `leafpeek run`: the host (section 12.5).
- `leafpeek host-process`: one player's host, driven through standard input and output, with `--checking` for reading before any plugin
  runs, and told by a message which system the player's browser runs on (`docs/displays.md`).
- `leafpeek browser-share`, `browser-app` and `browser-check`: share the game from a browser on this computer, run LeafPeek and
  its plugins on that, and check what is read from it. `browser-check` stays; the other two and `host-process` will be taken out.
- `leafpeek doctor`: checks the permission, finds the window, prints its drawing size and the font set, takes one frame and says
  whether its size matches, and times 20 captures. It saves nothing unless asked to.
- `leafpeek read [recording]`: prints what the built-in readers read from the running game or a recording, whenever it
  changes.
- `leafpeek events [recording]`: prints what changes in the running game or a recording, as it happens.
- `leafpeek record`: saves a recording (section 14.2) for bug reports and tests, from local capture. Off by default.
- `leafpeek recording`: says what a recording holds, lists them, and cuts out the parts worth keeping (`docs/recordings.md`).
- `leafpeek items` and `cargo dev tables`: the tables of items and maps and what was seen that they lack, and bringing the tables
  up to date (`docs/game-data.md`).
- `leafpeek price`: what a scrolled piece of equipment costs to make (section 12.5).
- `cargo dev collect <guide>`: guided data collection. A **collection guide** (YAML, kept in `guides/`)
  lists steps, each with instructions, the expected window size, the in-game settings the player confirms,
  a duration, a capture rate and a sampling rule. For each step the tool shows the instructions, waits until
  the window has the expected size, asks the player to confirm the settings, then records with a countdown;
  the player can end a step early, redo it or skip it. One guide makes one recording in the format of
  section 14.2. Afterwards it samples distinct frames, pre-fills their labels with the step's display settings
  and lists the recording in the data folder's `collection.yaml` under the building or checking set.
- `cargo dev label`: a page on this computer for viewing recorded frames and writing down or checking their correct
  values. Labels can also be drafted by another program writing the same file; the page picks drafts up,
  and a person marks each one checked.
- `cargo dev minimap-font` and `cargo dev description-font`: learn letters from recordings and pictures (`docs/recordings.md`).
- `cargo dev build-templates`: builds templates from labelled frames. It keeps the stored level digits that the frames do not show,
  and refuses one that differs (if the game ever redraws its digits, remove them from `level.json` first). With `--levels-only` it only adds new level digits from labelled frames (a frame showing the status bar at its own size is used as it is; a
  tall frame of a doubled interface is halved when the badge is an exact double), keeping the stored ones (docs/recordings.md). A refusal is one line
  naming the frame and the reason, and nothing is written.
- `leafpeek check-rules <folder>`: the rules scan from section 2, for anyone's code in Python or Rust.
- **Planned, not built** (milestone 1):
  - `leafpeek build-tables`: builds the EXP table from labelled recordings (section 11).
  - `leafpeek compare`: runs several analyzers over labelled recordings and compares them (section 6.7).
  - The doctor also prints the display mode, and runs every reader and analyzer that is installed and prints what it could and
    could not read, with the reasons and the time each took.
  - `leafpeek.testing`: the same test kit the framework uses for itself: run a reader or analyzer over labelled
    frames and report wrong values and read rates per display mode; replay a recording through the whole engine
    and compare the events with a labelled list; a fake engine that replays events to a plugin, so plugin authors can
    test without the game.
  - Every reader and analyzer counts its successes and its `None` results by reason. Every pass's timing is
    recorded.
- **Planned, not built** (milestone 3): `plugins` and `extensions` subcommands of `leafpeek run`, to install, list, start, stop and
  remove them.
- **Planned, not built** (milestone 4): `leafpeek engine`, an engine with no host, for servers and containers, which receives a
  frame stream and serves plugins; `leafpeek capture-agent` (section 5.5); recording from a frame stream; and a doctor that
  connects to a running engine.
- Nothing is ever sent anywhere by the framework except to addresses configured as described in section 2.

## 14. Testing

### 14.1 Frame tests

**What the tests check today**: the answer books (section 14.4), and for the display modes the status bar's labelled frames at 1× and 2× together (they never leave the owner's computer, so version 0.3 compared them there),
and every window size the game offers under Ideal (likewise). **Planned, not built** (milestone 1): the
other display modes of the table, and the rule below for each reader and mode separately.

The frame collection is **lossless frames captured live** with `leafpeek record`. It is to cover these display-mode
combinations (each window size has only the combinations the game can produce there, section 6.2):

| Window size | Default, filter off | Default, filter on | Ideal |
|---|---|---|---|
| 1366 × 768 | 1× `exact` (the filter makes no difference here, so this is one combination) | | 1× `exact` (same as Default) |
| 1920 × 1080 | 1.40625× `smooth` | 1.40625× `smooth_filtered` | 1× `exact` |
| 2560 × 1440 | 1.875× `smooth` | 1.875× `smooth_filtered` | 2× `copy` |

That is six distinct display modes, plus frames with panels partly covered, panels moved, and a moved window.
Milestone 0 may add combinations it finds (for example a Default whole step).

- Each frame has a label file giving the correct value of everything visible in it, and marking what is
  covered.
- The collection is split into a **building set** (used to make templates) and a separate **checking set**
  (used only for testing), so readers are not tested on the frames their templates came from.
- On the checking set, **for every reader and every one of the six display modes separately**:
  - **any wrong value fails the test**;
  - **at least 95% of the values labelled visible must be read** (not `None`), counted separately for each
    reader in each display mode. 95% is a floor: milestone 1 may raise it from real results, never lower it, and
    it can only be raised after that.
- The game's own JPEG screenshots are never used in tests, not even as an extra check: they lose the detail of
  one- and two-pixel letters (section 10), so a test on them could pass or fail for that alone.

### 14.2 Recordings and replay

A **recording** is a folder with one line-per-entry log file and the pictures it refers to. Entries are, in
time order:

- **frame**: time, window identifier, window geometry, and either a whole lossless PNG, or a list of
  **positioned crops** (each a PNG plus its frame position), which replay reads but nothing writes yet; and, when it was timed,
  how long the capture took;
- **unchanged** (written by `cargo dev record-fast` alone, which keeps up to 60 pictures a second): the time of a picture that
  equals the one before, without a file. Whatever plays a recording passes over it. This entry and the frames of such a
  recording have an `age` where the system tells it: so many seconds before its time the screen had shown the picture;
- **capture failure**: time and reason (section 5.2);
- **window found / lost**: time, window identifier and geometry;
- **note**: time and text typed while recording;
- **step / step end** (written by `cargo dev collect`): a guided step's start, with its identifier, attempt
  number, declared settings and instructions, and its end, saying how it ended (time, early, redo, skip or
  interrupted) and whether that attempt's frames are discarded.

Beside the log file, a recording may hold `samples.jsonl` (the frames `cargo dev collect` sampled for
labelling, one per line with its step) and `labels.jsonl` (one label per frame: its display settings, the
correct values, the values covered or not readable with certainty, who drafted it and who checked it).
Recordings live in a data folder outside the repository (`~/LeafPeekData`, or the folder named by
`LEAFPEEK_DATA`), since whole frames show other players (section 14.5). LeafPeek keeps at most `screenshots_kept`
captures without a category (1000 unless changed): after each capture, and when `leafpeek run` starts, the oldest by
the time in its name is deleted, at most 10 at a time. A capture with a category, a renamed one, one holding anything
besides its picture, and every other recording are never deleted (`rust/frames/src/keeping.rs`).
What the Development plugin collects for a collection task (12.5) is a recording in this format in `tasks/<task>/` in the
data folder, named `<task>-<n>` (`n` one more than the larger of the highest already there and the highest ever given, which is kept in
`tasks/<task>/.last` before each result is started, so a number is never used again), with the
notes `task <task>`; the screenshot limit never counts or deletes these. A result discarded from the panel is moved into
`tasks/<task>/discarded/`, never counted, and its number never given again. `leafpeek recording task-folders` lists the task
folders with the space each uses and marks those with no task file in the checkout it reads. Beside the task folders,
`tasks/events.jsonl` (12.5)
is only ever appended to. The reports filed from the Development plugin's panel (12.5) are recordings of one picture in
`reports/report-<about>-<time>/` in the data folder, each with `readings.json` beside its picture; the screenshot limit never
counts or deletes them either, and LeafPeek never deletes them: an agent does once it has handled each.

The replay source (section 5) feeds a recording through the whole pipeline. For a frame stored as crops, it
builds a frame of the recorded size with the crops placed at their positions and everything else blank. Converting a
recording to crops to make it public, keeping only the panels and anchors the tests need, with other
players' names blurred (section 14.5), is **planned, not built** (no work item yet). Tests that need whole frames are **private
tests**, run by developers who have the recordings, and skipped elsewhere. Everything else runs for any contributor.

### 14.3 Sequence tests

**Planned, not built** (milestone 2; display modes, milestone 1): recorded, labelled stretches of play replayed through the whole pipeline. Two kinds of checks:

- **Rare events** (stint, window, capture, display-mode, panel and identity-check events, and the helper
  events `level_up`, `exp_progress` across level-ups, `died`, `revived`): every labelled event must appear,
  within 1.5 seconds of its labelled time, and no others.
- **Frequent events** (`value_changed` for frequent values): checked exactly only on short labelled sequences
  of up to 2 minutes. On longer recordings only the final accepted values and the helpers' totals are checked.

Sequences cover at least: ordinary EXP gains, a level-up, two deaths in one stint, the status bar covered at
start-up and later uncovered, the status bar covered and uncovered mid-stint, the window minimized and
restored, capture failing and recovering, the game restarting, a character switch, and percentage-only EXP
display.

### 14.4 Other tests

- **Live tests** (section 5.4) need the game open, or show a window that they make themselves. They are left out of every other run (CONTRIBUTING.md, "Live tests").
- **How the tests run.** `cargo dev test` in `rust/` does it, and fails if anything fails (CONTRIBUTING.md, "Running the tests"): several test programs side by side, with the answer books beside them, and
  then the tests of times alone, so that others do not decide them.
- **Answer books** (`rust/books/`) hold what LeafPeek 0.3, written in Python, answered: functions, pictures, evenings of play, and what the commands, the page and the plugin protocol say. Rust must give the same. Where it
  answers otherwise on purpose, the comparison names the case and the reason.
- **The repository's own rules** (`rust/dev/tests/repository/`) are tests too, each with a planted fault that it has to find: the rules of section 2 over all of `rust/`; no tracked picture that may show players' names; every value
  and field of a reader sorted into the player's own words and those that a report withholds; the library apart from the site's app; the built web app, the reader's worker and the look's files as their
  sources are now; one version everywhere; no fixed wait in a test.
- **What the computer gives is handed in:** clock, time zone, disk, network and system calls are arguments, so a test has made-up ones and touches neither the player's files nor the internet.
- **Browser and desktop compared:** both read the same made pictures of every kind of panel, the browser with the files that a web page gets ([docs/browser-reader.md](browser-reader.md)), and every value, reason, area and event must be
  equal. The kept pictures are compared by hand, by a command that prints only counts.
- **State tests** for acceptance rules, groups, gaps, stints, identity check, the helpers and event delivery
  (including subscription limits) use made-up observations and need no frames.
- **Isolation tests** (`rust/host/tests/`, `rust/leafpeek/tests/breaks.rs`): a plugin that crashes, one that never reads its events and one that writes
  nonsense must leave the others working. **Planned, not built** (milestone 3): the same with two extensions, one that crashes
  and one that never answers, with the right `problem` and `subscription_closed` events, and plugins and extensions
  added and removed while the engine runs.
- **Protocol tests** (**planned, not built**, milestone 3): a plugin in another language receives the events of a sequence test
  in order, and resumes correctly after its connection is cut.
- **Remote tests** (**planned, not built**, milestone 4): the sequence tests run with frames sent by a capture agent over a network connection to an
  engine in a Linux container, with whole frames and with areas only, and must give the same events as running
  locally (times taken from the frames, so delay does not matter). With areas only, events about panels that
  open later may come up to one whole-frame interval later (section 5.5); the tests allow exactly that.

### 14.5 Privacy and copyright of test data

Frames show other players' names and chat. The public repository holds only **cropped panel areas** that tests
need, with other players' names blurred. Whole frames stay on the developer's own machine. The label files
record which areas were blurred, so readers are not tested on them.

**The one exception: the README's pictures** (decided by the owner on 2026-12-26). They may show the real game under LeafPeek's
overlay, so that a reader sees what a player sees. It holds for the finished pictures in `docs/screenshots/` alone, and only so:

- Every name of a player or guild, every shop title and all chat is covered with full black before the picture is saved. It is never blurred, since a blur can be undone.
- What is covered is a list of boxes for each picture (`rust/dev/src/making/readme/on_the_game.rs`), not a search that could miss one. A person looks at each picture before it is committed.
- The seller, the character and the market's history that LeafPeek shows in them are invented.
- The frames they are made from stay in the data folder.

When a task needs a picture that shows players' names (nameplates, chat) inside the repository's folders, for example beside
a test, its file name must end in `.untracked.png`. `.gitignore` ignores that ending in every folder, so such a picture never
reaches the public repository, and `rust/dev/tests/repository/pictures.rs` fails if one is tracked anyway (as `git add -f` would
do). Other machines and fresh clones do not have these pictures, so a test that uses one must pass over it where the picture is
absent, and name the file. No test does today. The
ending is not a place for whole frames or recordings: those still stay in the data folder.
A report's `readings.json` (12.5) holds other players' words as `"withheld"` (`WITHHELD` in rust/telling/src/readings_file.rs), and
the report itself stays in the data folder like any whole frame.

**What leaves a player's computer with a reported problem** (the official site alone, decided 2026-12-23, and the picture on 2026-12-24): the player's own words, details from a fixed list of fields that the player sees first, and one picture if the player adds it, covered but for the parts that section 12.5 names. No text of the log and no
character's name is on that list; `official-web-app/docs/design.md`, "Feedback", says how that is kept.

## 15. Package layout

What exists, folder by folder. Files that are planned are named by their milestones (section 17).

```
LeafPeek/
  rust/                    # LeafPeek itself: one folder for each package
    types/                 # values, events, settings and the messages of all surfaces
    picture/               # pixels, colours, search and letters, without any package from outside
    reader/                # finds the panels and reads them; the tables of items, maps and equipment
    engine/                # accepted values, stints, events, learned items, and the loop
    helpers/               # level-ups, EXP progress, deaths, gains, rates, covered parts of a list
    plugin/                # what a plugin builds on
    market/                # the Market Analyzer, the one bundled plugin that is still written in Rust. The others are in plugins/
    development/           # the Development plugin, for the developers' program alone
    files/  yaml/          # files on the disk or, in a browser, in memory; settings files
    look/                  # the look's values, made from leafpeek/look/look.json
    telling/               # logs, what is being read now, and a report's readings
    around/                # what the host and the overlay are handed: the time, a pause, and the logs with their files
    host/                  # settings, plugins and their programs, and what the displays are shown
    screen/                # what a view of the host looks like on the overlay, and what its buttons do
    link/                  # the overlay's connection with a page in the browser, and taking a port
    server/                # the local page's server, and item icons
    overlay/               # where everything on the overlay stands, without a call to the system
    overlay-program/       # the program `leafpeek-overlay`, which draws what a page in the browser reads. It uses no package that takes pictures or starts programs
    system/                # what LeafPeek asks of an operating system (section 5)
    mac/  windows/         # how each system does it: finding the game's window, drawing over it, being asked to stop
    mac-dev/  windows-dev/ # the same for developers' programs: taking pictures, https, starting programs. These four are the only places with system calls
    frames/                # recordings, clips, labels, and pictures sent as differences
    keeper/                # the program `leafpeek-keeper`, which saves what a developer's page in the browser collects, with the collector of `leafpeek run`
    leafpeek/              # the developers' program: its commands (section 13)
    web/                   # the entry points for the worker of a web page
    python/                # what Python does differently, where an answer of LeafPeek depends on it
    dev/                   # the developers' commands and the comparison with the answer books
    books/                 # the answer books and their pictures (section 14.4)
    approved.toml          # the packages from outside that may be used, each with its reason
  leafpeek/                # data that the program holds, no code: letters and small pictures (builtin/templates/), the tables (tables/),
                           # the look, the plugins' manifests, the settings' list, the sentences for reasons, and the built web app (host/web/app/)
  plugins/                 # the bundled plugins that are written with the plugin kit, and what is built of them: Party Quester
  web/                     # library/ (@leafpeek/web), local-app/, next-check/ (12.5)
  official-web-app/        # LeafPeek's own site, no part of the library (section 1)
  tools/                   # programs for Node: what builds LeafPeek for a release and for web pages, and what the browser tests stand on
  guides/                  # collection guides for `cargo dev collect`
  tasks/                   # collection tasks for the Development plugin, one file per task (docs/recordings.md)
  tests/                   # the tests for Node (node/, browser/), and pictures and cases that the tests in Rust and TypeScript read
  docs/
```

**Which package may use which:** `types` uses none of LeafPeek's own but `python`; `reader`, `engine`, `helpers`, `plugin` and `market` know neither a disk nor a system, so that they run in a browser; only `mac`, `windows`, `mac-dev` and `windows-dev` call the system. `around`, `screen` and `link` use neither `host` nor `engine`, so that the overlay is a program without them. `overlay-program` may use `around`, `screen`, `link`, `overlay`, `look`, `picture`, `files`, `python`, `system`, `telling`, `types`, `yaml` (to build `telling`), and `mac` or `windows`; a test compares.

**Packages from outside** are those in `rust/approved.toml`, each with its reason, and no others: `leafpeek check-rules rust/` fails on any other. The owner approves each before it is added. Their exact versions are in
`rust/Cargo.lock`, and their licences go out with the overlay, for the packages that it holds. Whoever only plays needs none of this, and no Rust.

**In a browser** the same packages run as WebAssembly, in one file ([docs/browser-reader.md](browser-reader.md)). LeafPeek itself fetches nothing for it, so section 2 holds.

- The texts of the licences go out with the files. The build stops when a part has none.
- What is made is public. So only files that Git tracks go into it, and no folder of whoever built it.

## 16. Knowledge taken from the reference project

General ideas:

- Read with the game's own lettering, not general text recognition.
- Return nothing rather than a guess, and check values against each other.
- Accept plausible changes at once and hold only unusual ones.
- Capture the game window alone on Mac, at the game's drawing size.
- Model the game's display settings (UI Size, filter), including that the filter makes no difference at 1× and
  does not exist under Ideal, and draw templates the same way the game does (the filter and drawing: **planned, not built**, milestone 1).
- Detect a character switch before trusting new values.
- Keep EXP lost on death separate from EXP gained.
- Keep every operating-system difference behind one interface.

Specific cases: the reference's main file handles many game situations that LeafPeek must also handle, such
as deaths, undoing a misread, the level-up wrap, percentage-only EXP, a see-through inventory over the mesos box,
and windows partly off screen. Milestone 0 produces a written list of every such case, each marked "framework",
"helper", "example program" or "not needed".

### 16.1 Other projects that read the game's screen

Two websites show live prices from the game's Free Market and let players import shop listings by screen
reading. Both were looked at on 2026-12-01 (meso.watch's own pages could not be read, because the site blocks
automated readers; what is known comes from search results and a copy of its reader kept in another project's
repository):

- **cozy.markets** has a public Windows desktop app (`github.com/cozy-markets-dev/fm-overlay`, no licence file,
  so all rights are reserved: it can be learned from, not copied). It finds the shop window by matching its
  buttons, reads text with a general text-recognition model (RapidOCR), matches item names against another site's
  item list with fuzzy matching, and detects the UI scale by trying the "LV." badge at several sizes, much as
  section 6.2 plans. Its tests use saved screenshots across window sizes and UI scales. **Warning:** its
  released version also reads the game's network traffic, and it finds the channel by asking Windows which
  server the game is connected to. Both go beyond reading the screen and are forbidden in LeafPeek
  (section 2).
- **meso.watch** reads shops in the browser through screen sharing. It uses no text-recognition model: it
  finds the shop header by matching at a range of UI scales, then reads names and prices against a hand-built
  table of the game's pixel lettering at 1×, skips any row it is unsure of, and corrects names against an item
  list. That is the same approach as LeafPeek's, which is encouraging. It is not open source, and its terms
  forbid reuse without permission, so nothing is taken from it.

LeafPeek reads the world and the channel from the screen on which the player chooses them (sections 6.5 and 7.4).

Lessons taken: the approach of sections 6.2 to 6.4 is the one both successful tools converged on; a Free Market
shop panel is a good candidate for an extension, using the item table of section 11.

### 16.2 RuneLite as a model for the host and plugins

[RuneLite](https://github.com/runelite) is a widely used open-source client for Old School RuneScape with
community plugins. It is not the same situation: RuneLite is the game client itself and reads the game's state
directly, which LeafPeek must never do. But its plugin system is the best-known example of what LeafPeek's
host and plugins should feel like. Ideas taken:

- **One program players run** that hosts everything (our host, section 12.5).
- **Plugins turned on and off while the program runs**, each with clear start-up and shut-down steps (our plugins
  and extensions, started and stopped by the host).
- **One central stream of events** that plugins subscribe to (our events, section 7.5).
- **Settings screens generated from what each plugin declares**, so plugin authors write no settings interface
  (our manifests).
- **A community catalogue** (RuneLite's Plugin Hub, whose plugins the project reviews and builds from their
  source code). LeafPeek does not run a catalogue: distribution is left to others, and the host runs what
  the user adds. A catalogue could be built on top later by anyone.

Differences on purpose: RuneLite plugins all share one Java process and are protected by review, not isolation.
LeafPeek runs each plugin in its own process, so one cannot stop another (section 12.3). The same for each third-party
extension is **planned, not built** (milestone 3, section 12.6).

## 17. Milestones

Each milestone's "done when" must be met in full before the next starts.
One exception: on 2026-12-12 the owner put Windows (milestone 6) ahead of milestones 4 and 5, so its work starts now.

### Milestone 0 — Investigation and recording tools

Builds `leafpeek record` (with the recording format of section 14.2), `leafpeek doctor` (without readers),
`cargo dev label`, the replay source, and a findings note (`docs/findings-m0.md`) that answers each question
below. **Every answer points to its evidence**: saved frames or recordings for questions about what the game
draws, and logs, timings or written notes for the others.

1. Does ScreenCaptureKit, used through the `FrameSource` interface from Python, capture the game window
   repeatedly (at least 10 minutes at 4 per second) and give the right reasons for permission denied,
   minimized, covered by another window, resized, and `close()` during a capture? *(Evidence: a recording with
   its failure entries, and logs.)*
2. Does `CGWindowListCreateImage` still work on macOS 26? *(Evidence: a log and a frame.)*
3. Is the frame size equal to the game's drawing size on a Retina screen, with CrossOver's high-resolution mode
   at its current (off) setting? *(Evidence: frames.)*
4. Where is the interface laid out, and how is it enlarged, for every combination in section 14.1? Does it match
   section 6.2, including that 1× looks the same whatever the setting, and what Default does at a whole-step
   height? *(Evidence: frames.)*
5. Can the filter be imitated by drawing 1× templates (section 6.2), closely enough to read without errors?
   *(Evidence: frames and a measurement.)*
6. Which EXP display formats exist (number and percentage, percentage only, others)? *(Evidence: frames.)*
7. Which font does each kind of on-screen text use (status bar, names, chat, EXP lines, minimap title)?
   *(Evidence: frames.)*
8. How long does one capture take, at each window size? *(Evidence: timing logs. Full-pass timing waits for
   milestone 1, when readers exist.)*
9. What are the macOS permission prompts and reminders when running from a terminal? *(Evidence: written notes
   and screenshots of the prompts.)*
10. The list of game situations from the reference project (section 16). *(Evidence: the written list, with the
    reference's code locations.)*

**Done when** every question has an answer with its evidence, and the lossless frame collection of section 14.1
exists and is labelled for the status bar.

### Milestone 1 — Analysis: extension and analyzer interfaces, and the status bar

The extension interface (panels, readers, value definitions, group checks, templates) and the analyzer interface,
display mode detection, font set detection, and the built-in status bar panel with the EXP, level, HP, MP and
character-name readers and their group checks — all registered through the extension interface. The
`leafpeek.testing` frame-test kit and `leafpeek compare`. `leafpeek build-tables` and the first frame-built
EXP table (section 11). Full-pass timing.

**Done when** the frame tests in section 14.1 pass on the checking set for every reader in each of the six
display modes (no wrong values, and at least the minimum share of visible values read), and the example extension
in `tests/` loads inside the engine and passes its own frame tests through the test kit.

### Milestone 2 — State, events, helpers, embedding, and the first example

Value acceptance, groups, gaps, stints, identity check, events, subscriptions (with the limits of section 7.6),
the helpers (level-ups, EXP progress, deaths, rates), the embedding interface (section 12.2, including several
engines in one process), and the EXP tracker example, embedded, with a Tk overlay.

**Done when** the state tests pass, every sequence test in section 14.3 passes, two engines replaying different
recordings in one process give the same events as each does alone, and one recorded and labelled hour of real
play passes the rare-event checks with correct final values and totals.

### Milestone 3 — Plugins and the host

The plugin protocol and its Python kit, the recent-events buffer and resuming, the host with its plugin and extension
manager, worker processes for extensions, and adding and removing both while running. The EXP tracker becomes a
plugin, and a second plugin that uses no EXP (a map-visit log, from `map` and stint events) is added. The
built-in map name, mesos and party size readers.

**Done when** the isolation tests and protocol tests in section 14.4 pass, both plugins can be installed, started
and stopped while the host runs, frame tests pass for the new readers, and sequence tests cover map changes.

### Milestone 4 — Frames from elsewhere

The frame stream, the capture agent, sending areas only, the engine running in a Linux container
(`docker/`), the shared-secret token and encrypted connections, and the embedding example that receives frame
streams from several agents.

**Done when** the remote tests in section 14.4 pass, including from a capture agent on one computer to an engine
on another, and the embedding example runs two engines fed by two agents at once.

### Milestone 5 — Proving the interfaces, then the freeze

A third, separate package outside the LeafPeek repository that adds its own reader through the extension
interface (for example, reading which buff icons are showing), and a second analyzer that reads some built-in
values a different way (for example, a general text-recognition library), compared with the built-in one using
`leafpeek compare`. An AI-model analyzer is welcome as an experiment but not required. Then the public
interfaces are reviewed against what all five uses in section 1.3 needed and, if they were served well, frozen
as version 1.0, and the warning for old stint event names (section 12.5) is removed.

**Done when** the outside extension passes its own tests using only the public test kit, the comparison report
for the second analyzer is written down, and the interface review is written down.

### Milestone 6 — Windows

Windows platform layer and Windows font set.

**Done when** the platform contract tests and the frame tests pass on Windows, and a capture agent on Windows
feeds an engine on another computer.

It was started ahead of milestones 4 and 5 at the owner's request (2026-12-12), but it cannot be closed until the capture
agent and frame stream of milestone 4 exist, because its "done when" needs a capture agent on Windows.

Chat reading is not scheduled. It needs its own design first (section 18).

**Wanted later, not scheduled:** the player's position on the minimap. The work item "Read more of the game's screen" holds the
list; what else it named, except chat, is read by now (section 6.5).

## 18. Open questions

1. **Licence.** MIT, like the reference project, is the suggested default. The item and map tables carry OSMS Data
   Explorer's CC BY 4.0 credit (`docs/game-data.md`), which does not cover the items' icons (© Nexon, not shipped).
2. **Frame rate and resource use.** Is 10 pictures a second the right default? The owner chose it on 2026-12-28, in place of 4; the player can choose 1 to 20 or no limit (section 5.5).
   What it costs the processor and the battery, whether the game stays as smooth, and how many a Mac reaches are to be measured with the game open.
3. **Several game windows.** The first version follows the largest game window only. Is more than one needed?
4. **Python version.** No question any more since 0.4: LeafPeek is written in Rust, whose exact version stands in `rust/rust-toolchain.toml`. (Settled on 2026-12-13 for version 0.3: Python 3.13 or newer.)
5. **Chat.** Not in the first release. A separate design must cover: whether whispers are ever exposed, users
   turning chat reading on explicitly, what the event feed may pass on, and the "You received EXP (+N)" lines
   as a source of gross EXP.
6. **Whisky.** Which fonts does it substitute? Needs a Whisky user's frames.
7. **Trusting plugins and extensions.** Separate processes stop one program from breaking another, but each still
   runs with the user's full access to their computer, like any program they install. Since 2026-12-29 this holds for
   local development alone: players' plugins run shut in, in the browser (section 16.2). Should the documentation at least explain how to run an
   engine in a container to limit what extensions can reach?
8. **NiaDB's permission.** Settled (2026-12-26): not asked for, since LeafPeek uses none of its data (section 11).
9. **Frame rate for hosted services.** How low can the frame rate and how small the areas sent go before events
   are noticeably late or missed? Milestone 4 measures this.
10. **Overlays across machines.** Answered (2026-12-15, plugin-architecture item): one overlay, the host's, draws every
    plugin, either of the host on the game's computer or of a page in a browser there (12.5, 12.8; 2026-12-23). Plugins
    do not draw windows of their own.
11. **Resource use with many engines.** A hosted service running many engines, each with several extension
    processes, may run short of processor time, which could cause `timed_out` readings under load. In version 0.3 the readers
    of one process also competed for Python's global lock; since 0.4 there is none.
    Milestone 4 should measure this before anyone relies on large numbers of engines per machine.
12. **Situations the reference project handles and this design does not** (milestone 0, question 10): 24 of them, listed in
    `docs/findings-m0-situations.md` under "Not yet in the design". Each is settled in the milestone that builds the part
    it concerns. Four would give wrong values under the rules as written, so they come first:
    - the cursor or a pop-up hides some digits of mesos, HP or MP and leaves a believable shorter number, which is
      accepted at once (sections 6.3 and 7.2);
    - with a percentage-only EXP bar, a level misread too high twice is accepted, and the true level is then refused
      for the rest of the stint (7.2, 7.4);
    - a repeated misread of a lower EXP is accepted however large the fall, and can be announced as a death, although a
      death costs at most about 10% of the level's EXP (7.2, 8.3);
    - playing alone shows no party list, so the last party size would stay for ever (7.3).
13. **Pictures from browsers are video frames.** On 2026-12-05 Chrome on a Mac delivered shared windows and screens
    as NV12 (colour once per 2 × 2 block, in a reduced range), which the readers of that day could not read; the Mac's
    own capture of the same window could be read. Since then the status bar is read from them, doubled and at normal
    size (section 6.2, "Near copies from a browser"); the inventory, shops and item names at double
    size, but not yet at normal size. Either the readers learn to tolerate the rest, or players run a small capture program, or browsers on other
    systems turn out to deliver exact pictures. Measured in the work
    item about sharing from a browser (`spec/browser-capture-findings.md`); the owner has not chosen yet.

14. **What `leafpeek run` saves by itself, before LeafPeek is shared.** The core's `record_moments` and
    `debug_pictures` settings are on by default (decided 2026-12-08, while the owner is the only player): recordings
    and debug pictures show other players' names and chat. Review these defaults before LeafPeek is first shared with
    other players.

## 19. Review history

Up to 27 December 2026 LeafPeek was written in Python, and the entries until then name its files. They are at the tag `last-python`.

Section numbers in each entry refer to the document as it was at that time.

**Round 1 (2026-12-01)**: multi review by an adversarial spec reviewer, Codex and the local model. All three
said to proceed after fixing blocking issues. Changes made as a result:

- Added the UI Size and filter display settings, display mode detection, and support for all of them from the
  start.
- Frames are captured at the game's drawing size; coordinate kinds are defined; capture returns a reason when it
  fails.
- Templates and tests come from lossless live frames, never the game's JPEG screenshots.
- Replaced "two identical readings in a row" with acceptance by kind of change.
- Added the observation step, so EXP, percentage and level are checked and recorded together.
- Added sessions, sequence numbers and event ordering.
- Hidden values keep their last value with a "visible" flag.
- Readers check their own area, so a covered value is not misread.
- Font set detected from frames rather than chosen by operating system.
- Added polling for programs with windows and per-subscriber delivery threads.
- Rewrote every milestone's "done when" to be checkable; added the read-rate floor and sequence tests; moved
  recording tools to milestone 0; added a second program before freezing the interface; moved Windows ahead of
  the event feed; removed chat from the first release.
- Reworded the rules so that what the framework does for itself is clearly allowed, and described the source
  scan as an early warning rather than enforcement.

**Round 2 (2026-12-01)**: narrow multi review of the round-1 changes. Changes made as a result:

- Display mode: 1× is one display mode, since the drawing method makes no difference there; Ideal has no filter;
  detection uses artwork anchors only, retries every pass while unknown, and is never triggered by covered areas
  (6.2). Whether the filter can be imitated is a milestone 0 question, with stored per-scale templates as the
  fallback (6.2, 10).
- Groups of values are accepted or held together; "confirms" is defined per value, allowing EXP to keep rising
  (7.2). Levels never go down.
- Capture failures start a gap instead of ending the session; what ends a session is listed (5.2, 7.4).
- The first value in a session is announced as `first` and never treated as a change; a covered status bar at
  start-up is handled (7.3).
- Character switches go through an identity check before any value is accepted (7.4).
- Deaths: defined inputs, `revived`, at most one `died` per death, the EXP lost is measured rather than taken
  from rules; EXP progress can be negative (8.2, 8.3).
- Every subscription gets its own copy of events; frequent events have a limit; other events are never dropped,
  and a stuck subscription is closed with a message rather than growing without limit (7.6).
- Event order within one observation is fully defined (7.5).
- Percentage-only display is an explicit exception in the level-and-EXP group check (6.6).
- Public recording format with positioned crops and capture-failure entries; private tests are marked (14.2).
- Milestone 0 evidence can be logs and notes where frames cannot show the answer, and times capture only;
  milestone 1 lists its six display modes and states the read rate per reader per mode; milestone 2 checks rare
  events exactly with a time tolerance and frequent events only on short sequences (14, 17).

**Restructure (2026-12-01)**: at the project owner's direction, the document was restructured around the
framework's real purpose: a base for **any** read-only analysis tool, with the EXP tracker as one example.

- Layers: platform, screen reading, state and events, an optional helper library, programs (1.1).
- An extension interface for panels, readers, value definitions, group checks and templates, used by the
  framework's own readers too (6.3–6.6, 7.1, 12.3).
- Generic `value_changed` events for every value; EXP gained, level-ups and deaths moved out of the core into
  helpers built on the public interface (7.5, 8). The project owner's question of whether death losses count
  against EXP per hour is left to each program: the helper reports net progress, gained and lost.
- Tools and the test kit are offered to extension authors (13).
- The interface freezes only after an EXP program, a program without EXP, and an outside extension (1.3, 17).
- Fixed tables: built first from our own recordings; NiaDB is asked for permission to include meowdb.com's tables, which their reuse policy requires (11).

**Round 3 (2026-12-01)**: a single final check of the round-2 fixes and the restructure, by the adversarial spec
reviewer, agreed beforehand as the last review round. It found 12 problems in this revision; all were fixed
without a further round:

- Display mode: the other whole step is a candidate again (the reference project saw Ideal at 1× on a window
  1440 tall); a fixed panel staying absent triggers detection, catching a switch between Default and Ideal;
  a filtered mode at an unrecorded scale is reported as unsupported (6.2).
- Acceptance rules for several values at once live on the group check, and the core holds no EXP-specific
  rules; a held EXP fall is thrown away when a later reading is back at or above the old EXP, so a one-frame
  misread can no longer be confirmed (6.6, 7.1, 7.2).
- Percentage-only display applies only when that layout is positively recognised; switching between exact and
  estimated EXP never looks like a change (6.6).
- Identity check: exact triggers, and a 30-second fallback to level-and-EXP continuity when the name cannot be
  read (7.4).
- Helpers run through a synchronous helper interface with declared dependencies, so helper event order no
  longer depends on the order programs turn them on (8).
- Deaths: a character already dead when a session starts is not announced; `died` waits briefly for the EXP
  fall, and `death_updated` reports it if it comes later (8.3).
- Every event kind is either frequent or not, including helper and extension events (7.6).
- Readers have a 50 ms time limit on the capture thread (12.3); the 95% read rate is a floor (14.1).
- Extensions found through entry points load only when the user turns that on (12.3).

Also at this point: the rules now forbid asking the operating system about the game's network connections
(section 2), after one of the market tools in section 16.1 was found doing so; and meowdb.com's reuse policy
was found to require permission for whole tables, so tables are built from our own frames first (section 11).

Rejected suggestions: monitoring system calls at the operating-system level to enforce the rules (far more than
this project needs); leaving event ordering to programs (the framework orders events itself); rerunning the
milestone 0 investigation in a way other contributors can repeat (it is the project owner's own investigation,
and the public recording format covers what contributors need).

**Remote frames, analyzers, apps and the host (2026-12-01)**: at the project owner's direction, after checking
the design against four scenarios it did not support:

- Frames can come from anywhere: local capture, a capture agent on another computer, a container or virtual
  machine, an embedding application pushing them, or a recording; the frame stream reuses the recording format
  and must stay lossless; engines can ask for areas only (5.5). Accounts, access and keeping frames are the
  hosting application's responsibility, not LeafPeek's (1, 2).
- An analyzer interface lets other ways of reading the screen (text-recognition libraries, local AI models) be
  chosen per value, run in shadow mode, and compared on labelled recordings; analyzers that can guess must have
  every change confirmed (6.7).
- Programs are apps in their own processes, talking to an engine through a WebSocket app protocol with a Python
  kit; the local event feed, previously the last milestone, became the main way programs connect (12.3).
- Third-party extensions run in their own worker processes, so a crash or a hang stops only that extension (12.6).
- A host installs, starts and stops apps and extensions while it runs, with settings from each app's manifest,
  modelled on RuneLite (12.5, 16.2). Distribution of apps is left to others.
- Engines keep no global state, so one process can run many (12.2). Milestones reordered: apps and the host
  (milestone 3), frames from elsewhere (4), the interface freeze (5), Windows (6).

**Round 4 (2026-12-01)**: a narrow review of the change above, by the adversarial spec reviewer only, at the
project owner's direction. It found twelve problems in the change; all were fixed:

- Every call into third-party extension code runs in its worker process with a time limit and a safe default
  answer, including panel finding and acceptance rules (12.6).
- Helpers in worker processes: sequence numbers wait for every helper; a restarted helper starts as at a session
  start, so no death is announced twice, and says its totals restarted (12.6).
- Areas-only streams send a whole frame every 5 seconds, so panels opening later are found; the instructions an
  engine can send an agent are listed; a dropped stream is a capture gap; supported frame rates are 1 to 10 per
  second (5.5, 5.2).
- Helpers stay on until the engine stops, so a connection drop loses nothing (12.4); an engine run identifier
  makes resuming after an engine restart safe (7.6).
- Engine names route frame streams and apps to the right engine (12.2); containers require a token (5.5).
- All values of a group come from one analyzer; analyzers that can guess need agreement with another analyzer,
  not just later frames (6.7).
- Each app and extension is installed in its own Python environment (12.5, 12.6); removing and re-adding
  extensions mid-session is defined (12.6).
- Moved to open questions: resource use with many engines (18).

**Plugin architecture, spec review (2026-12-08) and review round (2026-12-15)**: the plugin-architecture item, under the
item about serving many players. An adversarial spec review on 2026-12-08, then two Codex review rounds and a final check on
2026-12-15. Changes made as a result:

- Plugins bring no HTML: a plugin's panel is UI parts, drawn by the web app and the overlay; plugin pages go (12.5).
- The overlay can be a client of a server, joined to a player's sign-in; section 2 says what it may receive
  and send (2, 12.5, 12.8; open question 10 answered).
- A browser's window share is placed on the game window's whole frame, checked against the frame's size times the
  screen's scale, rather than guessed from the picture's size; any other share shows a warning (12.8).
- Pairing an overlay is bound to a secret only the overlay holds, so a code seen or guessed gets no token.
- Every plugin's data is kept per player on a server; pooling the Market Analyzer's scans is a later item.

**Combined review of UI parts and the overlay canvases (2026-12-15)**, and the plugin output item's spec review
(2026-12-16):

- The host reads a plugin's output as it arrives instead of pausing after each line, keeps only the newest unchecked
  drawing, and limits reading and checking by its own steps and a fifth of its time (12.5, "Reading a plugin's output").

**The mid-column line cap (2026-12-16)**: the new overlay layout's review round 2, finding 4, decided in this item, with its
own spec review:

- A card takes the room above an area or item in the middle of its column at fewer lines (at least 4), rather than going
  below it or folding (12.8, "Keep-out areas"). The reason: fewer moves when windows such as the inventory come and go,
  since the card keeps its top and only gets shorter. The trade: a card may show 4 lines above an area where the whole card
  would have fitted below it or in an empty column beside it, and "N more" cannot show the rest while the area is there.
  The owner judges it at qa; the smaller fallback is to use the room above only when the card would otherwise fold.
- The column's end follows the same rule (decided in this item's code review round 1, replacing the spec's "the column's
  end is different"): a card whose room shrinks there gets shorter in place, down to its fewest lines, rather than folding
  for 3 seconds. One rule for all of a card's room, and one move fewer.
- The column hold never keeps a card past its column's end (code review round 1): a card that no longer fits in its column
  moves on at once. It goes back to an earlier column, as before, only after it has fitted there for 3 seconds.
- The column-hold item (2026-12-16) followed from these reviews. A title bar folded for want of room is held in its column
  like an open card, since with each picture it went back and forth between columns. A held size meeting something below a
  card is cut back to 8 interface pixels above it rather than to the card's height now, which made a neighbour's drawn
  height, and so the room below it, follow its lines with each picture. On the picture where a card folds for want of room,
  or opens again, it takes its natural place, since holding its title bar in the column it had open put it in the room a
  later card needed and folded that card for 6 seconds (the item's review round 1); a fold itself is never delayed. The
  trade: a folded title bar can keep a later column for 3 seconds while an earlier one has room, and a card can show a
  little empty space at its bottom for 3 seconds, so a card below it can wait up to 3 seconds longer to open.
- The item after it (2026-12-16, from the column-hold item's code review) closed three more gaps. A card with no place at
  all, drawn dimmed in its column, now counts in that column's width and leaves behind no empty columns its search made, as
  a placed card does. So where the card's place, when it has one, is in the column it is drawn dimmed in, the next
  column's x no longer depends on whether it had a place. Where its place would be in another column, the next column's x
  could still change with it; the dimmed card item below closed that. A card whose natural place went
  back behind the card above is held in its column like any other card, rather than moved at once by the rule that keeps
  cards in order, since there the order is not kept either way; its title bar used to jump between two earlier columns for
  a picture as the room in one came and went. And a column's end is no longer moved down by the cards placed in it: its
  "never above its top plus a title bar" counts only what lies above the column before the cards (the areas, the dock, the
  notices and dragged cards), and a title bar fits where its top lies before the end. Before, any number of title bars
  could stack under a card that filled a column over the chat box, past its end, while another column had room. One title
  bar may still reach past the end by less than its own height: requiring the whole title bar before the end folds the long
  plugin's card at 1366 x 768 and 150% text size, where the Debugger's title bar reaches 4.5 pixels past the end. And a
  title bar with no place before any column's end goes past a chat-box column's end, over the chat box, as its last resort:
  drawn dimmed instead, in its first slot, it usually lay over the band, which is read.
- The dimmed card item (2026-12-18, from that item's review round 1) applies the same holds in three places that had none. A
  card with no place is dimmed in the column it is held in; dimmed in the column of the card before it, it went back and
  forth with its place, and moved the cards after it. A title bar past its column's end is judged by the end it was placed
  by, and held there from a later column too, since such a place is a last resort wherever it is. And a dimmed card's height
  is held from when it was first dimmed; cut to its height now, it moved the title bars below it with each picture. The
  trade: a title bar can stay over the chat box for 3 seconds after a better place opens, and a dimmed card can lie over the
  status bar's band where it lay over an area before, or the other way round.
- Two items of 2026-12-18 on what the layout remembers of a card.
  - A card whose "N more" the player opened keeps its held height past its column's end also while its lines are back at its
    cap and it is drawn closed; cut back there, a card over the chat box was drawn past the end and cut back by turns, and moved
    the card below it (work item 2026-12-18-overlay-layout-a-card-with-n-more-open-over-the-chat-box-keeps-its-height-while-its-lines-change).
  - A card missing from the pictures for 3 seconds, the time the layout holds everything else, comes back as a new card: its
    width, heights, column and fold for want of room are forgotten, by the times the layout is given. Missing for less, it keeps
    them, so a plugin's brief restart moves nothing. A card whose drag begins or ends forgets them at once, since its place was
    the player's (work item 2026-12-18-overlay-layout-a-card-that-was-hidden-or-dragged-comes-back-without-its-old-column-and-sizes).

**Counting EXP without a level, review round 1 (2026-12-16)**: a multi review of the item that counts EXP while the level is
not read. Changes made as a result (7.2, 6.6):

- The next level, told from the needs, also needs the EXP to fall: the same EXP read at 50.00% and then at 40.00% is a
  misread, not a level-up.
- Both percentages must be at least 0.5% for the needs to tell anything; just after a read level-up the needs are compared
  as before.
- A group's `resolve` may answer **ignore**, so readings without a level do not throw away a held change between two read
  levels.
- A level read twice replaces a value accepted without a level whose need is too high, so counting does not stop for the
  rest of a stint.

**Counting EXP without a level, review round 2 (2026-12-17)**: a multi review of the fixes for round 1. Change made as a
result (7.2): a level read twice replaces a value accepted without a level only when the two readings' needs agree too, so
a first level read with its EXP misread once is not confirmed by the true reading after it and counted against it. A read
level with a percentage below 0.5% still compares the needs with the wide allowance, as before this item; that is a
separate item.

**Counting EXP without a level, review round 3 (2026-12-18)**: an adversarial review of the whole item. Changes made as a
result (7.2, 6.6):

- While a level is accepted, a reading without one that is neither of that level nor of the next waits, as before this item.
  Accepted without a level, as round 1 left it, a misread confirmed once stopped the count in a stint whose level was read.
- A group's `resolve` no longer has the answer **ignore** that round 1 added: those readings no longer reach it.
- A level-up while the game was hidden is counted as an estimate again once the new level is read. Round 1 had left it without
  an amount.
- The reason given for accepting a wrong value held only for a stint whose level was never accepted; the text says so now.

**The local web app, review round 1 (2026-12-17)**: decided by the orchestrator from the adversarial code review:

- `PollingConnection` waits a second, not 200 ms, after a view whose text is over 300,000 bytes (12.5). A view near a
  drawing's limits, 955,207 bytes, took a median of 11 to 19 ms to read and draw again in headless Chromium on an Apple M5 Max
  (28 to 62 ms in jsdom), so the longer wait is a margin for slower computers, not a measured need. A usual view is a few
  kilobytes, so players see no change.

**The home-network item, plan review round 1 (2026-12-17)**: decided by the orchestrator from the adversarial spec review:

- Who may connect with `--network` is a list of addresses the user types, not every private address, so that the rule on
  where pictures go (section 2, "Sending pictures and results elsewhere") holds. The check runs on the address the system
  gives for each connection, before any of its request is read, and a computer not on the list gets a closed connection.

**The deaths helper's gaps item (2026-12-18)**: the deaths helper counted HP as out of sight only in observations that did
not show it, so a death and its revival between two frames several seconds apart, or before a short check, were taken for a
misread. A time of more than `SHORT_CHECK` between two frames showing HP now counts as HP out of sight, and a check after more
than `GAP` with no frame is measured from the last frame showing HP (8.3). The item's suggestion, `GAP` for both, was not
taken for the first: it would make the falls after 1 to 2 seconds, which 8.3 keeps as misreads, into deaths. Measuring every
check from the last frame showing HP was not taken either: at the usual rate it would add one frame to each check, and the
2-second boundary of 8.3 would move.

**The worked-out level item (2026-12-18)**: a level-up told from the EXP, with the level unread, could not be corrected, as
every true reading after it was lower. The state now remembers the values before a held change it confirmed with values
worked out rather than read, and lets two agreeing readings that the group's own `resolve` rule would take the change back
with replace it (7.2, "A value only worked out gives way"). The rule is in the state, not in `LevelAndExp`, because only the
state knows which values were read; it asks the group's existing rules, so no extension changes. The EXP helper takes the gain
back with a negative amount, which plugins already receive for corrected misreads; the `level_up` sent cannot be taken back
without a new event, which is left to its own item.

**The repeated-picture item (2026-12-18)**: a picture the browser share sends again confirmed a held value, so one misread
was accepted as two readings. It is now known by the page's own `again` mark, carried from `SharedInput` through
`PushInput.submit(..., again=True)` to `Observation.again` and `GameState.observe`, and only when it is the same PNG the reader
handed on last. "Read exactly alike", the gain messages' answer (8.4), was not taken: two real pictures of a character
standing still read alike and must confirm. Pixel for pixel alike was not taken either: a still game can draw the same
picture twice (the engine's own tests do), and a picture the reader skipped would make the next look new or old by chance.

**The JPEG item (2026-12-18)**: section 14.1 allowed the game's own JPEG screenshots as an extra check in tests, while
section 10, AGENTS.md and CONTRIBUTING.md forbade them. No test used one (the only `.jpg` in the tests is a blank picture
made in `tests/test_host.py` to check that the host refuses a JPEG), so section 14.1 now forbids them too, and section 10
names tests as well as templates.

**The test speed-up, spec and code reviews (2026-12-18)**: section 14.4 now says how the suite runs. Decided there:

- The suite runs in parallel by default. The number of workers is bounded for each run, instead of a lock between runs: each
  form of such a lock had defects, and at most two full runs at once is already a standing rule.
- Tests that measure speed run in a pass of their own, in one process.
- Fixed waits in tests are refused by a test, with a named list of exceptions.
- pytest-xdist and execnet join the packages used for development, each pinned to one version. A person reviews that change
  before it is merged (section 2).

**The large-frames item (2026-12-18)**: the inventory's and shop's tolerant search was the part of a browser frame's reading
that grows most with the picture's size. Listing its candidates with OpenCV halves it without changing any reading (section 6.2's
paragraph on near colours). The covered status bar, the item's other half, is left for an item of its own.

**The browser shop item (2026-12-18)**: an open NPC shop in a browser's picture took about 150 ms a frame, half of it putting near
colours onto the shop's own and half the search for the pointer's hand. The first is now done the same way faster, from 256 pixels
(section 6.2's paragraph on near colours); the hand search is left as it is, for the reasons that paragraph's work item gives.

**The first-events item (2026-12-18)**: a plugin was subscribed only after its program had been started, so on a slow or busy computer
the first picture's events (the window found, the stint started, the first values) could be gone by then. A plugin that is on is now
subscribed as the host is made (section 7.6). Holding the first picture back until every plugin was ready was not taken, as a plugin
that cannot start would then hold up reading.

**The folded-name item (2026-12-19)**: characters were told apart by `character_name`, which is not read for a name with a capital I
or a lowercase l, so a quick switch to or from such a character went unnoticed and one misread lower level silenced it for 30
seconds. The folded name does it now (section 7.4). Over all recordings, a shorter time away or a changed maximum as a cause of an
identity check was worse on both counts, false checks and missed switches. Holding values until the name is read after the status bar
was away is left for an item of its own, as no recording shows a real switch. Section 7.4 also said that values read during an identity
check are held and judged afterwards; the code throws them away, and the text now says so.

**The EXP need item (2026-12-19)**: just after a level-up the last digit of a tiny percentage let nearly any need pass, so a reading
of another level or character was counted as EXP gained. Ranges of needs are compared instead, with the game's rounding measured
first (section 7.2). Ranges without the flat 0.5% were not taken: they refuse hardly more, and one EXP misread slightly too low then
starts an identity check, which can cost true EXP.

**The minimap title item (2026-12-19)**: a check that reads the minimap's title only when it changes was measured and not built. The
design no longer gives readers settings that were never built: the check, `interval`, `slow`, and the display mode and font set handed
to `read` (sections 6.1, 6.2, 6.4 and 12.6).

**The dimmed minimap item (2026-12-19)**: the early recordings thought to show the minimap fading are blurred by the way pictures were
taken until the morning of 2026-12-03 (section 5.1). The game dims the minimap only together with the whole screen, for 0.75 to 1.04 seconds at each of
10 recorded map changes. Reading the dimmed title was measured and not built: no map change is missed, and the name would come at most
0.35 seconds earlier (section 6.5).

**The port-in-use item (2026-12-19)**: a review found that on a Mac LeafPeek started on a port that a program on all addresses already
served. It now tries to connect to the port before it binds. Never setting `SO_REUSEADDR` was not taken: a restart would then fail for
30 seconds. The decision is in section 5.5, "Security of the connection".

**The job and name from a browser (2026-12-19)**: a share in which no job and no name was read turned out to differ in one column only, not in noise. Codex
advised to keep refusing such shares and only add the checks on a name's edge and tint, since reading them lets in some names that were refused before. The
orchestrator chose to read them: what is left needs a cover of nearly the bar's own colour (section 6.2).

**Item names in a browser's picture that starts off (2026-12-19)**: a share that began a row off the browser's blocks of colour lost 4 of 15 item names. Allowing more
differing pixels, and leaving out the edges between colours, were measured too: both gave wrong names. The orchestrator chose to compare with the pictures as Chrome sends
them, with the stricter limits of 26 and 17, since a wrong name is worse than none (section 6).

**The equipment hover item, its reader (2026-12-19)**: the prices of equipment are to wait for its stats and remaining slots, and on Windows most descriptions lose both to one unread
word or name. The orchestrator chose a value of its own, `equipment_numbers`, over a looser `descriptions`, whose other users rely on it being whole (section 6).

**The map name from a browser (2026-12-19)**: the full title's letters are stored as ink or not, with no shades. Learning their shades anew was not taken, since the
Windows letters would need new pictures of every title. Letting a soft edge be either, and asking for enough certain ink, reads every title measured (section 6.5).

**LeafPeek's own controls on the page, spec and plan review (2026-12-21)**: decided by the orchestrator from an independent review: a plugin's
name from a page is checked before it is part of any path, since `../../../other` reached a file outside the data folder; both programs
stop the host before the page's server; and every message is refused once LeafPeek is ending (section 12.5).

**The covered seller's name item (2026-12-22)**: reading a covered seller's name when only one name fits the part in view was specified and tried in a script. A review found
covers that made it give another name, 31 of 1,500 made ones, and the safe form of the rule gains about 2 shops in 100. A wrong seller stays in the records and invents a shop, so
the orchestrator chose to leave such names unread, and to close a gap the same review found in the limits for a browser's pictures (section 6).

**The host process for a server (2026-12-22)**: a review of the spec found three ways past the cleaning of a player's logs: an apostrophe before a quoted path, a path already
written with `~`, and the answer to a page request. A path's start is now found wherever it stands, without pairing quotes (section 12.5). A repeated picture after a refused one
is refused too, instead of repeating an older one (section 7.2). A time zone that Python cannot use stops the start, since such a process would write no logs.
The review of the code found that a long name in a page request held up the whole process while it was cleaned, so only the start of a text is read, and that a folder got
through after a written-out line break or a colour code (section 12.5).

**Known folders in codes, and in panels (2026-12-22)**: the same review found that a known folder still showed in the encoded part of a web address and after a sign
that JSON wrote in code, and that a plugin's panel was not cleaned. Decoded copies of the text are now searched too, instead of adding patterns, and the panel's texts are
cleaned as the plugin's log is (section 12.5). The review of that change found folders with a code right after them, Windows folders whose names begin like a code (`\\new`), and
folders with a `&` in their name: a copy now decides itself where a folder ends, codes of one letter stay as they are, and an address is also read undivided.

**Pictures sent as differences (2026-12-22)**: the first plan for sending less sent the open panels' areas as pictures of their own, with a whole one every 5 seconds. The owner
chose to send differences from the start, which need about a third of that. Two reviews of the spec changed the rest: one message for each picture, so that nothing joins two moments;
a checksum of the picture each one builds on, since a count could not tell two first pictures apart; and a place for an open description too, so that a verdict drawn for it goes
when it closes (sections 5.5, 6.3 and 7.3). The review of the code found that a picture sent
again could confirm its own misread value, and that a player who changed the interface's size could lose the saving until the process ended: each picture now has a
number, and such a change asks for one full-size picture (section 5.5).

**Item icons fetched when first shown (2026-12-22)**: the first plan shipped all icons in one packed file, since fetching them would have broken
section 2's "contacts no internet service on its own". OSMS Data Explorer's maker then allowed the fetching, and the owner decided for it: section 2 has
its one exception, and section 11 says what an icon is and is not. No icon is in the repository.

**Slow steps keep their answers (2026-12-22)**: section 6.4 had set aside reusing readings, since whole panels do not repeat. Their rows and slots do. The steps that read those now keep their answers by all the bytes
they were given, within a firm limit of 10 MB for one engine, and the searches of section 6.2 do less work in a browser's pictures. Every reading stayed the same.

**A host without threads or programs (2026-12-22)**: the review of the plan ran the prototype and found that it left a plugin running that was turned off just
before LeafPeek ended, that its test of "no thread" passed while a thread was started, since the host logs such errors and goes on, and that a log that could not be
written could make the host wait for itself for ever. All three were settled before the build, and have tests (section 12.5). The review of the code found that
`leafpeek run` itself had left such a plugin running after a click, and that one plugin's logging could silence another's or close that of the program around it.

**Two market values (2026-12-22)**: the first draft called the owner's open answers one line of code each. The review counted 60 more tests that would change, so the tests now make both values. A second
review found a fault that was there before: a shop that sold out got its older price back as listed. It also asked for the count to say "seen sold", since the records cannot tell how many
pieces went (section 12.5, "Two market values").

**What a price is compared with (2026-12-23)**: until the owner answered, both the percent and another player's shop took the listed value where too few were seen sold. The owner's answer, "Sale price or "-" if not enough
sales data", ended that: a percent means one thing everywhere, at the price of far fewer percents at first (section 12.5, "Two market values").

**Checks of equipment in later visits (2026-12-23)**: the first plan stored with each visit what it had worked out, and the next one built on that. Two reviews found that a removal seen on one page only
was then lost, a row that did not read lost its check, and a guessed page became certain. Each visit now stores only what it saw. The build found two more ways to a wrong check, both closed: a page not
looked at since a removal was stored under its old numbers, and a sold piece's check without a slot could go to another one that sold later (section 12.5, "Checks of equipment").

**Price groups of equipment (2026-12-23)**: four reviews of the text. One rule for what sold and what is for sale replaced a second one that the first draft had, and the values take 30 days, since the records showed no group in 3 shops within 7.
The third found that a sold piece's check could go to another one put up at its price; the build saw that two alike pieces are enough for it (section 12.5, "Price groups of equipment"). The page was built after the labels on the game. Its builder then read the page's pictures as a newcomer would,
which changed two sentences and the name of the button back.

**The pictures-a-second setting, code review (2026-12-23)**: two rules by seconds were still a little too short for 1 picture a second: a check of two pictures could end in a
false death (8.3), and one picture without a shop could end its visit (section 12.5). Both now wait for one more picture there, and do as before at 2 a second or more. The settings file
held a host's own number as if the player had chosen it; it now says `auto` (section 5.5).

**The overlay's own settings, code review (2026-12-23)**: a display that does not know `when` draws labels on top of each other, where the spec had said that it shows everything as usual. The
view gets no second field for it, and `docs/displays.md` names the keys a display must know. An overlay now says when it goes, so that labels do not keep its text size (section 12.5).

**The reader's files for a browser, code review (2026-12-23)**: the build step packed files that Git ignores or does not know, though what it makes is public; now only what Git tracks goes in. The packages were packed again without
compression, so a web server that does not compress them would have sent 48 MB. They now stay as published: 20 MB at best and 23 where only script and WebAssembly are compressed (section 15).

**What the reader keeps in the browser, code review (2026-12-23)**: one failed write of the browser's own closes the connection, and this was taken for data that the player had deleted, so nothing was kept for the rest of the visit. Now the reader
looks whether the newest save is still there. The pause after a save has a bound, and a file that is not in the list waits for the player in place of being deleted (section 12.5).

**The game's place in a browser's picture, spec review (2026-12-23)**: a share that has no place leaves the overlay's dock alone. The review of 2026-12-15 had kept the cards, and the item on whole-screen sharing then found that they
move back and forth without end. A picture that the browser made smaller gets no sentence of its own, and `host-process` no message for the kind of share: the pages ask for the largest size, and a server of one's own can write
`share` into the view (section 12.8).

**What the player is told of the item under the mouse, spec review (2026-12-23)**: the first draft would have said "move the mouse off the list" over the player's own inventory and where the stats did not read, and "kept" for a row that still
asked for a hover. It also wanted a row read before the hover to count; five made-up shops then stored a wrong price, so that waits for an item of its own (section 12.5, "Checks of equipment").

**Which part did not read, first readers (2026-12-24)**: the first test for the hand took two names on two lines for covered ones, since the hand stands near every name. It now asks whether the hand lies on the dot's own place, worked out from
the box's top. A code for "no line of stats was found" was dropped: seven items of the Cash Shop show none, and nothing was missing there (section 6.4).

**The host's line for each panel (2026-12-24)**: the first form was one text for each panel. A display could then not leave out one sentence of it that a plugin says already, so each sentence stands by itself. Drawn on made-up pictures, the
page's cards below moved when a sentence took a second line, and a row under the item details was marked as a fault. The card now keeps room, and only a fault has the mark. The line also gave way to a plugin whose group the player had hidden,
so that nobody said it (section 6.4).

**The Debugger's lines, code review (2026-12-24)**: a line said "label read" where the reader had not looked at the label, and "of 5" where a hidden line is not counted. The lines of a shop's rows lay over the item details in a small window. The fact `box` of another reader
was taken for LeafPeek's own, and one of -1 lost the whole drawing. All are mended (section 6.4), and every code's words are now tested on a picture that gives it.

**Only what somebody needs is read, spec review (2026-12-24)**: the first draft counted a value of a panel that is not needed as a failure once a plugin was turned on, and saved a debug picture of it. It gave `not_needed` to closed panels too, which would have stopped the
learning of item pictures. Found only while building: the sentence for the privacy page said that `leafpeek read` and `record` read everything; the first reads the status bar alone, and the second reads nothing (sections 6.3, 7.3 and 12.5).

**A picture for somebody else, code review (2026-12-24)**: an item's description hid the coin and one arrow of a player's shop, so LeafPeek did not find the shop, and its title, seller and chat stood in the uncovered part of the inventory below it. The rule is turned round:
a piece is shown only when its own pixels prove that nothing lies over it (section 12.5).

**The overlay beside a page in the browser, reviews (2026-12-23 and 2026-12-24)**: the review of the spec asked for a proof from both ends, since any program on the computer can take the port or write any `Origin`. The reviews of the code found that
connections which prove nothing could keep the page out, so each is cut 5 seconds after its beginning, and that a page's first look must not bring up the browser's question (sections 2, 12.5 and 12.8).

**The scroll bar through a description, reviews (2026-12-25)**: the review of the spec found that another window's bar under a box was believed, since the columns beside the thumb were asked in plain sight only, and that a sale in the player's own shop could go
unrecorded once the bar reads. Made-up bars found while building that one fitting pixel in each column was not enough either (section 10's list of readers, and section 12.5).
The review of the code found that a row's first count was dropped when the next picture covered it and confirmed the others, so that its sale was missed, and that a sale could be stored with the time of another row's misreading.

**A row that is checked already, spec review (2026-12-25)**: the first draft put the item's name before the overlay's words, which is untrue over a piece of the player's own. It also still asked for a mouse move over a row that had not read
in this visit though an earlier one had checked its piece, and it told the hover that made a check from a later one by its numbers, which change while the mouse moves (section 12.5, "Checks of equipment").

**The same, code review (2026-12-25)**: a check made while the name did not read counted as another piece's once the name read; the sentence went when the scroll bar began or ceased to read; and the overlay's `Kept for this row` came and went with a stat
that reads in some pictures only, and did not say that without a database it is kept only until the Market Analyzer stops. All four were mended in what is told; no tie and no check changed.
A second review found that only the newest picture was asked: a piece whose stats had just read as others than the check's was called checked once they did not read. What spoke against the check now counts until the hover ends.

**The overlay before play, spec and plan review (2026-12-25)**: the first draft left a player who had hidden the overlay in play no way to open it at the login, let "Hide all drawings" at the login hide it in play too, and did not see
that pictures of the login and the characters were saved without being asked for. A rule for plain black and white pictures was dropped, since 2 seconds of anything else do the same (sections 6.3a and 12.8).
While it was built, one more way was found for such a picture to be saved: the newest picture of all can be the first of the login, which the engine has not read yet. A debug picture is now of the newest picture that was read.

**The world and the channel, spec and plan review (2026-12-25)**: the first draft kept a channel although another one had been clicked under the box, gave it too long after a refused connection, and kept an old world after the game's size
had changed (section 7.4). While it was built, three things came to light: the ring hides the C of its own label, so a world's last channel could never be read; the screen fades to black with a sign that no longer reads, which must not end what was chosen;
and nothing said how the characters are told from the scroll that rolls up between two worlds, so the scroll's two ends are compared too.
The review of the code found that another world could be chosen from the characters' screen within the 5 seconds without pictures, that a change of character forgot the world for the rest of the evening, and that a longer name beginning like a known one would be read as that one (sections 6.5 and 7.4).

**A partly covered shop row, spec review (2026-12-25)**: two reviews asked for less than the first draft. The price from its "m" on is proof and is read; names from their first letters, a mark on such rows, and reading through a description's box were dropped (section 6.5, "Player shop").
The review of the code found that rows which now read were no longer counted for the "To sell" dialog, so labels could lie on it. The value says now which rows were read with the end of their price covered (sections 6.5 and 12.5).

**Hovers below a row that does not read, spec review (2026-12-26)**: two reviews. The first asked that the player's own inventory over the list is not called a row that does not read, that a report takes only fixed codes from LeafPeek's own plugins, and that "the list changed" waits
some pictures. The second, of safety, found that a window can begin below the unread row: every row down to the hovered one must now be in plain view, and a row whose end is covered stops the hover also where all rows read (sections 6.5, 12.5 and 14.5).

**No data from NiaDB, the owner's decision (2026-12-26)**: LeafPeek needs no permission of theirs, because it holds nothing of theirs. The table of 106 item numbers is removed and the links go to OSMS Data Explorer.
The two EXP figures of section 6.5 now come from OSMS's table, which is also the planned source of the EXP table; the reference project's table differs from it from level 90 on.
Git history and release 0.1.0 still hold the removed file (section 11, and open question 8).

**The faster pace, spec reviews (2026-12-28)**: reviews of the first drafts, which made the rules go by time, found a dozen rules that had been forgotten. So looks stay at 5 a second at most, and what the pictures between them show is kept apart, for showing alone.
In the third draft the pictures between could only hide labels; now labels move with their rows. The owner chose 10 as the usual number. A Mac's lasting capture, in which macOS hands over each new picture by itself, comes only if a measurement shows that it is worth it (sections 5.5, 12.5 and 12.8).

**Prices of shops without a readable seller, spec reviews (2026-12-28)**: two rounds of two reviews each. The first round ended the joining of shops by their price, which made one shop of three honest ones, and kept looks out of the visits, whose sales they would have changed. The second found that
the button "BUY ITEM", once seen, had vouched for rows of the player's own shop that came after it, so it now counts for its own picture alone; that the open shop must be left out by its title too; and that the rule for what was sold stood in two places with two meanings (section 12.5).

**A seller's name from Character Info, spec reviews (2026-12-28)**: two rounds. They struck the joining of a name from the two windows, corrected the count of wrong windows that pass, which had taken a cover's white for ink, and found that the open visit's seller would pass to the next shop all the same, so the refusal holds everywhere (sections 6.5 and 12.5).

**The overlay is drawn anew only when something changed, spec review (2026-12-29)**: one round. It shortened the time between two drawings of the same shapes in any case from 10 seconds to 2, and added three reasons to draw again on a Mac: a window that macOS put elsewhere than it was asked to, a picture that macOS says it did not draw, and a window that has not drawn yet. It also found two tests that could not have failed (sections 5, 5.3a and 12.8).

**The overlay as the one program for players, spec reviews (2026-12-29)**: two reviews made the item smaller. The cut of the packages, the program with its tests, its zips and the documents come first; taking out `browser-share`, `browser-app` and `host-process` is an item of its own. They also asked how it is shown that the code is not there: by three
tests, on the packages, the source and the finished program. The review of these tests (2026-12-31) built an overlay that ran any line of the shell, fetched an address, clicked the mouse and loaded a library, and all three let it pass. So the finished program is now held to a list of what it may take from the system, and the source may name no function past its packages
(sections 2, 5, 12.5, 13 and 15).

**"To sell" from a browser, code review (2026-12-31)**: two reviews. One proved a wrong item: a dragged item's own slot was ruled out for a few pixels, and a look-alike described before was named. Such a slot is unknown now. The other found that an item could outlive its window under a hand still on the slot that it picked from. The release note no longer reads as if the counts came from play.

**Saving only the changed parts of a large file, reviews (2026-12-30 and 2026-12-31)**: three rounds on the spec and plan. They found that a copy which missed an earlier change must not get the newest changed parts alone, that a cut, a deletion and a new name change no part, that the number that counts as saved belongs to the state that was taken, and that a file that comes in must lie beside the old one until its last piece.
The reviews of the code found six kinds of saves whose sizes, parts and list did not fit together and that were answered with "saved", and that good files were named as damaged when the browser ended the connection. The review of the faster opening compared it with the old one over 6,000 made-up states, with the same result each time (section 12.5, "What it keeps").

**Plugins from files, the part of LeafPeek's program, built (2026-12-31)**: each of these faults was put into the code, and a test found it: a save after "Go back" that lands among LeafPeek's own files, a name that leads to another folder, a file that asks for more without a word to the player, a loading or a copy that broke off, a removal while the plugin saves, and a plugin that takes the place of LeafPeek's own and cannot start. Two older faults went with it: a plugin that was stopped came back with the next page, and turning it off and on skipped its 45 seconds. The code has not been reviewed yet (section 12.5).

**Development mode in the browser, reviews (2026-12-31)**: they found that the panel hid why nothing can be saved when no task was listed, that a question without an answer emptied a good list, that one request without an end held up all later ones, that an answer of 500 was told as "nothing was saved", and that LeafPeek's own plugin could not collect any more after a file had stood in for it. A test in a real browser found that a browser sends a request a second time by itself when its connection ends without an answer, so each has a name of its own (section 12.5).

**The Progression Tracker in TypeScript, the change-over (2027-01-01)**: it runs shut in now, and its files are saved with answers that come later. So an ended session is written as ended, added to the list, and only then removed from `current.json`, and a start finishes what was cut off. Seven states in which an older version or a crash can leave the files are opened in a browser and under `leafpeek run` (`tests/kept-sessions.json`): every session is in the list once. Older tests in the browser had clicked before the plugin had drawn, and that click was lost; a player cannot do so, for there is no button yet. Since every plugin of a page is in one process, what runs beside a measured plugin counts in its memory, so the measurement leaves it out there.

**The older whole copy, reviews of the spec and plan (2026-12-31 and 2027-01-01)**: the review of saving only the changed parts found by reading that going on without damaged files could destroy the last whole copy of them, and a trial with the reader's own code proved it. Two reviews of the spec found two shorter ways to the same loss: one refused save and one file that cannot be read, and a second copy that does not open for one visit (section 12.5).

**The Progression Tracker's time while fighting, review of the spec (2027-01-02)**: it found that a gain of EXP after minutes without a reading would have counted all of them, that HP and MP from before a pause could start the time at Resume, that one reward of mesos during a wait would have made the numbers per hour jump, and that the request for the inventory would have begun anew at every wait. Each has a rule and a test now (section on `Presence` and `Stretches`).
