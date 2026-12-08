# Spec: a movable settings window on the overlay

Part of the epic "Overlay clean-up" (the parent folder). It builds on two sibling parts, which come first:

- **Configuration** (`…-configuration-for-the-core-and-each-plugin-…/spec/spec.md`): the settings files and their
  paths, the `setting` display message, the core's `text_size` and `capture_delay` settings in the view's `settings`,
  and each plugin's `started` and `shown` in the view. It also says what Configure opens (its section "Configure").
- **Logs** (`…-keep-the-core-s-and-each-plugin-s-logs-…/spec/spec.md`): one function that gives the path of the
  core's log or a plugin's log, or, when the core runs elsewhere, a sentence saying where the logs are (its section
  "'Open logs': what this part supplies").

This part owns the window, what leaves the overlay's row of buttons, and the one helper that opens a place on the
computer, shared by Configure, View screenshots, Open logs and Report issue (assigned in this item's comment of
2026-12-08).

Words used here:

- **Overlay**: the see-through drawing over the game (design 12.8). **Toolbar**: the overlay's own row of buttons at
  the top of the game, today `Screen._toolbar` (`leafpeek/host/screen.py:147-167`).
- **Local**: the overlay and the core run in one program, `leafpeek run` (`leafpeek/tools/run.py:26-43`).
  **Remote**: the overlay runs without the core, `leafpeek overlay`, which reads views on standard input and writes
  messages on standard output (`leafpeek/tools/overlay.py:21-47`; docs/displays.md, "The overlay for a host
  somewhere else"). **Paired**: the planned overlay that connects to a server with a token (plugin architecture item,
  `2026-12-08-plugin-architecture-…`, "The overlay as a client"); it does not exist yet.
- **Pixels of the interface**: the game's own interface pixels, which the overlay multiplies by the view's `scale`
  (`screen.py:154-158`), as the toolbar is placed today.

## Capability changes

- **New** `tools/settings-window`: as a player, I open one window on top of the game from a Settings button, move it
  where I like, and from it see every plugin and configure, start or stop, show or hide it, open its log, or report a
  problem; and for LeafPeek itself change the text size, take a screen capture (at once or after a delay), open my
  captures, its settings and its log, report a problem, hide every drawing, and shut it down. Clicks on the window
  never reach the game.
- **Changed** `tools/overlay`: the row of buttons at the top of the game shrinks to a handle, a Settings button and
  the Hide button, with the notices beside them; everything else it held moves into the settings window.
- **Not changed**: `apps/overlay`. The new `Dialog` shape and the `Button`'s new `detail` text are for LeafPeek's own
  overlay only; they are not promised to developers (spec review 1). Design 12.8 describes them as part of what a
  canvas must draw, so that the Windows overlay builds them.
- **Changed** `host/manage-apps`: a plugin is started, stopped, shown and hidden from the settings window, and its
  settings file and log are opened from there.
- **Taxonomy, new**: `settings-window` (Vocabulary): the overlay's movable window holding the core's and the plugins'
  controls.

## Problem

From the code as it is on 2026-12-08:

1. **The toolbar holds everything, in one row that grows with each plugin.** `Screen._toolbar`
   (`leafpeek/host/screen.py:149-153`) draws, left to right: Hide/Show, −, +, one on/off button for each plugin
   (`f"{p.title}: on"`), Capture with ▾, the delay and ▴ (only where pictures are at hand), and Shut down. Each
   button is as wide as its text (`:155`), so with three plugins the row is already long, and it lies across the top
   of the game beside the minimap (`LEFT, TOP = 470, 8`, `:20`).
2. **There is nowhere to put what the epic adds**: opening a plugin's settings file, showing or hiding one plugin,
   opening its log, opening the captures, reporting a problem. One more button per plugin would make the row longer
   again.
3. **Only a button takes a click.** The overlay is one see-through window that lets clicks through
   (`leafpeek/platform/mac/overlay.py:98-111`, `setIgnoresMouseEvents_(True)` for the drawing at `:123`); each
   `Button` is a small window of its own that takes clicks (`:150-163`). So a box or panel drawn behind buttons does not
   stop a click between them from reaching the game, and text is drawn in the bottom window, under every button
   window (`:136`, `:161`): a button used as a background would hide the text in front of it. A window that looks like
   a desktop window needs a shape that takes every click inside it and keeps its text visible.
4. **The order of button windows is the reverse of the drawing's.** Each button window is put directly above the
   drawing window (`:161`, `orderWindow_relativeTo_(NSWindowAbove, …)`), so a button made later ends up below one made
   earlier. A settings window drawn over a plugin's panel must stay above that panel's buttons whatever the order.
5. **Nothing opens a place on the computer.** No code in `leafpeek/` opens Finder, Explorer, a text editor or a folder
   (searched for `subprocess`, `startfile`, `explorer`, `"open"`: `subprocess` is used only to start plugins,
   `leafpeek/host/plugins.py:156`); only the browser tools open a web address with
   `webbrowser.open` (`leafpeek/tools/browser_share.py:214`, and `browser_check.py`).

