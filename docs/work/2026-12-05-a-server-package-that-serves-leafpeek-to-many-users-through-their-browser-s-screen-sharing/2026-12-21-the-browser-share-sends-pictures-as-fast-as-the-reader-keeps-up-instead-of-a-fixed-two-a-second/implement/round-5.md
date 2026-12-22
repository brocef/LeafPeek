# Implement round 5

Branch `faster-share`, worktree `.claude/worktrees/faster-share`, written on the Mac on 2026-12-21, unattended. No change
under `leafpeek/platform/`, and no dependency.

It answers review round 1 (`review/round-1.md`), points 1 to 4 of "What implement must do". Point 5, criterion 10, waits
for five PC reruns that the orchestrator records later; the check's limits are unchanged.

## 1. The connect-limit wording

Wording only; no behaviour changed.

- `leafpeek/tools/browser_share.py`:
  - `CONNECT_FIRST`'s comment gains "What the limit bounds". Each try's limit is for one address. `socket.create_connection`
    looks the name up first, outside any limit, and then tries each address of the name with that try's whole limit.
  - `Connection`'s docstring: the two tries together take at most the limit given for an address that is one IP address, as
    LeafPeek's default (127.0.0.1:8772) and documented (`--share 192.168.x.y:8772`) share addresses are. A name with several
    addresses, such as `localhost` (::1 and 127.0.0.1), can take longer, as one try could before this change.
  - `latest`'s docstring says the same in short.
- `docs/design.md`, section 19, "A reader's connection to the browser share": its "within the rest of the 4 s" gains the
  same sentence, since it made the same claim.
- Checked against the main tree's Python: `socket.create_connection` loops over `getaddrinfo`'s answers and calls
  `settimeout(timeout)` on each socket.
- No real bound was added. Bounding a name with several addresses would mean resolving the name ourselves and dividing the
  limit between its addresses. That changes behaviour for no address LeafPeek uses, so it was left out.

## 2. The "two a second told as much as four" sentence

Changed to what this item's M1 measured (round 1, "M1"). Found by `grep -rniE "as much as (four|4)|11 recordings"` over
`docs/*.md`, `docs/capabilities`, `leafpeek`, `README.md` and the release notes; it was in three places, and in no
`description.md`.

- `helpers/gain-messages`, Gaps: reading one picture in two tells less. Offline, one in two told 846 EXP where every picture
  told 930 (gains-2560), and 4,577 where every picture told 4,679 (gameplay-2026-12-03), and the same on gains-bright and
  gains-bright-2.
- `plugins/progression-tracker`, Gaps: the same, in short ("two of four recordings").
- `docs/design.md` 5.5, "A browser's pace": the earlier result stays, labelled as the 2026-12-18 item's, on its 11 recordings
  with about 20 messages in all. Then M1's result follows, as the later and larger measurement, ending "So the share sends up
  to 4 a second". That agrees with section 19's line ("reading every picture told more than reading one in two").
- The records were changed as `tcw capabilities procedure create` says: only the Gaps changed, and each description is still
  true of the whole capability, so it was left as it is.

**A correction to the brief.** The brief called all of these "4-a-second recordings". gains-2560 is not: its pictures are
0.343 s apart (round 1, "What the plan or spec got wrong"), so there M1 compared about 3 a second with about 1.5. The texts
say so ("at about 3 a second"). gameplay-2026-12-03, gains-bright and gains-bright-2 are 4 a second.

## 3. A test of `browser-app`'s minute line

New in `tests/test_browser_share.py`: `test_the_app_tells_its_timing_line_once_a_minute_only_in_development_mode`, run with
development mode on and off.

- It runs the real `browser_app._run`, as the other `_run` tests there do (`Host.start` and `Host.stop` stood in for).
- `_AppClock` stands in for `browser_app`'s `time`. Each half-second pause of the loop moves the clock on at once, so no
  test time passes and nothing sleeps. It also stands in for `platform.stop_requests()`, and asks the app to stop once
  `2 × KEPT + 1` seconds have passed. It records each line `tell` is given, with the clock's time.
- With `LEAFPEEK_DEVELOPMENT=1`, exactly two lines are told, at `KEPT` and at `2 × KEPT`: "In the last 60 s, LeafPeek took 0
  pictures, 0.00 a second." Without it, none.
- **Seen failing** three ways, each put back with `git checkout`:
  - the line taken out of `_run`: the development case failed;
  - `development` forced on: the case without development mode failed;
  - the line told a second early (`>= KEPT - 1`): the development case failed.

## 4. The PC printouts

- **[round-5-pc-runs.md](round-5-pc-runs.md)** holds the PC runs as received. It copies whole the orchestrator's five notes
  (`w1-w2.md`, `w4-w5-pc.md`, `clean-reruns.md`, `round3-reruns.md`, `round4-reruns.md`).
- **Received only as summaries:**
  - W1 and W2, and the reruns W1b and W1c. The Windows session sent their results and figures, not their printouts, which
    stayed on the PC.
  - Parts of the reruns of rounds 2, 3 and 4. Pass counts, counters and the `record:` lines of the failing cases came. Some
    record lines were shortened ("..."), and the passing lines were described, not copied.
- **In full:** W4 and W5 (counters, ping, the share's lines, the share page's lines), and round 3's R2 records but for one
  shortened line. The Mac's minute lines are already in round 2.
- **Checked before adding:** the notes hold timings, counters and the two home-network addresses (already in round 1). No
  player, character or seller name, and no picture. The PC's lists of running programs were left out afterwards (613eb253).

## Tests and checks (run just now, 2026-12-21)

```
.venv/bin/pytest -q -n 0 tests/test_browser_share.py -k timing_line_once_a_minute   ->  2 passed
  (with the line removed: [True] failed; development forced on: [False] failed; told a second early: [True] failed)
.venv/bin/pytest -q tests/test_browser_share.py tests/test_no_fixed_sleeps.py        ->  189 passed in 3.29s
python -m leafpeek check-rules leafpeek/                                             ->  No forbidden names found. (exit 0)
tcw validate                                                                          ->  0 errors, 0 warnings, 0 unresolved
git diff --stat origin/main...HEAD -- leafpeek/platform pyproject.toml package.json web/library/package.json  ->  prints nothing
```

The full suite is left to the orchestrator.

## Records changed

- Capabilities: `helpers/gain-messages` and `plugins/progression-tracker` (Gaps). No taxonomy change.
- Documents: `docs/design.md` (5.5 and section 19).
- `leafpeek/tools/browser_share.py`: comments and docstrings only.

## Still open

- Point 5, criterion 10: the five PC reruns of "worker, hidden" (the orchestrator).
- W6 (`tasks/faster-share-eight.yaml`) has not arrived; it does not hold up review.
- The separate item from review round 1 (`SharedInput` restarted at once, and two POSTs in flight) is for the orchestrator
  to file.
