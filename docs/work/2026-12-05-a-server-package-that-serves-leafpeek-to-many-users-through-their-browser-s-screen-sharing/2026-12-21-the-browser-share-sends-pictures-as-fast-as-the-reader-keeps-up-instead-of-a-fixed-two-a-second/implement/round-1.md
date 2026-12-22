# Implement round 1

Branch `faster-share`, worktree `.claude/worktrees/faster-share`, written on the Mac on 2026-12-21, unattended. This round
does plan steps 1 to 7 and stops at step 8: the Windows runs (W1 to W6) are below, ready to pass on. Step 9 (applying the
measurements, D9, the ceiling) is round 2. The ceiling stays 4 here. No change under `leafpeek/platform/`, and no dependency.

It answers no rejection: there is none yet.

## What was done, step by step

1. **The share answers a picture when a reader takes it** (D1, D3, D5; commit b6dd0e2a).
   - `browser_share.Share` keeps `taken` (only grows, under `_changed`) and a stopping mark. `after(number, wait, take=True)`
     sets `taken` in the locked step that gives the picture; a 204 sets nothing. `held(n)` waits until `taken >= n`, `UNTAKEN`
     (1 s), or stopping. `do_POST` puts, holds, then answers 204 with `X-Holds: taken`; all writes are outside the lock.
   - `GET /latest?...&watch=1` takes nothing; `latest(..., watch=True)` asks so. The share's own line, `browser-check
     --shared` and `tools/measure_picture_rate.py` (unless `--take`) watch.
   - Tests (criteria 1 to 6) in `tests/test_browser_share.py`, each POST from its own thread, the share's `held` wrapped to
     know the POST waits. An autouse fixture sets `UNTAKEN` to 0 so the tests that post and then read work as before.
2. **`SharedInput` asks again once the engine took what it handed on** (D4; commit 9335b5a4).
   - `PushInput.submit` returns the number it queued, or None; `next` sets `used` under a `Condition`; `wait_used(n,
     seconds)` waits without polling; `close()` ends every wait and `open()` clears that.
   - `SharedInput` waits `wait_used(n, LOST)` after a `submit` that returned n; its `open` and `close` open and close its
     `PushInput`, so `Engine.stop` ends the wait.
   - Tests: five in `tests/test_engine.py`; four in `tests/test_browser_share.py` (criterion 7). The test of the slower reader
     (picture rate item, D5) was changed to the new behaviour: picture 2 waits for the engine, 3 is never asked for, 4 is.
3. **The page** (D2, B3; commit 7c5f3d62).
   - `PACE_MS` is gone. `MOST_PER_SECOND = 4`, `?most=N` (1 to the ceiling) lowers it. Both the worker and the page-thread
     loop begin the next picture on the share's answer, no sooner than `1000 / most` ms after the last began; after an
     answer without `X-Holds: taken`, or a failed send, no sooner than 500 ms (`OLD_MS`). `AGAIN_MS` counts from the start of
     the last send; the fallback's frame wait is shortened by the time since then.
   - `tools/check_share_page.py`: a simulated reader (`--reader-ms`, default 150) that takes through `browser_share.latest`;
     settling waits on arrivals instead of fixed sleeps; cases for criteria 10 to 15; processor time a second of the
     processes whose command line holds the check's own profile folder (M2). The old `PACE_MS 1000` and "slow sends" cases
     are replaced; the restart, Stop, still-window, resize, failing-once and failing-worker cases stay with their limits.
4. **Timings** (D6, D7; commit 8e9c91cf).
   - The page sends `made_ms`; the share adds `upload_ms`, and `X-Held-Ms` and `X-Waited-Ms` to each 200 answer; `latest`
     returns them as `held_ms`, `waited_ms`.
   - `SharedInput.timings()` keeps a minute of each taken picture's parts; `timing_line` makes the minute line, which
     `browser-app` prints with `LEAFPEEK_DEVELOPMENT=1`. The share counts pictures given to takers and bytes given;
     `_ten_second_line` is its line.
5. **`leafpeek run --rate`** (1 to 10, default 4; outside it, one line and nothing starts) and `tasks/faster-share-eight.yaml`
   (commit 2205cc28).
6. **M1**: `tools/measure_fewer_pictures.py` (commits e4a84b37 and 473f2863), run below; then the page check on the Mac, below.
7. **Texts and documents** (D8; commit e4a84b37): the page's sentence; `docs/displays.md` (the pace, `?most`, `watch=1`,
   `X-Holds`, the timing headers and lines); design 5.5, the `PushInput` lines of 5.5 and section 15, the line on gain messages
   (`:1536`), and a dated line in section 19; `docs/compatibility.md` (the gain messages note, with a link to this item);
   README's `leafpeek run` row; `docs/recordings.md`; the three capabilities; the release note. The rate measured at home is
   for round 2. `grep -rniE "about (two pictures|twice) a second" docs/*.md docs/capabilities leafpeek` prints nothing.

## Test results (run just now, 2026-12-21)

```
.venv/bin/pytest -q tests/test_browser_share.py tests/test_engine.py tests/test_browser_check.py tests/test_run.py
  tests/test_host_process.py tests/test_player_shop_browser.py tests/test_tasks.py tests/test_no_fixed_sleeps.py
  tests/test_port_in_use.py tests/test_look.py tests/test_version.py
834 passed, 33 skipped in 20.64s
python -m leafpeek check-rules leafpeek/   ->  No forbidden names found. (exit 0)
tcw validate                               ->  0 errors, 0 warnings, 0 unresolved
```

Every new test was seen failing before its code: steps 1 and 2 failed for the missing `UNTAKEN`, `held`, `used`,
`wait_used`; step 4's for the missing headers and functions; step 5's for the unknown option. The test that a late picture
is not queued passed at once (submit already returned None); with the early return changed to return the number, it failed.
The full suite is left to the orchestrator.

## M1 (offline, on the Mac)

Read only; nothing written. Load before and after is the `uptime` lines. M1 counts readings, so the load matters little.

```
 9:46  up 1 day, 23:35, 3 users, load averages: 5.73 4.55 3.55
gains-2560: 89 pictures, 0.343 s apart (median), doubled, read as Chrome on a Mac sends it; the status bar's EXP rose 930 over every picture.
  every picture (1 start): EXP messages 22, EXP told 930, EXP rise seen 930, EXP told beyond the rise 0, meso messages 13, mesos told 641, items told 15, shop rows read 0, items described 0
  one in 2 (2 starts): EXP messages 20, EXP told 846, EXP rise seen 909.5, EXP told beyond the rise 0, meso messages 12.5, mesos told 617.5, items told 14.5, shop rows read 0, items described 0
  one in 4 (4 starts): EXP messages 15.75, EXP told 665.75, EXP rise seen 899.25, EXP told beyond the rise 0, meso messages 10.25, mesos told 503.5, items told 12.75, shop rows read 0, items described 0
  items told or described (every picture): Charm of the Undead, Dexterity Potion, Horny Mushroom Cap, Milk Jug, Orange Potion, Pie Flour, Pumpkin Piece
gains-bright: 360 pictures, 0.250 s apart (median), normal size, read as recorded; the status bar's EXP rose 641 over every picture.
  every picture (1 start): EXP messages 14, EXP told 641, EXP rise seen 641, EXP told beyond the rise 0, meso messages 11, mesos told 585, items told 9, shop rows read 0, items described 5, seconds to the new map's name 1.00
  one in 2 (2 starts): EXP messages 14, EXP told 641, EXP rise seen 641, EXP told beyond the rise 0, meso messages 11, mesos told 585, items told 9, shop rows read 0, items described 4.5, seconds to the new map's name 1.13
  one in 4 (4 starts): EXP messages 14, EXP told 641, EXP rise seen 641, EXP told beyond the rise 0, meso messages 11, mesos told 585, items told 8.75, shop rows read 0, items described 3.75, seconds to the new map's name 1.37
  items told or described (every picture): Black Green-Lined Shoes, Blood Avarice, Dark Avenger, Fire Boar's Tooth, Firewood, Meba, Milk Jug, Pumpkin Piece, Squishy Shoes, Wild Boar Tooth
gains-bright-2: 360 pictures, 0.250 s apart (median), normal size, read as recorded; the status bar's EXP rose 1012 over every picture.
  every picture (1 start): EXP messages 34, EXP told 1012, EXP rise seen 1012, EXP told beyond the rise 0, meso messages 24, mesos told 857, items told 20, shop rows read 0, items described 8, seconds to the new map's name 1.01
  one in 2 (2 starts): EXP messages 34, EXP told 1012, EXP rise seen 1012, EXP told beyond the rise 0, meso messages 24, mesos told 857, items told 20, shop rows read 0, items described 6, seconds to the new map's name 1.13
  one in 4 (4 starts): EXP messages 33.5, EXP told 991.5, EXP rise seen 991.5, EXP told beyond the rise 0, meso messages 24, mesos told 857, items told 19.25, shop rows read 0, items described 4, seconds to the new map's name 1.38
  items told or described (every picture): Black Green-Lined Shoes, Blood Avarice, Bronze Aroa Boots, Brown Jester, Dark Pilfer, Emerald Earrings, Fire Boar's Tooth, Forked Dagger, Horny Mushroom Cap, Iron Ore, Pie Flour, Pumpkin Piece, Red Potion, Slime Bubble, Snail Shell, Squishy Liquid, Tree Branch, Weighted Earrings
gameplay-2026-12-03: 847 pictures, 0.250 s apart (median), normal size, read as recorded; the status bar's EXP rose 4730 over every picture.
  every picture (1 start): EXP messages 604, EXP told 4679, EXP rise seen 4730, EXP told beyond the rise 0, meso messages 49, mesos told 2472, items told 65, shop rows read 0, items described 11
  one in 2 (2 starts): EXP messages 590, EXP told 4577, EXP rise seen 4724, EXP told beyond the rise 0, meso messages 48.5, mesos told 2443.5, items told 61.5, shop rows read 0, items described 9
  one in 4 (4 starts): EXP messages 419.25, EXP told 3281.5, EXP rise seen 4708.75, EXP told beyond the rise 0, meso messages 37.5, mesos told 1889.25, items told 43.75, shop rows read 0, items described 7.25
  items told or described (every picture): Blood Avarice, Blue Bamboo Hat, Blue Potion, Bronze Ore, Charm of the Undead, Dark Pilfer, Eagle Crow, Gold Ore, Horny Mushroom Cap, Iron Dagger, Kumbi Throwing Stars, Lemon, Meba, Milk Jug, Orange Potion, Pie Flour, Pumpkin Piece, Return Scroll to Perion, Scimitar
map-change-1: 40 pictures, 0.250 s apart (median), normal size, read as recorded; the status bar's EXP rose 0 over every picture.
  every picture (1 start): EXP messages 0, EXP told 0, EXP rise seen 0, EXP told beyond the rise 0, meso messages 0, mesos told 0, items told 0, shop rows read 0, items described 0
  one in 2 (2 starts): EXP messages 0, EXP told 0, EXP rise seen 0, EXP told beyond the rise 0, meso messages 0, mesos told 0, items told 0, shop rows read 0, items described 0
  one in 4 (4 starts): EXP messages 0, EXP told 0, EXP rise seen 0, EXP told beyond the rise 0, meso messages 0, mesos told 0, items told 0, shop rows read 0, items described 0
map-change-2: 40 pictures, 0.250 s apart (median), normal size, read as recorded; the status bar's EXP rose 0 over every picture.
  every picture (1 start): EXP messages 0, EXP told 0, EXP rise seen 0, EXP told beyond the rise 0, meso messages 0, mesos told 0, items told 0, shop rows read 0, items described 0
  one in 2 (2 starts): EXP messages 0, EXP told 0, EXP rise seen 0, EXP told beyond the rise 0, meso messages 0, mesos told 0, items told 0, shop rows read 0, items described 0
  one in 4 (4 starts): EXP messages 0, EXP told 0, EXP rise seen 0, EXP told beyond the rise 0, meso messages 0, mesos told 0, items told 0, shop rows read 0, items described 0
map-change-3: 40 pictures, 0.250 s apart (median), normal size, read as recorded; the status bar's EXP rose 0 over every picture.
  every picture (1 start): EXP messages 2, EXP told 86, EXP rise seen 0, EXP told beyond the rise 0, meso messages 0, mesos told 0, items told 0, shop rows read 0, items described 0
  one in 2 (2 starts): EXP messages 3, EXP told 131, EXP rise seen 0, EXP told beyond the rise 0, meso messages 3, mesos told 158, items told 0, shop rows read 0, items described 0
  one in 4 (4 starts): EXP messages 2.25, EXP told 98.25, EXP rise seen 0, EXP told beyond the rise 0, meso messages 1.75, mesos told 93.25, items told 0, shop rows read 0, items described 0
map-change-4: 44 pictures, 0.250 s apart (median), normal size, read as recorded; the status bar's EXP rose 0 over every picture.
  every picture (1 start): EXP messages 2, EXP told 86, EXP rise seen 0, EXP told beyond the rise 0, meso messages 0, mesos told 0, items told 0, shop rows read 0, items described 0
  one in 2 (2 starts): EXP messages 2.5, EXP told 104.5, EXP rise seen 0, EXP told beyond the rise 0, meso messages 2, mesos told 100, items told 0, shop rows read 0, items described 0
  one in 4 (4 starts): EXP messages 1.75, EXP told 72.75, EXP rise seen 0, EXP told beyond the rise 0, meso messages 1.75, mesos told 87.75, items told 0, shop rows read 0, items described 0
sweatbottom-shop: 120 pictures, 0.250 s apart (median), normal size, read as recorded; the status bar's EXP rose 0 over every picture.
  every picture (1 start): EXP messages 0, EXP told 0, EXP rise seen 0, EXP told beyond the rise 0, meso messages 0, mesos told 0, items told 0, shop rows read 46, items described 14
  one in 2 (2 starts): EXP messages 0, EXP told 0, EXP rise seen 0, EXP told beyond the rise 0, meso messages 0, mesos told 0, items told 0, shop rows read 44.5, items described 11.5
  one in 4 (4 starts): EXP messages 0, EXP told 0, EXP rise seen 0, EXP told beyond the rise 0, meso messages 0, mesos told 0, items told 0, shop rows read 41.5, items described 6.5
  items told or described (every picture): Arrows for Bows, Arrows for Crossbows, Blood Avarice, Dark Avenger, Iron Ore, Mithril Maul, Orange, Red Sauna Robe, Return Scroll to Sleepywood, Slime Bubble, Snail Shell, Squishy Liquid, Subi Throwing Stars, Tree Branch
own-shop-open: 32 pictures, 0.250 s apart (median), normal size, read as recorded; the status bar's EXP rose 0 over every picture.
  every picture (1 start): EXP messages 0, EXP told 0, EXP rise seen 0, EXP told beyond the rise 0, meso messages 0, mesos told 0, items told 0, shop rows read 0, items described 0
  one in 2 (2 starts): EXP messages 0, EXP told 0, EXP rise seen 0, EXP told beyond the rise 0, meso messages 0, mesos told 0, items told 0, shop rows read 0, items described 0
  one in 4 (4 starts): EXP messages 0, EXP told 0, EXP rise seen 0, EXP told beyond the rise 0, meso messages 0, mesos told 0, items told 0, shop rows read 0, items described 0
auto-session-20261204-105026: 955 pictures, 0.334 s apart (median), doubled, read as Chrome on a Mac sends it; the status bar's EXP rose 0 over every picture.
  every picture (1 start): EXP messages 0, EXP told 0, EXP rise seen 0, EXP told beyond the rise 0, meso messages 0, mesos told 0, items told 0, shop rows read 74, items described 98
  one in 2 (2 starts): EXP messages 0, EXP told 0, EXP rise seen 0, EXP told beyond the rise 0, meso messages 0, mesos told 0, items told 0, shop rows read 73.5, items described 98
  one in 4 (4 starts): EXP messages 0, EXP told 0, EXP rise seen 0, EXP told beyond the rise 0, meso messages 0, mesos told 0, items told 0, shop rows read 73.25, items described 84.25
  items told or described (every picture): Adamantium Ingot, Adamantium Ore, Amethyst Ore, Animal Fur Bundle, Apple, Aquamarine Ore, Arrows for Bows, Arrows for Crossbows, Black Crystal Ore, Black Green-Lined Shoes, Black Justice Cape, Blood Avarice, Blue Axe, Blue Bamboo Hat, Blue Hawkeye, Blue Potion, Blue Shark, Bronze Ingot, Bronze Ore, Brown Jester, Charm of the Undead, Dagger Attack Scroll: Greater, Dark Avenger, Dark Cleave, Dark Master Sergeant, Dark Pilfer, Dexterity Potion, Diamond Ore, Eagle Crow, Egg, Emerald Earrings, Emerald Ore, Fall Store Permit, Forked Dagger, Fragment of Magic, Garnet Ore, Gold Ingot, Gold Ore, Horny Mushroom Cap, Iron Dagger, Iron Ore, Item Megaphone, Kumbi Throwing Stars, Lakelis Statue, Leather, Lemon, Magic Potion, Meat, Meba, Megaphone, Milk Jug, Mithril Ingot, Mithril Maul, Mithril Ore, Mithril War Boots, Mokbi Throwing Stars, Niam, Opal Ore, Orange, Orange Potion, Orihalcon Ingot, Orihalcon Ore, Pet Food, Pie Flour, Pumpkin Pie, Pumpkin Piece, Pure Water, Red Potion, Red Sauna Robe, Return Scroll - Nearest Town, Return Scroll to Ellinia, Return Scroll to Forgotten Hollow, Return Scroll to Henesys, Return Scroll to Kerning City, Return Scroll to Lith Harbor, Return Scroll to My Home, Return Scroll to Perion, Return Scroll to Sleepywood, Safety Charm, Sap of Ancient Tree, Sapphire Ore, Scimitar, Screw, Silver Ingot, Silver Ore, Sky Sneak Pants, Squishy Shoes, Steel Shield, Stiff Feather, Subi Throwing Stars, The Green Relaxer, Topaz Ore, Torn Ledger Pages, Unagi, Warrior Potion, Weighted Earrings, White Potion, Wild Boar Tooth
exit 0
 9:53  up 1 day, 23:42, 3 users, load averages: 3.12 4.79 4.21
```

What it says (the decision is round 2's, D9):

- **4 a second tells more than 2** on every measure that reads: EXP told (gameplay-2026-12-03 4,679 against 4,577;
  gains-2560 930 against 846), mesos (2,472 against 2,443.5), items (65 against 61.5), shop rows (sweatbottom-shop 46 against
  44.5; auto-session 74 against 73.5), items described (14 against 11.5; 11 against 9; 8 against 6), and seconds to a new
  map's name (1.00 against 1.13 on gains-bright, 1.01 against 1.13 on gains-bright-2).
- **Worse on none that can be checked**: EXP told never exceeds the status bar's rise. map-change-3 and -4 are the exception
  to watch: there the status bar does not read, and one in 2 told more EXP and mesos than every picture (131 against 86;
  158 against 0). Nothing there says whether every picture missed messages or one in 2 told some twice.
- So the M1 half of D9's benefit rule looks met; its other half (the Mac reads over 2.5 a second) waits for W5.

## The page check on the Mac (a first try; criteria 10 to 15 count only from W1 and W2)

Chrome 159.0.8154.108, macOS 27.3, headless, at low priority, nothing else of this round running. All checks passed. The
processor time reads (`ps` finds the helpers by their profile folder).

```
 9:53  up 1 day, 23:42, 3 users, load averages: 3.27 4.79 4.22
The share on port 54875, the orders on http://127.0.0.1:54874; the reader asks again 150 ms after each picture.
pass  worker, in front: 3.6 to 4.05 pictures a second, PNG under 300 ms, from the worker  {'pictures_a_second': 3.88, 'changed': 31, 'png_ms_median': 60, 'png_ms_most': 71, 'again': 0, 'sizes': [(2560, 1440)], 'worker': [True], 'visible': ['visible'], 'processor_a_second': 0.33, 'taken_a_second': 3.88, 'untaken_a_second': 0.0, 'made_upload_held_ms_median': 84}
pass  worker, in front: 3.6 to 4.05 pictures a second, PNG under 300 ms, from the worker: every picture taken (criterion 12), never two sends at once  most at once: 1
pass  worker, in front: made, uploaded and held, median under 300 ms (criterion 13)  84
pass  worker, hidden: 3.6 to 4.05 pictures a second, PNG under 300 ms, from the worker  {'pictures_a_second': 3.88, 'changed': 31, 'png_ms_median': 60, 'png_ms_most': 72, 'again': 0, 'sizes': [(2560, 1440)], 'worker': [True], 'visible': ['hidden'], 'processor_a_second': 0.35, 'taken_a_second': 3.88, 'untaken_a_second': 0.0, 'made_upload_held_ms_median': 84}
pass  worker, hidden: 3.6 to 4.05 pictures a second, PNG under 300 ms, from the worker: every picture taken (criterion 12), never two sends at once  most at once: 1
pass  worker, hidden: made, uploaded and held, median under 300 ms (criterion 13)  84
pass  worker, shown again: 3.6 to 4.05 pictures a second, PNG under 300 ms, from the worker  {'pictures_a_second': 3.88, 'changed': 31, 'png_ms_median': 65, 'png_ms_most': 72, 'again': 0, 'sizes': [(2560, 1440)], 'worker': [True], 'visible': ['visible'], 'processor_a_second': 0.34, 'taken_a_second': 3.88, 'untaken_a_second': 0.0, 'made_upload_held_ms_median': 89}
pass  worker, shown again: 3.6 to 4.05 pictures a second, PNG under 300 ms, from the worker: every picture taken (criterion 12), never two sends at once  most at once: 1
pass  worker, shown again: made, uploaded and held, median under 300 ms (criterion 13)  89
pass  no reader, the window changing: 0.8 to 1.2 pictures a second  {'pictures_a_second': 0.9, 'changed': 9, 'png_ms_median': 58, 'png_ms_most': 74, 'again': 0, 'sizes': [(2560, 1440)], 'worker': [True], 'visible': ['visible'], 'processor_a_second': 0.14}
pass  no reader, the window still: 0.8 to 1.2 pictures a second, all sent again  {'pictures_a_second': 0.9, 'changed': 0, 'png_ms_median': None, 'png_ms_most': None, 'again': 9, 'sizes': [(2560, 1440)], 'worker': [True], 'visible': ['visible'], 'processor_a_second': 0.02}
pass  nothing changes, with a reader: the last picture is sent again about once a second  {'pictures_a_second': 1.0, 'changed': 0, 'png_ms_median': None, 'png_ms_most': None, 'again': 5, 'sizes': [(2560, 1440)], 'worker': [True], 'visible': ['visible'], 'processor_a_second': 0.02, 'taken_a_second': 1.0, 'untaken_a_second': 0.0, 'made_upload_held_ms_median': None}
pass  share started again: the page says it is not answering, and tries at the pace, not in a loop  7 tries in 3 s; "LeafPeek's share is not answering (Failed to fetch); still sharing, trying again…"
pass  share started again: pictures come again, on the same stream  {'pictures_a_second': 4.0, 'changed': 16, 'png_ms_median': 61.5, 'png_ms_most': 70, 'again': 0, 'sizes': [(2560, 1440)], 'worker': [True], 'visible': ['visible'], 'processor_a_second': 0.35, 'taken_a_second': 4.25, 'untaken_a_second': 0.0, 'made_upload_held_ms_median': 86}
pass  Stop: no picture after it, and the page says so  {'pictures_a_second': 0.0, 'changed': 0, 'png_ms_median': None, 'png_ms_most': None, 'again': 0, 'sizes': [], 'worker': [], 'visible': [], 'processor_a_second': 0.18}, 'Sharing stopped. You can share again, or close this page.'
pass  sharing again on the same page  {'pictures_a_second': 3.75, 'changed': 15, 'png_ms_median': 54, 'png_ms_most': 74, 'again': 0, 'sizes': [(2560, 1440)], 'worker': [True], 'visible': ['visible'], 'processor_a_second': 0.35, 'taken_a_second': 3.75, 'untaken_a_second': 0.0, 'made_upload_held_ms_median': 83}
pass  the window changes its size: pictures of the new size, at the pace  {'pictures_a_second': 3.75, 'changed': 15, 'png_ms_median': 39, 'png_ms_most': 49, 'again': 0, 'sizes': [(1920, 1080)], 'worker': [True], 'visible': ['visible'], 'processor_a_second': 0.27, 'taken_a_second': 3.75, 'untaken_a_second': 0.0, 'made_upload_held_ms_median': 59}
pass  the browser ends the sharing: no picture after it, and the page says so  {'pictures_a_second': 0.0, 'changed': 0, 'png_ms_median': None, 'png_ms_most': None, 'again': 0, 'sizes': [], 'worker': [], 'visible': [], 'processor_a_second': 0.08}, 'The browser stopped sharing. Press the button to share again.'
pass  ?most=2, with the reader: at most 2.05 pictures a second  {'pictures_a_second': 1.88, 'changed': 15, 'png_ms_median': 67, 'png_ms_most': 73, 'again': 0, 'sizes': [(2560, 1440)], 'worker': [True], 'visible': ['visible'], 'processor_a_second': 0.21, 'taken_a_second': 1.88, 'untaken_a_second': 0.0, 'made_upload_held_ms_median': 92}
pass  ?most=2, with the reader: at most 2.05 pictures a second: every picture taken (criterion 12), never two sends at once  most at once: 1
pass  MOST_PER_SECOND 10: 4.5 or more pictures a second  {'pictures_a_second': 6.38, 'changed': 51, 'png_ms_median': 57, 'png_ms_most': 60, 'again': 0, 'sizes': [(2560, 1440)], 'worker': [True], 'visible': ['visible'], 'processor_a_second': 0.46, 'taken_a_second': 6.38, 'untaken_a_second': 0.0, 'made_upload_held_ms_median': 176}
pass  MOST_PER_SECOND 10: 4.5 or more pictures a second: every picture taken (criterion 12), never two sends at once  most at once: 1
pass  a share from before (no X-Holds), with the reader: at most 2.05 pictures a second  {'pictures_a_second': 1.88, 'changed': 15, 'png_ms_median': 58, 'png_ms_most': 64, 'again': 0, 'sizes': [(2560, 1440)], 'worker': [True], 'visible': ['visible'], 'processor_a_second': 0.2, 'taken_a_second': 1.88, 'untaken_a_second': 0.0, 'made_upload_held_ms_median': 82}
pass  a share from before (no X-Holds), with the reader: at most 2.05 pictures a second: every picture taken (criterion 12), never two sends at once  most at once: 1
pass  the page from main, with the reader: at most 2.05 pictures a second  {'pictures_a_second': 1.88, 'changed': 15, 'png_ms_median': 72, 'png_ms_most': 74, 'again': 0, 'sizes': [(2560, 1440)], 'worker': [True], 'visible': ['visible'], 'processor_a_second': 0.24, 'taken_a_second': 1.88, 'untaken_a_second': 0.0, 'made_upload_held_ms_median': None}
pass  the page from main, with the reader: at most 2.05 pictures a second: every picture taken (criterion 12), never two sends at once  most at once: 1
pass  the page from main, no reader: it keeps sending  {'pictures_a_second': 0.88, 'changed': 7, 'png_ms_median': 60, 'png_ms_most': 72, 'again': 0, 'sizes': [(2560, 1440)], 'worker': [True], 'visible': ['visible'], 'processor_a_second': 0.14}
pass  without MediaStreamTrackProcessor, no reader, the window changing: 0.8 to 1.2 pictures a second, from the page  {'pictures_a_second': 0.9, 'changed': 9, 'png_ms_median': 59, 'png_ms_most': 75, 'again': 0, 'sizes': [(2560, 1440)], 'worker': [False], 'visible': ['visible'], 'processor_a_second': 0.14}
pass  without MediaStreamTrackProcessor, no reader, the window still: 0.8 to 1.2 pictures a second  {'pictures_a_second': 0.9, 'changed': 9, 'png_ms_median': 62, 'png_ms_most': 80, 'again': 0, 'sizes': [(2560, 1440)], 'worker': [False], 'visible': ['visible'], 'processor_a_second': 0.07}
pass  without MediaStreamTrackProcessor, ?most=2, with the reader: at most 2.05 pictures a second  {'pictures_a_second': 2.0, 'changed': 16, 'png_ms_median': 73.0, 'png_ms_most': 79, 'again': 0, 'sizes': [(2560, 1440)], 'worker': [False], 'visible': ['visible'], 'processor_a_second': 0.24, 'taken_a_second': 2.0, 'untaken_a_second': 0.0, 'made_upload_held_ms_median': 77.0}
pass  without MediaStreamTrackProcessor, ?most=2, with the reader: at most 2.05 pictures a second: every picture taken (criterion 12), never two sends at once  most at once: 1
pass  one picture cannot be made: it is told, and pictures go on  {'pictures_a_second': 3.75, 'changed': 15, 'png_ms_median': 54, 'png_ms_most': 74, 'again': 0, 'sizes': [(2560, 1440)], 'worker': [True], 'visible': ['visible'], 'processor_a_second': 0.31, 'taken_a_second': 3.75, 'untaken_a_second': 0.0, 'made_upload_held_ms_median': 86}, 'A picture could not be made (made to fail once); still sharing, trying again…'
pass  the worker fails after taking the stream: the page says sharing ended, and nothing is sent  {'pictures_a_second': 0.0, 'changed': 0, 'png_ms_median': None, 'png_ms_most': None, 'again': 0, 'sizes': [], 'worker': [], 'visible': [], 'processor_a_second': 0.06}, 'Sharing ended: Uncaught Error: made to fail. Press the button to share again.'
All checks passed.
exit 0
 9:56  up 1 day, 23:45, 3 users, load averages: 2.23 3.57 3.82
```

## What the plan or spec got wrong

- **PushInput's tests are in `tests/test_engine.py`**, not `tests/test_inputs.py`, which does not exist (as planned).
- **Not every M1 recording is 4 a second**: gains-2560 and auto-session-20261204-105026 are 0.34 s apart (about 3 a second),
  so there M1 compares about 3, 1.5 and 0.75.
- **map-change-1 to -4 and own-shop-open read almost nothing** with today's readers (the map name never, the status bar
  hardly). The seconds to a map's name come from gains-bright and gains-bright-2, which change map once each.
- **"Told twice" as the same amount again within a short time does not work**: killing the same monster again gives the
  same EXP (gameplay-2026-12-03 had 459 such pairs with every picture and no excess). The tool reports EXP told beyond the
  status bar's rise instead; for mesos and items there is nothing to check against.
- **The plan's step 6 said implement stops before M1** for the orchestrator to say the Mac is quiet. This round's brief said
  to run M1 here; it did, and ran the page check alone after it.
- **`tools/measure_tolerant_reading.py` does not import `tests/chrome_like.py`** (it has its own older copy). The new tool
  puts `tests/` on its path and imports it.
- **The check still has timed windows**: each case's measuring window, and the 3 s in which the restart case counts tries.
  These are the workload being measured, not waits for something; every settling wait now waits on arrivals.
- **Without `MediaStreamTrackProcessor` the page reads a video element**, which gives no "still" signal, so its "window still"
  case sends changed pictures at the same pace (0.9 a second above). Criterion 15 holds by its rate.
- **The minute line in `browser-app`** is wired but has no test of its own (only `timing_line` has); W4 and W5 show it.
  `host_for` gained a `frames` argument so `browser-app` keeps its `SharedInput`.
- **A picture sent again is read in full by the engine** (`leafpeek/engine/loop.py:195`). It does not change the pace: such
  a picture is sent only while the window is still, one second after the last send began, whoever reads; when it is taken
  the page waits again for the next second. It costs one engine step a second while the game stands still.

## Records changed

- Capabilities: `tools/browser-share` (description and Gaps), `plugins/progression-tracker` and `helpers/gain-messages`
  (Gaps). The measured home rate is added in round 2. No taxonomy change.
- Documents: `docs/displays.md`, `docs/design.md` (5.5, the PushInput lines, `:1536`, section 19), `docs/compatibility.md`,
  `README.md`, `docs/recordings.md`, `docs/release-notes/upcoming/<this item>.md`, `leafpeek/tools/browser_share.html:15`.
- Collection task: `tasks/faster-share-eight.yaml` (M4).

## Steps for the Windows session (W1 to W6)

All on the PC, in PowerShell, in the LeafPeek folder, on branch `faster-share` at commit 473f2863 or later (the orchestrator
passes the branch over; it is not pushed). The local branch `main` must exist there too (criterion 14 reads
`git show main:leafpeek/tools/browser_share.html`). Report every printout in full, with `uptime`'s equivalent first: run
`Get-Counter '\Processor(_Total)\% Processor Time' -SampleInterval 2 -MaxSamples 3` before each step and copy it.

Addresses on 2026-12-21: the PC is 192.168.1.20, the Mac 192.168.1.10.

**W1 (game closed, any time).** Close everything that would load the PC, then:

```powershell
.venv\Scripts\python tools\check_share_page.py
```

It starts its own Chrome headless with an empty profile, at below-normal priority, on free ports of its own (never 8770 or
8772), and stops only that Chrome. It takes about 4 minutes. It ends with "All checks passed." or "N checks failed."

**W2 (game closed).** The same with the slower reader:

```powershell
.venv\Scripts\python tools\check_share_page.py --reader-ms 400
```

With 400 ms the reader-paced cases expect 2.2 to 2.6 pictures a second, the made-uploaded-held median under 550 ms, and
the `MOST_PER_SECOND 10` case the same 2.2 to 2.6.

**W3 (game open; the owner says when).**

1. On the PC: `.venv\Scripts\leafpeek browser-share --network 192.168.1.10`. Keep this window; it prints a line every
   10 seconds.
2. In the owner's own Chrome, open `http://127.0.0.1:8772/?most=2`, press "Share the game's window" and choose the game's
   window. Leave other tabs idle.
3. On the Mac (the orchestrator): stop the `browser-app` that runs now from the main tree (pid 58795 on 2026-12-21), and start
   it from the branch: `LEAFPEEK_DEVELOPMENT=1 .venv/bin/leafpeek browser-app --share 192.168.1.20:8772 --network` in the
   worktree (with the main tree's Python and `PYTHONPATH` set to the worktree). It prints its timing line once a minute.

**W4 (the owner playing at `?most=2`, for 2 minutes).** In a second PowerShell window, at normal priority, paste all four
lines at once; they take 2 minutes:

```powershell
$p = Start-Job { ping -n 120 192.168.1.10 | Select-String 'time[=<](\d+)ms' | ForEach-Object { [int]$_.Matches[0].Groups[1].Value } }
$s = Get-Counter -Counter '\Processor(_Total)\% Processor Time','\Process(chrome*)\% Processor Time','\Process(python*)\% Processor Time','\Network Interface(*)\Bytes Sent/sec' -SampleInterval 2 -MaxSamples 60
$s.CounterSamples | Group-Object { ($_.Path -replace '^\\\\[^\\]+','') -replace '\((\w+)#\d+\)','($1)' } | ForEach-Object { '{0}: {1:N1}' -f $_.Name, (($_.Group | Measure-Object CookedValue -Sum).Sum / 60) }
$t = @(Receive-Job $p -Wait | Sort-Object); 'ping: {0} answers, median {1} ms, 90th percentile {2} ms, most {3} ms' -f $t.Count, $t[[int]($t.Count / 2)], $t[[int]($t.Count * 0.9)], $t[-1]
```

Then copy: the counters' and the ping's printout; the share window's last twelve 10-second lines ("N pictures in the last
10 seconds; readers took … a second, and were given … MB a second."); and the share page's own line ("Shared: N pictures
sent, about X a second, …"). The orchestrator copies the Mac's two newest minute lines ("In the last 60 s, LeafPeek took …").

**W5 (the owner playing at the full pace).** Reload the share page at `http://127.0.0.1:8772/` (no `most`), share the
game's window again, play for a minute, then repeat W4 exactly and copy the same printouts. The owner then says whether the
game played as smoothly as in W4 (no stutter, no lag).

**W6 (the owner, any time; does not hold up review).** The collection task `faster-share-eight` in the Development plugin:
stop `leafpeek run` if it runs, start `$env:LEAFPEEK_DEVELOPMENT = "1"; .venv\Scripts\leafpeek run --overlay --rate 8`
(on the Mac `LEAFPEEK_DEVELOPMENT=1 .venv/bin/leafpeek run --overlay --rate 8`), and follow the task's steps. Afterwards
start LeafPeek again without `--rate`. Round 2 checks the recording's pictures are about 0.125 s apart and runs
`tools/measure_fewer_pictures.py faster-share-eight-1` on it.
