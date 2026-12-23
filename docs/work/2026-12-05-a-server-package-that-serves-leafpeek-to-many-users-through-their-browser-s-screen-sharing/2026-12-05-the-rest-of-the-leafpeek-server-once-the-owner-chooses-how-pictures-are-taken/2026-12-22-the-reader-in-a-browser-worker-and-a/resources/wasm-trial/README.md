# LeafPeek wholly in the browser: a trial to play with

Your browser reads the game itself. The program you start only hands the page its files. Throw-away code, for trying out how it feels.

## Start it

From the repository's top folder, in a terminal.

**Mac**

```sh
.venv/bin/python docs/work/2026-12-05-a-server-package-that-serves-leafpeek-to-many-users-through-their-browser-s-screen-sharing/2026-12-05-the-rest-of-the-leafpeek-server-once-the-owner-chooses-how-pictures-are-taken/2026-12-22-the-reader-in-a-browser-worker-and-a/resources/wasm-trial/run.py --open
```

**Windows** (PowerShell)

```powershell
.venv\Scripts\python docs\work\2026-12-05-a-server-package-that-serves-leafpeek-to-many-users-through-their-browser-s-screen-sharing\2026-12-05-the-rest-of-the-leafpeek-server-once-the-owner-chooses-how-pictures-are-taken\2026-12-22-the-reader-in-a-browser-worker-and-a\resources\wasm-trial\run.py --open
```

- The first start downloads about 19 MB and says so. Later starts download nothing.
- `--open` opens the page in your usual browser. It must be Chrome or Edge; else open <http://127.0.0.1:8775> there yourself.
- Ctrl+C in the terminal ends the program. A page that is already loaded reads on without it.
- No Node and no build is needed.
- In a worktree without a `.venv` of its own, name the main tree's Python by its whole path.
- To have LeafPeek's overlay drawn on the game too, add `--overlay` (below).

## Play

1. Wait a few seconds until the strip on top says "Ready".
2. Press **Share the game's window**, choose the game's window, and press Share. On a Mac the system may ask whether the browser may record the screen.
3. Go back to the game. Leave the tab open; it may be behind the game or behind another tab.

**The strip shows** the pictures read a second, the usual and the longest reading time of the last 60 pictures, and what went wrong, if something did.

**When the game's interface is at normal size,** the strip says so: from a browser only the status bar can be read then. The game's window on a Mac's Retina screen, or UI Size Ideal at 2560 × 1440, makes it double.

**When the sharing ends,** the button is there again. Sharing again goes on at once, with the same sessions and values.

**What LeafPeek keeps** (settings, sessions, prices, learned items) stays in this browser, saved every 5 seconds, and is there after a reload. After a reload you must choose the window again.
Your own `LeafPeekData` folder is neither read nor changed.

**To forget it all,** delete the site data of `127.0.0.1` in the browser's settings.

## Leave a report

**Copy a report**, at the right of the strip, puts numbers about speed on the clipboard; paste them wherever you like. It is sent nowhere.

- **In it:** the browser and system, how long, pictures a second in front and hidden, reading times, the longest gap, how many gaps were over a second, memory, the picture's size and the rows cut, and how many shares began and ended.
- **Each reading over a second** is told with its time of day and what the reader did around it: fetching the picture, reading, plugins, Python's clean-up of its memory, memory growing, saving. The "yardstick" is a small calculation that is always
  the same: when it takes much longer than usual, the computer or the browser held the reader back.
- **Never in it:** a value, a name, an item or a picture.
- The newest report is kept in the browser each minute and at the end of a share, so it can still be copied after the page was closed.

## With the overlay: `--overlay`

Add `--overlay` to the command. When you share the game's window, LeafPeek's overlay appears on the game, with its buttons and settings working.

- **Keep the terminal open.** The overlay belongs to it: Ctrl+C ends both.
- **It goes with the share.** When the share ends, the page closes or the reader fails, the overlay ends, and nothing stays on the game. If the reader hangs, that takes 5 seconds. It comes back with the next share.
- **On a very busy computer it can vanish and come back:** it ends whenever the reader gives nothing for 5 seconds.
- **Close overlay** in its settings ends it until you share again.
- **Share the window, not the screen.** With a whole screen or a tab there is no overlay, and the strip says why.
- **Where the values go:** from the page to the program in the terminal, and from there to the overlay, all on this computer. Pictures never leave the browser. The strip says so too.
- Where you drag its cards is kept in the system's temporary folder (`leafpeek-wasm-trial-overlay`), with the overlay's log, not in your `LeafPeekData`.

**Where the drawings land.** The browser's picture of a window holds its title bar, and the overlay draws below it. So the page cuts the title bar off each picture before it is read, without or with the overlay.