**Sweep for the same fault** (controls added one by one to the overlay's single row): the only other row of buttons
the overlay draws is each plugin's panel (`screen.py:181-220`), whose buttons the plugin itself chooses; it is the
plugins' own and is left alone. The web page of `leafpeek run --page` (`leafpeek/host/web_page.py`) has its own on/off
controls and is not the overlay; it is not changed (the plugin architecture item retires it).

## Goals

1. The toolbar holds only a handle, a Settings button, the Hide button and the notices; every other control moves
   into the settings window.
2. The window looks like a small desktop window, can be moved by its title bar, keeps its place for each size of the
   game's picture, and opens and closes from the Settings button or its own close button.
3. It lists every plugin, scrolls when they do not fit, and gives the chosen plugin Configure, Start/Stop, Show/Hide,
   Open logs and Report issue.
4. It holds the core's controls: text size, Capture with its delay, View screenshots, Configure, Open logs, Report
   issue, Hide all drawings, and Shut down.
5. No click or drag inside the window reaches the game; outside it, the game gets every click as now. The overlay
   never takes the keyboard, so keys keep going to the game while the window is open (design section 2: the overlay
   sends the game nothing).
6. One helper opens a place on the computer the same way for every button, on the Mac and on Windows, and never stops
   the overlay.
7. Remotely, every button either works or says plainly where the thing is; nothing fails silently.

## Non-goals

- **Editing settings inside the window.** The window has no text fields (the overlay never takes the keyboard,
  `mac/overlay.py:99`); Configure opens the settings file, as the owner asked. A form built from the declarations is
  the web app's (configuration part, Non-goals).
- **The paired overlay's own pages.** When paired, Configure opens `<server>/settings/<owner>` (configuration part,
  "Configure"); the logs' web pages and the pairing itself are the server's items. This part gives the helper a way to
  open a web address so that the pairing work only supplies it.
- **The overlay on Windows.** It does not exist yet (milestone 6; design 12.8: "Only Mac has one so far"). The new
  shape is part of the drawing contract that milestone must honour, and the helper's Windows commands are written and
  tested with a stand-in for the system now.
- **What the screenshot limit part changes** (how many captures are kept, the `debug/` limit, and whether captures
  move to a folder of their own). View screenshots opens whatever folder that part names; until then the recordings
  folder (below).
- **A report form**: Report issue opens the issues page and nothing else; it fills in nothing and attaches nothing.
- **An address for reporting a problem with someone else's plugin.** Every Report issue opens LeafPeek's issues, as
  the owner asked.
- **Remembering whether the window was open**, or the plugin chosen in it, from one start to the next.
- **Keyboard shortcuts** for the window (a global hotkey is allowed by design section 2, but nobody asked for one).
- **The mouse wheel.** The list scrolls with ▴ and ▾ only; design 12.8 promises clicks and drags, nothing more.
- **More than one settings window, or a `Dialog` for plugins or other developers** (spec review 1).
- **The web page of `leafpeek run --page`**, and the `turn` and `text_size` messages, which stay for displays that send
  them (configuration part).

## Design

### The toolbar

At the same place as today (`LEFT, TOP`, moved by its handle, remembered as the group `""`, `screen.py:28`, `:157`):

- the handle `⠿` (dragging it moves the toolbar, as now);
- one button, `Settings`, which opens the window, or closes it when it is open;
- the `Hide` button, as today (`screen.py:133-134`, `:149`): one click hides every drawing, so the game is uncovered
  at once; it then reads `Show`. It is the same action as the window's "Hide all drawings" (below), and it closes the
  window too. Kept here by the orchestrator's decision in spec review 1: the owner's list did not mention Hide, and
  one click to uncover the game is worth a button;
- beside them, the notice line exactly as today (`screen.py:140`, `:164-166`): the capture countdown (`Capture in 3`),
  the view's `notice`, the recording notice from `Watcher.notice` (`leafpeek/tools/run.py:32`), and each plugin's
  problem.

Removed from the toolbar: −, +, each plugin's on/off button, Capture, ▾, the delay, ▴ and Shut down. Each reappears
in the window. When everything is hidden, the toolbar still shows the handle, Settings, `Show` and the notices (today
it shows only `Show`, `screen.py:159-161`), so the player can always get back.

### The window

