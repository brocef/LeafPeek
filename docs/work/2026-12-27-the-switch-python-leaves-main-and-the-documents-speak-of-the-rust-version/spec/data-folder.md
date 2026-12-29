# One data folder, 0.3 and 0.4 in turn

What was tried on 27 December 2026 on the Mac, and what each kind of file does. "0.3" is the code of the tag v0.3.0, "0.4" the program in Rust.

## How it was tried

Both programs were started whole, as `leafpeek run --overlay`, with their own plugins as programs. Only the game (made-up pictures), the canvas and the site of the icons were
stand-ins. A script then played the same evening with either: two sessions of the Tracker, one of them not ended, five looks into shops of three sellers, new items, an unread level,
settings of the core and of plugins, dragged and folded cards, a capture, a report, icons, and a plugin of the player's own.

After each evening both programs opened a copy of the same folder, and everything their pages and overlays showed was compared: 1,194 to 1,319 values.

| Tried | Result |
|---|---|
| A folder of 0.3, then 0.4, 0.3 and 0.4 | Both always showed the same. No row of the market, no session, recording, picture or name was gone |
| The same from a folder of 0.2 | The same. 0.4 changes the tables of the market as 0.3 does |
| 0.4 killed six times in the middle, and 0.3 too | Nothing half written was left, and both opened the folder alike |
| `data_folder` with an absolute path, with `~`, and with three values that cannot be used | Both use the same place, in either order |
| Damaged files | Both set them aside alike. **One fault, mended:** see below |
| Logs of 10 KB | Both go on in each other's log, and begin a new one at the same size |
| The folder of `browser-app` | Each reads the other's settings |
| The overlay's link | A page that joined 0.3 is known to 0.4, and the other way round, with a new code too |
| `recording list`, `info`, `moments`, `items`, `price` | The same words, but for two sentences of `items` on how the tables are brought up to date |

**The fault:** 0.4 kept a damaged settings file under a name with colons in it. Windows allows none there, so by the code the file could not have been set aside, and no setting of it
would have been saved until the player deleted it. The Mac took the name. Mended, with a test; the mend was not tried on Windows.

## Each kind of file

"Read by the other" was seen in the trial where nothing else is said. Paths are from the data folder.

| Files | Written by | Does 0.3 read what 0.4 wrote? |
|---|---|---|
| `settings/core.yaml`, `settings/plugins/*.yaml` | The host, at a plugin's first start and with each choice | Yes. The same text, byte for byte, but for the changed value |
| `settings/*.broken-<time>.yaml` | The host, for a file that cannot be read | Neither reads them |
| `overlay.json` | The overlay | Yes |
| `overlay-page.json` | `overlay --page`, when a page joins | Yes |
| `overlay-join.html` | `overlay --page`, deleted at its end | Neither reads it |
| `running.lock`, and `settings.lock` in the LeafPeek folder | **0.4 alone.** Empty files that stay | 0.3 does not know them, and they are in nobody's way |
| `plugin-data/progression_tracker/current.json`, `sessions.jsonl` | The Tracker | Yes. A session that one left unfinished, the other goes on with |
| `plugin-data/market_analyzer/scans.sqlite3` | The Market Analyzer | Yes. The same tables, and SQLite's own check finds nothing wrong |
| `plugin-data/<name>/` of the player's own plugins | The plugin | Yes, it is the same plugin. In 0.4 it needs a `python3` on the PATH that has LeafPeek's Python package |
| `plugins/` | The player | Neither writes there |
| `items/seen.json`, `items/*.png` | The engine | Yes |
| `item-icons/*.png` | The host | Yes |
| `recordings/*/recording.jsonl`, `frames/` | Captures, moments, `record` | Yes |
| `recordings/*/about.json` | `recording describe`, `cut` | Written by 0.3 here and read by 0.4; the other way in the book `recordings` |
| `recordings/*/labels.jsonl` | `label`, a tool for developers | Written by 0.3 here, left as it was by 0.4 |
| `overviews/*.png` | `recording moments` | Neither reads them |
| `debug/*.png`, `*.json` | The watcher | Both only count and delete them, by `debug_pictures_kept` |
| `logs/*.log`, `logs/plugins/*.log`, `.1`, `.2` … | Every program | Both go on at the end. Neither reads them |
| `reports/`, `tasks/events.jsonl` | Development mode | Yes |
| `browser-app/` | `browser-app` | Yes. It is a folder of the same kind |
| `tasks/<task>/`, `samples/`, `browser-check/` | Development mode, `browser-check` | **Not tried here** |