| The game | What happens |
|---|---|
| Full screen, 2560 × 1440 or another known size | Nothing is cut; the picture is the game |
| In a window on a Mac | The bar's 28 rows are cut (56 on a Retina screen). The strip says so |
| In a window on Windows | **Not known:** no such picture from a browser has been kept. A bar of 24 to 36 rows on a picture exactly as wide as the game is cut |
| Any other size | Nothing is cut, and with `--overlay` the strip says the size and that the drawings may be off |

- **To set it by hand:** `--title-bar N` cuts N rows of the picture off its top, always; `--title-bar 0` cuts nothing. If the drawings sit too low by some rows, that is the N. Tell us the size that the strip shows.
- **Where it can be wrong:** the page goes by the picture's size alone. A full-screen game on a screen of an odd height, such as 1920 × 1110, would lose its top rows. Use `--title-bar 0` there.

On a Mac the system may ask whether the terminal may record the screen, as `leafpeek run` makes it ask: the overlay has to find the game's window.

## What differs from `leafpeek run`

- It starts with nothing: no prices, sessions or learned items from your computer.
- The overlay only with `--overlay`, and without its Capture button. No item icons, no collecting and no reports.
- The rules for a browser's pictures hold, as with `leafpeek browser-share`: inventory and shops are read only at double interface size (`docs/compatibility.md`).
- Reading a picture takes about 2.5 to 3.5 times as long. A slow computer reads fewer than two pictures a second.
- **Behind another tab it can be slower.** Measured on a Mac with test pictures; a browser may treat the tab of a real share better. In front: 2.0 pictures a second, also at a load of 26 to 37, with no gap over 0.6 seconds.
  Hidden: 1.7 to 1.8, and 1.3 while other work kept the Mac very busy (load 18 to 49), with single gaps of up to 10 seconds.
- **Those gaps come when the computer is busy:** the hidden page then seems to get too little of the processor. Python's clean-up of its memory and growing memory were not the cause. A window of its own for the page, not wholly covered, may help (not tried).
- It takes much memory: the browser's process for this page held 1.2 to 1.7 GB in tests on a Mac, and did not grow further in 11 minutes.
- Only one tab can have it open. A second one waits and says so.
- If the reader fails, the app below says "Reconnecting" and then "LeafPeek is not running. Start it with leafpeek run." Go by the strip on top instead, and load the page again.

## See for yourself that nothing is sent

- Open the browser's developer tools (F12), then Network: after the page is ready, nothing more is asked for, also while it reads.
This is for the trial without `--overlay`. With it, the values go to one more address of the same program, which passes them on to the overlay and writes none down. It takes them from its own page only.

- `run.py` answers only requests for files (`GET`), from a fixed list. It has no address that takes anything, and refuses anything after a `?`. The terminal names each request that was refused; `/view` and `/send` never come there while you play.
- The page and the worker carry a policy (`Content-Security-Policy`) by which the browser lets them reach this address only.

## How it is made

| File | What it does |
|---|---|
| `run.py` | downloads and checks Python for the browser, packs LeafPeek from this tree, and gives out the files |
| `worker.js` | the one worker: starts Python, takes the pictures from the share, keeps the pace, saves |
| `reader.py` | drives `DrivenHost` with the three plugins, step by step |
| `overlay_program.py` | with `--overlay`: runs `leafpeek overlay`, gives it the newest view, and brings back what you click |
| `page.js`, `page.css` | the strip, the share, and the app's two questions |
| `title-bar.js` | tells the title bar's rows from a picture's size |
| `report.js` | makes the report |
| `test-pictures.js`, `test-clock.js` | the test mode |

- **The pages are the built app of `leafpeek run`, unchanged** (`leafpeek/host/web/app/`). It asks for `/view` and sends to `/send`; `page.js` answers both inside the page, from the worker.
  The script is put into the page as it is given out; no built file is changed.
- **What this leaves untried:** a `Connection` of the web library over `postMessage`, which the real reader will need (this work item), and with it the library's own words for loading and for a game that is not shared.
- **The pace:** the newest picture every half second, or every 1.5 times the usual reading time if that is longer.
- **Downloads** go into the system's temporary folder (`--downloads` for another). Their SHA-256 is compared at every start: Pyodide 314.0.8, NumPy 2.4.6, OpenCV 4.11.0.86 and PyYAML 6.0.3.

## Test mode, without a share

`run.py --pictures FOLDER --letters mac` draws the folder's PNG pictures on a canvas and reads that. From the stream on it is the same code. `--letters` names the computer that the pictures come from.
`--port` takes another port, which also has its own store in the browser.
