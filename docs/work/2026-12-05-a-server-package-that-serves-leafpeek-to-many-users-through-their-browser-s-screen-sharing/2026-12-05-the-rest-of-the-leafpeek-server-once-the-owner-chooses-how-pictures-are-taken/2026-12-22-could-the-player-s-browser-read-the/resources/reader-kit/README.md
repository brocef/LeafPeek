# The reader kit: LeafPeek's reader inside a browser, measured on this computer

Throw-away code for the work item this folder belongs to. It answers, for one computer: does the reader read the same in a browser as on the desktop, how fast, and does it go on in a hidden tab?

## The player's own trial: `--play`

```
.venv\Scripts\python "<this folder>\run.py" --play 15 --share --out play.json
```

- **The page opens and says when it is ready.** Press its button, choose the game's window in the browser's question, and press Share. You are asked once. Then go back to the game and play for 15 minutes.
- **It shows, large:** level, HP, MP and EXP as read, pictures a second, the median and slowest reading time, the longest gap, and the kind of screen now.
- **Nothing takes the front, moves a window or presses anything** after the browser has opened. The browser is told not to bring the chosen window to the front either.
- **It ends** after the time, by the page's button, when the sharing stops, or when the page is closed. The result is written each time, and the kit then closes its browser.
- **The result holds numbers only:** times and gaps by kind of screen, for each minute, and in front or hidden; seconds hidden; the processor's share. Never a value, name, chat or item: the kit refuses anything but numbers and its own words.
- **Good to try in it:** an NPC shop, a player shop, the inventory, and some minutes with the browser wholly behind the game or behind another tab.
- **Without the game first:** give a folder of pictures and leave out `--share`; the page then reads those from a canvas: `run.py C:\path\to\pictures --play 1`.
- While it runs, the page is not attached to the browser's debugging protocol, since that alone can keep a tab awake in Edge.

## All measurements on Windows

From the repository, with LeafPeek's own Python (`.venv`, as CONTRIBUTING.md says):

```
.venv\Scripts\python "<this folder>\run.py" C:\path\to\pictures --share > result.json
```

- **A person must be there for the sharing.** After some minutes a button appears in the browser. Press it, choose a window in the browser's question, and press Share. The kit never chooses, and asks once in each run. When
  nothing is shared, the rest of the result is still written.
- **Which window:** the game, or the one named "reader kit: made game", which the kit opens for this.
- **The folder** holds PNG pictures of the game from a browser's sharing; folders in it count too. At most 150 are read (`--most`).
- Files ending in `-own.png` are LeafPeek's own exact captures, and are left out.
- `--letters mac` when they were shared from a Mac.
- **It takes about 10 minutes.** Leave the browser's windows alone after sharing, plug a laptop in, and close other heavy programs.
- **Try it first in 3 minutes, without sharing:** leave out `--share` and add `--hidden 60 --most 40`.
- Edge is used, else Chrome, where Windows usually has them. `--browser` names another program.
- `--out <file>` writes the result there instead of printing it. Better in Windows PowerShell, whose `>` may write another kind of text file.
- If the path is too long for Windows, copy this folder to a short one and add `--repository <the repository>`.

**Without `--share`** the page draws the pictures on a canvas and follows that. No permission is asked for. This is the only way on a Mac: there `--share` is refused, since the system would ask again and again about
recording the screen.

## What it does

1. Downloads Pyodide once into the system's temporary folder (`--downloads` for another), and checks every file.
2. Reads the pictures on the desktop with one OpenCV thread, then in the browser, and compares every value.
3. Starts the reader three times: the first without the browser's cache.
4. Follows a shared window or the canvas, twice a second: in front, behind another tab for 7 minutes, and, with a shared window, behind another window.

What it follows sets the pace, and each picture is fetched. What is then read is one of the first 12 kept pictures, so that the work is that of real play whatever was shared.

## What it leaves alone

- It sees only the window that the person shares, and keeps and reads nothing of it: only its size is written down.
- It is no copy of a slower computer. The debugging protocol's slowdown reaches pages only, not workers, as was measured on the Windows PC.
- The browser gets a new profile, which is removed at the end, and can reach this computer only.
- Nothing is installed and nothing is sent. The pages are served on `127.0.0.1`.
- `result.json` holds counts, times, versions and the processor's name: no value, no player's name and no picture.

## What it downloads

Pyodide 314.0.8. A file with another SHA-256 is refused.

| From | File | SHA-256 |
|---|---|---|
| `https://registry.npmjs.org/pyodide/-/` | `pyodide-314.0.8.tgz` | `9a52704e0ae5b07aaacb8e4fed9f1658e8024694a078695ea45ac79dee4cefcb` |
| `https://cdn.jsdelivr.net/pyodide/v314.0.8/full/` | `numpy-2.4.6-cp314-cp314-pyemscripten_2026_0_wasm32.whl` | `a292c1f5d7d8a2208cd5e94fc467604c131cabcd2fc14fed6eefde121e7fabdf` |
| the same | `opencv_python-4.11.0.86-cp314-cp314-pyemscripten_2026_0_wasm32.whl` | `469a8ba6758ec4e0bce12436da977a1db3a953e320927c3f55ca6233a5d20acf` |
| the same | `pyyaml-6.0.3-cp314-cp314-pyemscripten_2026_0_wasm32.whl` | `a05d2a48c13ed72a8c60c73b30b753a25c3a591bb66c15428b7e95e69a9e806f` |

The three packages' checksums are those in the lock file inside the npm package. The npm file was checked against the SHA-512 its registry gives.

## Reading the result

- `compared`: `different values` should be 0. `only another reason for none` may be more, from a known fault with large pictures (section 1 of the findings).
- `live` → `phases`: `a second` should be near 2 in every phase, and `gap ms` near 500. The times read there are of the kept pictures, whatever size the shared window has.
- **With the canvas, reading is slower behind another tab:** on the Mac 2.6 times (117 against 316 ms, twice the same), at 1.8 pictures a second. While a tab was captured, earlier, it was not slower. So only a run with `--share` says how a real share fares.
- `live` → `source`: what was followed, `window` or `canvas`.
- `live` → `the reader's page is`: `visible`, then `hidden`. Behind the other window it can be either.
- `share of one core, by process`: the first `renderer` is the reader.

## Tried so far

On a Mac with Chromium 159, `--headless`, with the canvas; `--play` in the same way, with each way to end but the player's own "Stop sharing", which was only imitated. **Untried, and first tried on the Windows PC:** the sharing itself, the phase behind the other window, a browser with windows, Edge, and Windows.
