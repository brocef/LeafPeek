# The reader kit: LeafPeek's reader inside a browser, measured on this computer

Throw-away code for the work item this folder belongs to. It answers, for one computer: does the reader read the same in a browser as on the desktop, how fast, and does it go on in a hidden tab?

## Run it

From the repository, on Windows, with LeafPeek's own Python (`.venv`, as CONTRIBUTING.md says):

```
.venv\Scripts\python "<this folder>\run.py" C:\path\to\pictures > result.json
```

- **The folder** holds PNG pictures of the game from a browser's sharing; folders in it count too. At most 150 are read (`--most`).
- `--letters mac` when they were shared from a Mac.
- **It takes about 10 minutes.** Leave the mouse, the keyboard and the windows alone meanwhile, plug a laptop in, and close other heavy programs.
- **Try it first in 3 minutes:** `--hidden 60 --most 40`.
- Edge is used, else Chrome, where Windows usually has them. `--browser` names another program.

## What it does

1. Downloads Pyodide once into the system's temporary folder (`--downloads` for another), and checks every file.
2. Reads the pictures on the desktop with one OpenCV thread, then in the browser, and compares every value.
3. Starts the reader three times: the first without the browser's cache.
4. Opens a second window that shows the first 12 of those pictures, shares that window, and reads twice a second: in front, behind another tab for 7 minutes, and behind the other window. If a window cannot be shared, it shares that tab, and says so.

## What it leaves alone

- It never looks at the game. The only window it shares is its own, chosen by its title. If the browser shows its own picker all the same, press Cancel.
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
- `live` → `the reader's page is`: `visible`, then `hidden`. Behind the other window it can be either.
- `share of one core, by process`: the first `renderer` is the reader.

## Tried so far

On a Mac with Chromium 159 and `--headless`, which shares a tab. **The shared window, the phase behind the other window, and Windows are untried.**