**Look.** A rectangle 300 pixels of the interface wide, filled dark (`#202830` at 0.92, the colour the buttons use
today, `mac/overlay.py:85`, made more solid) with a light border (`#a0b0c0`, as the buttons'). Its size follows the
view's `scale`, as the toolbar does, and **not** the text size, so that − and + stay under the mouse while they are
clicked (the same reason the toolbar keeps its size, `screen.py:148`). From the top:

```
┌ LeafPeek settings ─────────────────── ✕ ┐   title bar: drag it to move; ✕ closes
│ Plugins                                  │
│ ▸ Debugger                    on       ▴ │   one row per plugin, five shown;
│   Progression Tracker         on, hidden │   ▴ and ▾ only when there are more
│   Market Analyzer             off      ▾ │
│ Debugger: <its problem, if any, in red>  │
│ [Configure] [Stop] [Hide]                │   for the chosen plugin
│ [Open logs] [Report issue]               │
│ ──────────────────────────────────────── │
│ LeafPeek                                 │
│ Text size  [−] 100% [+]                  │
│ [Capture] [▾] [0 s] [▴]                  │
│ [View screenshots] [Configure] [Open logs]│
│ [Report issue] [Hide all drawings]       │
│ [Shut down]                              │
│ <the window's own notice, for 10 seconds>│
└──────────────────────────────────────────┘
```

Rows are 20 pixels of the interface, so the whole window is about 400 high and fits a game of 800 × 600.

**Its height never changes** while LeafPeek runs, so a button never moves under the mouse between two clicks:

- the three rows for the chosen plugin's problem are always kept, empty when it has none; a problem longer than three
  rows is cut at the end of the third with `…`;
- the five rows of the list are always kept, empty below the last plugin;
- the two rows of plugin buttons are kept, empty, when there are no plugins;
- the notice row is always kept.

Only the remote overlay leaves out the Capture row and View screenshots (below), and that does not change while it
runs.

**Where it opens.** The first time, just below the toolbar's left end. After that, where the player last left it,
for each size of the game's picture, kept in `overlay.json` beside the other groups (`screen.py:60`, `:138`) under
the group name `core`, which no plugin can have (configuration part, "Declaring a setting"). It is always kept inside
the picture (`_inside`, `screen.py:31-33`), so a smaller game window never leaves it out of reach; the top-left
corner wins when the picture is smaller than the window.

**Opening and closing.** Settings opens and closes it; ✕ closes it. It starts closed every time LeafPeek starts. A
click outside it does not close it: the overlay never sees clicks outside its buttons and window, which go to the
game. Pressing Capture with a delay above 0 also closes it, so that the game is uncovered while the mouse is put on
an item; the countdown goes on in the toolbar's notice. With a delay of 0 it stays open (the capture is of the game
window alone and never shows the overlay, design 12.8). Hiding every drawing (the toolbar's Hide, or the window's
"Hide all drawings") closes it too. There is only ever one settings window.

**The plugin list.** One row per plugin, in the view's order (`Host.view()["plugins"]`, `leafpeek/host/host.py:59`).
Each row is a `Button` whose `text` is the plugin's title, drawn at the left, and whose new `detail` is its state,
drawn at the right (see "Clicks, the game, and the new shape"):

| The view says | The row says |
|---|---|
| `on`, `shown` | `on` |
| `on`, not `shown` | `on, hidden` |
| not `on`, a `problem` | `off: ` and the start of the problem, cut with `…` to fit |
| not `on`, no problem | `off` |

Clicking a row chooses that plugin; the chosen row starts with `▸`. The first plugin is chosen when the window opens,
and the choice is kept by name while it stays open; if that plugin leaves the view, the first is chosen again. Five
rows are shown. With more, ▴ and ▾ appear at the right of the list and move it by one row; neither goes past the
ends. There is no scrolling with the mouse wheel. With no plugins the list says `No plugins are running.` and the
plugin buttons are not drawn (their rows stay, empty).

**What a view leaves out.** A view without `settings`, or a plugin without `shown` or `started` (a core older than the
configuration part, or a hand-made view fed to `leafpeek overlay`), is drawn with the defaults: text size 1 (`100%`),
Capture delay 0, `shown` true, and Start/Stop from the view's `on`. Nothing fails.

**For the chosen plugin.** Under the list, its full problem in red when it has one (up to three rows, cut with `…`
past them), then:

| Button | What it does |
|---|---|
| Configure | opens its settings file, `<settings folder>/plugins/<name>.yaml` (helper: edit a file) |
| Stop / Start | `Stop` when the view's `on` is true, otherwise `Start`; sends `{"type": "setting", "owner": <name>, "name": "started", "value": <false for Stop, true for Start>}`. The configuration part makes this start or stop the plugin at once and remember it, and a `started: true` starts a plugin that was turned off after crashes (its criterion 11). |
| Hide / Show | `Hide` when `shown` is true, otherwise `Show`; sends the `setting` for `shown`. The plugin keeps running (configuration part). |
| Open logs | its log, from the logs part's function (helper: show a file) |
| Report issue | the browser at `https://github.com/brocef/LeafPeek/issues` (helper: open a web address) |

**For LeafPeek itself.**

| Control | What it does |
|---|---|
| Text size − and + | the view's `settings.text_size` divided or multiplied by 1.15, kept within 0.6 to 2.5 (`host.py:21`), sent as a `setting` for the core's `text_size`; the value between them is that setting as a percentage (`100%`). This replaces the toolbar's − and + (`screen.py:99-102`), with the configuration part's change that the overlay reads the size from the view instead of keeping it. |
| Capture, ▾, the delay, ▴ | as the toolbar's today (`screen.py:108-131`): Capture takes the picture at once or after the delay, and reads `Cancel capture` while one is waiting; ▾ and ▴ change the delay by a second within 0 to 30 (`MOST_DELAY`, `:27`); clicking the delay sets it to 0. The delay is the core's `capture_delay` setting, sent as a `setting` (configuration part). Drawn only where pictures are at hand (`capture` given to `Screen`, `:48-51`), that is, locally. |
| View screenshots | the folder the captures are saved in (helper: open a folder). Today a capture is a recording named `capture-…` in the recordings folder (`leafpeek/frames/clips.py:75-90`), so this opens `data.recordings_folder()`, made first if it does not exist; if the screenshot limit part gives captures a folder of their own, this opens that. Drawn only locally, like Capture. |
| Configure | the core's settings file, `<settings folder>/core.yaml` (helper: edit a file). Added by this part: the owner listed Configure for plugins only, but the core's settings (the data folder, how many screenshots are kept) need it too. |
| Open logs | the core's log, from the logs part's function (helper: show a file) |
| Report issue | the same address as a plugin's. Added by this part, for problems that are not one plugin's. |
| Hide all drawings | the same action as the toolbar's Hide (`screen.py:133-134`, `:141-142`): no plugin's shapes or panels are drawn, and the window closes; the toolbar's `Show` brings them back. Not remembered at the next start. |
| Shut down | below |