The things of the web page lie in the browser, not in this folder. The code that keeps them (`web/library/src/reader/store.ts`, `overlay/link.ts`) is the same in both versions.

## Both at once on one folder

A second 0.4 refuses to start. Between 0.3 and 0.4 only the port keeps them apart, so somebody has to give one of them another port on purpose. Two 0.3 at once gave the same
numbers of sessions and visits. Then this is spoilt:

- **A session that was not ended is in the history twice,** when it is ended in both. Of two that are not ended, only one is kept.
- **Names and pictures of new items** that only one of them saw can be gone from `items/seen.json`: each writes its own list over the other's. They are learned again when they are seen again.
- **Places of cards:** the last one to write wins.
- **Settings:** the last choice wins, and the log says so.

Nothing that stood in the market before was changed. A shop that both saw at the same time is there as two visits, so its rows count twice among the listings.

## What is kept as a test

`rust/books/old-folders/0.3.0.json` is a small folder that 0.3 wrote (235 KB, made-up names, plain grey pictures). `rust/leafpeek/tests/old_folder.rs` starts 0.4 on it, plays on,
and compares every file. The owner decided on 28 December 2026 that no version has to open what a later one kept. So nothing tests that any more, and the column on it in the table above is what was seen, not a promise.

## A copy of the owner's real folder (step B2)

Tried on the Mac on 27 December 2026, with the same stand-ins as above, and with counts alone as the result. The copy held all but `recordings/` (three small ones of 91 were taken), `debug/`,
`browser-check/`, and two folders that LeafPeek itself does not write: 78 visits, 580 listings, 1 sale, 45 checks, 110 slots, 15 ended sessions, 102 learned names with 127 pictures, 5 settings files, and
the folder of `browser-app` with 130 visits and 965 listings. The copy is deleted.

| Tried | Result |
|---|---|
| Both open the copy | 1,185 values in their panels, pages, settings and overlay: all equal |
| The Market Analyzer's page: 649 clicks, turned pages and searches, among them each recorded item's name | All answers equal (705,000 values, most of them compared many times) |
| The folder of `browser-app`, with 824 such actions | All equal, and both left the same rows and settings behind |
| `recording list`, `recording info`, `price` for the 45 checks | The same words. Every `price` answered that no price can be told from this folder, so none was compared |
| `items` | The same but for the two known sentences |
| 0.4 plays on, then 0.3, then 0.4 | After each turn no row, session, name, picture, recording or file was gone or changed, only settings that were chosen anew. Both then showed the same again (1,162 to 1,291 values) |
| The market's page once more after that, 200 actions | All equal |

Times in seconds, the middle one of five starts with the real rows. Other work ran on the Mac at the same time, for both alike.

| | 0.3 | 0.4 |
|---|---|---|
| From the start until the page answers | 0.33 | 0.08 |
| Until the Tracker's panel is there | 0.54 | 0.09 |
| Until the Market Analyzer's panel and page are there | 0.61 | 0.10 |
| A row of its page opens, or its table turns | 0.013 to 0.017 | 0.005 |
| Ending | 0.59 | 0.13 |

### On Windows

Tried on 28 December 2026 with a copy of the folder of the owner's Windows computer, without its recordings and other large folders of pictures: 1,138 visits, 9,032 listings, 25 sales, 263 checks,
471 slots, 4 ended sessions and one that was not ended. Both ran as `leafpeek host-process` with their plugins and got the same made-up picture. So the overlay's window, the page of `run`,
`recording`, `items`, `price` and the folder of `browser-app` were not tried here. 0.3 was the frozen Python in this repository, which differs from v0.3.0 only in the page's bundle and in the check of the rules.

| Tried | Result |
|---|---|
| Both open the copy | 1,061 values: all equal |
| The Market Analyzer's page: 450 clicks, turned pages and searches | All equal (250,000 values, most of them compared many times). The right end of a chart is the time at which it was drawn, and was up to 0.4 s apart |
| 0.4, 0.3, 0.4, 0.3 in turn on one folder, each with a session and two changed settings | After each turn no row, session or file was gone, but for `current.json` of a session that was ended. No warning in the log. New from 0.4: `running.lock`, and `party_quester.yaml`, which the folder had not had yet |
| Both on copies of that folder after the four turns | 801 values, and 150 more actions: all equal |

**Still open:** new checks of equipment on both systems. New checks of equipment were not made by 0.4 in either trial; those that 0.3 made stayed as they were.