**The window's notice.** A line at the bottom, for what the helper reports (a place that could not be opened, or where
a thing is when the core is elsewhere), shown for 10 seconds and replaced by the next one. It is the window's own, so
it never covers the toolbar's. A notice that arrives while the window is closed is shown in the toolbar's notice line
instead, for the same 10 seconds.

### Shut down

Locally (`leafpeek run`), exactly what today's toolbar button does, from the window:

1. The first click changes the button to `Click again to shut down` for 4 seconds (`SURE`, `screen.py:26`,
   `:104-106`); a second click within them sets `screen.shut_down`. A click after that starts over.
2. The overlay's loop ends (`run.py:40`, `until=… or screen.shut_down`) and its windows close
   (`leafpeek/overlay.py:133-134`).
3. `host.stop()` (`run.py:42`, `host.py:46-53`): the host's thread stops. **Then the host handles every display
   message still queued** (new: today the thread's loop ends at `_stopped` without emptying `self._messages`,
   `host.py:38`, `:78-90`, so a Stop, Hide or text size clicked just before Shut down could be lost). Each is handled
   as `_step` handles it (`host.py:88-95`), so a `setting` is written to its file; a `click` or `turn` is handled
   too, before the plugins are asked to end. Also noted for the configuration part, which adds the `setting`
   message. Then every plugin is asked to end and has
   2 seconds to save, then is ended (`leafpeek/host/plugins.py:335-341`); the engine stops, which closes the picture
   source, and a recording being written is finished, waiting up to 10 seconds (`clips.py:140-148`). The logs part
   writes its shut-down lines here.
4. `leafpeek run` returns 0, and the program ends, with the web page of `--page` if it was open.

What it does **not** do: write `started: false` for any plugin (shutting down is not turning plugins off, so they
all start again next time; a plugin the player stopped before stays stopped), take a capture that was still counting down (it is dropped, as today), or change any
setting. The panels' places were already saved when each was let go (`screen.py:90-91`).

Remotely the button reads `Close overlay` and ends only the overlay program, as docs/displays.md already says of
`leafpeek overlay` ("Its button for shutting down ends only this program"), after the same second click. The core
elsewhere keeps running.

### Clicks, the game, and the new shape

The overlay sends the game nothing (design section 2). The window keeps that, and adds no way of reaching the game:

- **A new shape, `Dialog`**, in `leafpeek/overlay.py` beside `Box`, `Line`, `Text` and `Button` (named `Dialog`, not
  `Window`, so that it is never confused with the game's window or the overlay's own windows): a rectangle with its
  own contents, which are `Box`, `Line`, `Text` and `Button` shapes placed in pixels of the picture like any other.
  The canvas draws it **above every other shape, including every other button**, with its background first, then its
  boxes, lines and text, then its buttons. **Every click and drag inside its rectangle goes to the overlay, never to
  the game or to a button beneath it**; a click on its background does nothing. It never takes the keyboard and never
  becomes the active window, like the overlay's other windows (`mac/overlay.py:98-111`), so keys keep going to the
  game while it is open. It does nothing with the mouse wheel (a wheel turn over it is taken by the overlay's window
  there and dropped, since that window takes the mouse; it is not passed on to the game).
- **Its rules**, checked where it is made (as `_check` does for the other shapes, `leafpeek/overlay.py:22-27`): its
  contents may not hold another `Dialog` (`ValueError: a Dialog cannot hold another Dialog`). `Overlay._shapes`
  (`leafpeek/overlay.py:147-159`) refuses a list with more than one `Dialog` (`ValueError: only one Dialog can be
  drawn at a time`), and its message for a wrong shape becomes `… is not a Box, Line, Text, Button or Dialog`
  (`:151`). As today, a refused list is drawn as that one red line and logged once.
- **`Button` gains `detail`**, an optional text (default empty). When given, the canvas draws `text` at the button's
  left and `detail` at its right, instead of `text` in the middle (today `ButtonView.drawRect_` always centres it,
  `mac/overlay.py:83-95`). The plugin rows use it (title left, state right).
- **Plugins can never send either.** A plugin's shapes are read through `SHAPES` (`leafpeek/plugin.py:33`:
  `box`, `line` and `text` only), and `Drawing.of` (`leafpeek/host/plugins.py:114`) refuses any other `shape`, so a
  plugin drawing `{"shape": "dialog", …}` is refused like any other wrong drawing; a test shows it. Plugins have no
  `Button` shape either (their buttons are panel parts), so `detail` is the core's alone. Neither is promised to
  developers in `apps/overlay`.
- The title bar is a `Button` with a `drag` function, like today's handles (`screen.py:84-93`).
- **The canvas contract changes** (`leafpeek/platform/base.py:139`, "lets clicks and keys through, except clicks on
  `Button` shapes"): it lets clicks through except on `Button` and `Dialog` shapes, never takes the keyboard, draws a
  `Dialog` and its contents above everything else, and draws a `Button`'s `detail` at its right. The Mac canvas
  implements it; the Windows canvas (milestone 6) must. On the Mac this is one more see-through panel of the
  `Dialog`'s rectangle that takes the mouse (`_panel(…, clicks=True)`, `mac/overlay.py:98`), whose view draws the
  background, boxes, lines and text; it is ordered above every other button window, and the `Dialog`'s own button
  windows above it. (Today each button window is ordered directly above the drawing, `:161`, so a later one ends up
  below an earlier one; the `Dialog`'s panels are ordered last, above all of them.)
- Outside the window nothing changes: the drawing window still ignores the mouse (`mac/overlay.py:105`, `:123`), and
  clicks there go to the game.
- When something else covers the game, the window lies below it with the rest of the overlay
  (`mac/overlay.py:139-141`).
- `leafpeek check-rules leafpeek/` still passes: nothing here posts events to another program.

### The helper that opens a place

One module (`leafpeek/desktop.py`, a proposal for the plan) with four things it can do, each given an absolute path or
an address, and a function to report what went wrong:

| Asked to | On the Mac | On Windows |
|---|---|---|
| show a file, selected, in the file browser (Open logs; the owner's choice for logs) | `["open", "-R", file]` | `explorer /select,"<file>"` |
| open a folder (View screenshots; Open logs when the log file does not exist yet, which the logs part answers with the folder) | `["open", folder]` | `os.startfile(folder)` |
| edit a file (Configure) | `["open", "-t", file]` (`.yaml` has no program of its own on a fresh Mac) | `os.startfile(file)`, which uses the program set for `.yaml`; when there is none (an `OSError`), `["notepad.exe", file]` |
| open a web address (Report issue; Configure when paired) | `["open", address]` | `os.startfile(address)` |

`webbrowser` is not used, so that every program goes through the one starter with the rules below (`webbrowser`
starts its own programs, which share the overlay's standard input and output).

Rules for all of them:

- **No shell, ever.** On the Mac the command is a list of arguments, so a path with spaces, quotes or `$` reaches
  `open` unchanged. On Windows, Explorer does not read its arguments the standard way, so `/select,` and the path are
  given as **one command line** written by LeafPeek, `explorer /select,"C:\Users\…\core.log"`, which `subprocess`
  passes to Windows unchanged; the quotes keep spaces and commas in the path together, and a Windows path cannot
  contain `"`. Notepad's command is a list of arguments.
- **Nothing the program does reaches the overlay's own streams.** Every program is started with standard input from
  `subprocess.DEVNULL` and its standard output and error captured (`stdout=PIPE, stderr=STDOUT`). This matters for
  `leafpeek overlay`, whose standard input carries the views and whose standard output carries the messages to the
  core (`leafpeek/tools/overlay.py:3`, `:31-32`): a program that inherited them could take a view or write a line
  the core would read as a message. A test presses Report issue on a remote overlay and finds that nothing was
  written to its message stream.
- **Exit codes.** On the Mac a code other than 0 from `open` is a failure, reported with the first line of what it
  printed. **Explorer's code is ignored**: it is 1 even when it worked. `os.startfile` reports failure by raising.
- **It never stops the overlay.** The overlay's main thread starts the program and returns; a thread waits for the
  exit code for at most 10 seconds and then stops waiting, reporting nothing.
- **From that thread to the notice.** The waiting thread never touches `Screen`: it puts the failure's text in a
  queue (`queue.SimpleQueue`) that `Screen.shapes` empties on the main thread each time it draws, and the newest text
  becomes the window's notice. Writing to the log is done by the thread itself (Python's `logging` may be called from
  any thread).
- **Before opening**: a file that does not exist is reported rather than passed on. For a settings file the notice
  reads `~/LeafPeekData/settings/core.yaml does not exist; LeafPeek writes it within a few seconds, or the log says why
  it cannot` (the configuration part writes a missing settings file again, and logs a folder it cannot write in, its
  "Never stopped" criterion), so Configure can simply be clicked again. The screenshots folder is made if it does not
  exist (it is LeafPeek's own); if it cannot be made, that is reported with the reason.
- **Reporting**: a failure goes to the window's notice and to a log: the core's log in `leafpeek run`, and
  `overlay.log` in `leafpeek overlay` (the logs part's file for an overlay without a core, in this computer's data
  folder). Paths are written with the home folder as `~` (the logs part's rule). Success says nothing; the opened
  program is the answer.
- **On any other system** (no overlay exists there), each says `Opening files is not supported on this system yet.`
- The program opened comes to the front, so the game loses the keyboard until the player clicks back on it. That is
  what the player asked for by clicking.
- Design section 2 allows this: it starts the player's own programs (Finder, Explorer, a text editor, the browser)
  on the player's click, and touches neither the game nor its files. Report issue opens a fixed address the player
  can see, on the player's click, and sends nothing with it; LeafPeek itself contacts nothing ("contacts no internet
  service on its own").

### Where each button goes: local, remote, paired

`Screen` is given one object that answers, for each button, what to open (a file to show, a folder, a file to edit, a
web address) or a sentence to show instead. `leafpeek run` gives it the local one; `leafpeek overlay` the remote one;
the pairing work will add a third.

| Button | Local (`leafpeek run`) | Remote, today (`leafpeek overlay`) | Paired (later; the pairing work supplies it) |
|---|---|---|---|
| plugin Configure | edit `settings/plugins/<name>.yaml` | says `The settings are on the computer that runs LeafPeek's core.` | `<server>/settings/<name>` in the browser |
| plugin Start/Stop, Show/Hide | `setting` message | the same message, on standard output (it already carries display messages, `tools/overlay.py:31-32`) | the same message (its token allows `started`, `shown` and `text_size`, configuration part) |
| plugin Open logs | show its log | says the logs part's sentence, `The logs are on the computer that runs LeafPeek's core.` | the server item's |
| Report issue (both) | the browser at the issues page | the same, on this computer | the same |
| Text size | `setting` | `setting` | `setting` |
| Capture and its delay, View screenshots | as above | not drawn (no pictures are at hand, as today) | not drawn |
| core Configure | edit `settings/core.yaml` | the same sentence as a plugin's Configure | `<server>/settings/core` |
| core Open logs | show `core.log` | the logs part's sentence | the server item's |
| Hide all drawings | as above | as above | as above |
| Shut down | shuts LeafPeek down | `Close overlay`, ends the overlay only | `Close overlay` |

The local object gets its paths from the configuration part (the settings folder) and the logs part (the log path
function), and from `data.recordings_folder()` (or the screenshot part's folder). Paths are never put in the view, so a
remote overlay never sees the paths of the computer the core runs on.

### Other ways weighed

- **A real window of the system (an `NSPanel` with controls, or a Tk window).** Rejected: it would be a second kind of
  window beside the overlay's drawing, with its own look on each system, and a Tk window becomes active and takes the
  keyboard from the game. The `Dialog` shape keeps one way of drawing for everything the overlay shows.
- **Laying the window out as many small buttons with no background that takes clicks.** Rejected: a click in a gap
  between buttons would reach the game (problem 3), and text behind the buttons could not be read.

### Documents

Design 12.8 (the toolbar, the settings window, the `Dialog` shape and `Button`'s `detail` as part of what a canvas
draws, and the changed rule on which clicks reach the game), docs/plugins.md (its opening paragraph, which lists
today's buttons, line 5), the README (its list of buttons, line 112), docs/displays.md (the overlay for a host
elsewhere: what each button does there, and that its failures go to `overlay.log`), and the capability and taxonomy
records in `capabilities.yaml`. `Dialog` is not described for developers (it is not in `apps/overlay`).

## Acceptance criteria

Each is checked by an automatic test unless it says QA. The tests drive `Screen` with views, as
`tests/test_host.py` does now (`Display`, `:40-45`), and replace the toolbar tests that the change makes wrong
(`tests/test_host.py:48`, `:61`, `:184`, `:228`, `:337`, `:348`).

1. **Toolbar.** With the window closed, `Screen.shapes()` holds exactly three `Button`s of its own: the handle, one
   whose text is `Settings` and one whose text is `Hide`; plus the plugins' panel buttons and handles, and the notice
   `Text` when there is one. No button reads `−`, `+`, `Capture`, `Shut down`, or a plugin's `title: on`.
2. **Opening and closing.** Pressing `Settings` gives exactly one `Dialog` shape whose contents include a `Button`
   `✕`; pressing `Settings` again, or `✕`, removes it. A `Screen` made afresh has no `Dialog`.
3. **Inside, above, and a fixed size.** With the window open, every shape of the window is inside the `Dialog`'s
   rectangle, and the `Dialog` comes after every other shape in the list. Its width is 300 × `scale`, and it does not
   change when the text size changes from 0.6 to 2.5. Its height, and the place of every button below the list
   (Configure through Shut down), is the same for views with 0, 1, 5 and 7 plugins and with a chosen plugin with no
   problem, a one-row problem and a problem of five rows; the five-row problem is shown in three rows ending in `…`.
4. **Moving and remembering.** Dragging the title bar by (40, 30) moves every shape of the window by (40, 30) ×
   `scale`; after the drag ends, `overlay.json` holds the place under the group `core` for that size of the picture,
   and a new `Screen` on the same file opens the window there. With a picture smaller than that place allows, the
   window's top-left corner is inside the picture.
5. **Plugin rows.** For a view with plugins in the four states of the table, each row is a `Button` whose `text` is
   the plugin's title (with `▸ ` before it when chosen) and whose `detail` is `on`, `on, hidden`, `off: ` with the
   problem cut to fit and ending in `…`, and `off`. The first is chosen on opening; pressing another row chooses it;
   the chosen plugin's problem is shown under the list.
6. **Scrolling.** With seven plugins, five rows show, ▴ and ▾ are drawn; ▾ twice shows the third to the seventh, a
   third ▾ changes nothing, and ▴ then moves back one row. With five plugins neither ▴ nor ▾ is drawn. With none, the
   list says `No plugins are running.` and no plugin buttons are drawn. The `Dialog` has no wheel function.
7. **Plugin messages.** For a chosen plugin that is on and shown, `Stop` sends `{"type": "setting", "owner": name,
   "name": "started", "value": false}` and `Hide` sends the same for `shown`; for one that is off and hidden, the
   buttons read `Start` and `Show` and send `true`. No `turn` message is sent.
8. **Text size.** With the view's `settings.text_size` at 1, the window shows `100%`; `+` sends a `setting` for
   `text_size` of 1.15, and with a view of 2.5, `+` sends 2.5 (never more); `−` from 0.6 sends 0.6.
9. **A view that leaves things out.** A view with no `settings`, and plugins with no `shown` or `started`, is drawn
   without an error: the window shows `100%` and a delay of `0 s`, a plugin with `on` true reads `on` with `Stop`
   and `Hide`, and one with `on` false reads `off` with `Start`.
10. **Capture.** Locally, with a delay of 0, `Capture` takes the picture at once and the window stays open; with a
    view `capture_delay` of 3, `Capture` closes the window, the toolbar's notice counts down `Capture in 3`, and the
    picture is taken after 3 seconds; pressing `Settings` and then `Cancel capture` cancels it. ▴ and ▾ send
    `setting` messages for `capture_delay` within 0 to 30, and the delay's own button sends 0. Remotely (no
    `capture`), neither Capture nor View screenshots is drawn.
11. **Hiding everything.** The toolbar's `Hide`, and the window's `Hide all drawings`, each remove every plugin's
    shapes and panel rows and close the window, while the toolbar keeps the handle, `Settings` and a button reading
    `Show`; pressing `Show` brings the drawings back.
12. **Shut down.** Locally, one press changes the button to `Click again to shut down`; a second within 4 seconds
    sets `shut_down`; one after 5 seconds does not. A test of `play` with a stand-in overlay shows that after
    `shut_down` the host is stopped once and `play` returns 0, and no plugin's settings file changes. Remotely the
    button reads `Close overlay`, and the same two presses end `Connected.run` without sending any message.
13. **Queued messages are kept at Shut down.** A `Host` that is sent a `setting` message (for example `shown: false`
    for a plugin) and is stopped at once, before its thread has handled it, has written that value to the plugin's
    settings file when `stop()` returns.
14. **Where each button goes.** With the helper replaced by a recorder, a local `Screen` asks: plugin Configure →
    edit `<settings>/plugins/<name>.yaml`; core Configure → edit `<settings>/core.yaml`; plugin and core Open logs →
    show the paths the logs part's function gives; View screenshots → open the recordings folder; both Report issue →
    open `https://github.com/brocef/LeafPeek/issues`. A remote `Screen` asks only for the web address; its Configure
    and Open logs buttons put the sentences in the table in the window's notice, and no path appears in any message it
    sends.
15. **The helper's commands.** With the system's functions replaced by recorders and the platform set to each in
    turn: on the Mac, `["open", "-R", path]`, `["open", path]`, `["open", "-t", path]` and `["open", address]`,
    never with a shell; on Windows, the single command line `explorer /select,"C:\Users\A B\Logs, old\core.log"` for
    a path with a space and a comma, `os.startfile` for a folder, a file and an address, and `["notepad.exe", path]`
    when `os.startfile` raises `OSError` for a file. Every program is started with standard input from `DEVNULL` and
    its output captured. Explorer exiting with 1 reports nothing; `open` exiting with 1 puts its first line in the
    window's notice (through the queue, on the next drawing) and in the log; a missing settings file is reported with
    the sentence under "Before opening" and nothing is started; a missing screenshots folder is made and then opened;
    a program that never exits does not hold up the caller, which returns at once.
16. **Nothing reaches the remote message stream.** A `Connected` overlay (`leafpeek/tools/overlay.py`) whose
    output is a buffer, with the helper's program starter replaced by one that records its arguments: pressing
    Report issue starts the program with `stdin=DEVNULL` and its output captured, and nothing is written to the
    buffer. A failure there is written to `overlay.log`, not to the buffer.
17. **The new shapes' rules.** A `Dialog` holding a `Dialog` raises `ValueError`; an `Overlay` whose drawing returns
    two `Dialog`s, or a shape of another kind, draws the one red line whose text names `Box, Line, Text, Button or
    Dialog` (or the one-`Dialog` rule), and logs it once. A `Button` made without `detail` has an empty one.
18. **Plugins cannot draw a `Dialog`.** A plugin's drawing message with a shape `{"shape": "dialog", …}` is refused
    by `Drawing.of`, as any wrong drawing is, and nothing of it is drawn.
19. **No input to the game.** `.venv/bin/leafpeek check-rules leafpeek/` passes. QA: with the window open over the
    game, clicking its background, its title bar, its text and a gap between its buttons does nothing in the game,
    and turning the wheel over it does not scroll the game; clicking outside it reaches the game as before; typing
    while it is open goes to the game (for example the chat box).
20. **Above plugin buttons.** QA: with the window dragged over a plugin's panel (the Market Analyzer's or the
    Debugger's), clicking a window button where a panel button lies beneath does only the window button's action.
21. **Opening on the Mac.** QA, locally: Open logs shows `core.log` selected in Finder, and a plugin's log likewise;
    Configure opens `core.yaml` and a plugin's file in the text editor; View screenshots opens the folder with the
    captures; Report issue opens the issues page in the browser; with a data folder path containing a space, each
    still works.
22. **Documents** listed under Design say what is built. `.venv/bin/pytest`, `leafpeek check-rules leafpeek/` and
    `tcw validate` pass.

## Risks

- **The game loses the keyboard when a program opens.** Finder, the editor or the browser comes to the front; the
  player clicks the game to get it back. If the game runs full screen on the Mac, the Mac may switch to another
  desktop to show Finder. Both follow from the player's click; nothing is sent to the game.
- **The window hides part of the game while open**, and takes the clicks there. It starts closed, can be moved, and
  closes on a delayed capture and when everything is hidden.
- **The new shape changes the canvas contract** that the Windows overlay must meet (milestone 6). It is small (one
  rectangle that takes the mouse and draws its contents above the rest, and a button's text on the right), and
  written into design 12.8 so that it is not missed.
- **Windows commands are tested with stand-ins only** until a Windows computer runs the overlay; Explorer's argument
  handling is the likeliest to surprise, which is why the command line is written out and tested with a space and a
  comma.
- **A wheel turn over the window does not scroll the game.** On the Mac the game may have scrolled a chat or list
  under the mouse before; with the window open there, it no longer does. Intended.
- **Opening the window costs a few more shapes per drawing** (about 40), drawn 10 times a second; small next to a
  plugin's panel.
- **View screenshots opens the recordings folder**, where captures sit beside automatic recordings, until the
  screenshot limit part decides otherwise; noted on that part.
- **This part and the deal labels part both change `leafpeek/overlay.py` and `mac/overlay.py`.** When both have
  landed, their combined change is reviewed together (spec review 1).

## Decisions

None are left open. Decided here from the code and the sibling specs:

1. The window's size follows the picture's scale, not the text size (as the toolbar's).
2. Configure and Report issue are added for LeafPeek itself, beside the plugins' own.
3. "Hide all drawings" is in the window, and the toolbar keeps its Hide button (spec review 1); both are one action,
   close the window, and are not remembered.
4. A delayed capture closes the window; one at once does not.
5. Remotely, Shut down is `Close overlay` and ends only the overlay (docs/displays.md already says so).
6. Before pairing, the remote Configure and Open logs say where the files are, using the logs part's sentence and a
   matching one for the settings.
7. The window's place is kept under the group `core` in `overlay.json`.
8. The shape is called `Dialog`, there is one at a time, it cannot hold another, and it is the core's alone.
9. No mouse wheel; the window's height is fixed.

## Changes after spec review 1

Spec review 1 (adversarial spec reviewer, NOT DONE, and Codex, read-only); the orchestrator's decisions are this
item's comment of 2026-12-08T20:49:13Z. Each was checked against the code named.

- **No mouse wheel** (reviewer 1): the wheel function is gone from the shape, the list scrolls with ▴ and ▾ only, and
  a Non-goal says so. Design 12.8 promises clicks and drags only.
- **Plugin rows** (reviewer 2): `Button` gains `detail`, drawn at the right (`ButtonView.drawRect_` centres the text
  today, `mac/overlay.py:83-95`); described in the canvas contract; criterion 5 checks `text` and `detail`.
- **The open helper** (reviewer 3): every program starts with `stdin=DEVNULL` and its output captured; web addresses
  open with `["open", url]` on the Mac and `os.startfile` on Windows, not `webbrowser`; criterion 16 checks that
  nothing reaches `leafpeek overlay`'s message stream (`tools/overlay.py:31-32`).
- **Fixed height** (reviewer 4): the problem, list, plugin button and notice rows are always kept; criterion 3.
- **Hide stays in the toolbar** (reviewer 5, decided by the orchestrator): beside Settings; the window keeps "Hide
  all drawings", the same action; criteria 1 and 11.
- **A view that leaves things out** (reviewer 6): defaults, and criterion 9.
- **Plugins never send the shape** (reviewer 7): `SHAPES` (`plugin.py:33`) has no `dialog`, and `Drawing.of`
  (`host/plugins.py:114`) refuses it; criterion 18.
- **Smaller ones**: one `Dialog` at a time, not promised in `apps/overlay` (removed from the capability changes);
  renamed from `Window` to `Dialog`; "Other ways weighed" added; remote failures go to `overlay.log`; the hand-off
  from the waiting thread to the notice is a queue emptied while drawing; Configure's sentence for a file that does
  not exist; hiding everything closes the window; problems past three rows are cut with `…`; a `Dialog` inside a
  `Dialog` is refused; `Overlay._shapes`'s error text names `Dialog` (criterion 17).
- **Keyboard** (Codex): Goal 5 said no key reaches the game, which contradicted keeping the keyboard with the game. It
  now says the overlay never takes the keyboard, so keys keep going to the game.
- **Queued messages at Shut down** (Codex): `Host.stop` (`host.py:46-53`) ended the thread without handling
  `self._messages`; it now handles them before the plugins are asked to end (Shut down, step 3; criterion 13). Also
  noted for the configuration part.
- **Separate**: the screenshot spec's wording that "the settings window draws the settings" went to that spec's
  reviser; the combined review with the deal labels part is in Risks.
