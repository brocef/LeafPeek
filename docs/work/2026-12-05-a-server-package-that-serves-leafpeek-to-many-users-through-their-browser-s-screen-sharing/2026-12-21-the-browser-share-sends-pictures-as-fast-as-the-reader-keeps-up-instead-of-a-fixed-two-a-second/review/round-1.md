---
verdict: rejected
judges: 4
---

# Review round 1

**Who reviewed:**
- A separate read-only `tcw:reviewer` agent. It loaded the stage text itself, ran the checks below and recommended `rejected`.
- Codex, read-only: its session header says `sandbox: read-only`. It answered six bounded questions about the share, the reader, the engine's input and the page.
- The orchestrator checked each finding in the code. The orchestrator wrote no code in this item.

**The code reviewed:**
- Round 4's code, with main merged in: a3760e30, then 6214249d.
- 6214249d fits one test from main to the new `--rate` option. The test stood in for `LocalCapture` without the `rate` keyword. The change is one line in `tests/test_settings_window_tools.py`.

## Checks run

**By the reviewer, on 6214249d:**
- The item's test files: 340 passed. The timing test among them, run alone: 1 passed. The item's new tests by name: 44 passed.
- `check-rules`: exit 0. `tcw validate`: 0 errors, 0 warnings, 0 unresolved.
- The criterion 17 grep printed nothing.

**By the orchestrator:**
- Full run on a3760e30 (`tools/test.py`): 1 failed, 8364 passed, 154 skipped; timing pass 20 passed, 2 skipped. The one failure is the test 6214249d fits.
- The share tests on 3afa616d: 226 passed. `check-rules` exit 0.
- Platform check: empty. Nothing under `leafpeek/platform/`, `pyproject.toml`, `package.json` or `web/library/package.json` changed.

## Criteria

1. **Met:** the POST waits until a reader takes the picture. `Share.held`, and `do_POST` answering with `X-Holds: taken`; tests `test_a_picture_s_post_waits_until_a_reader_takes_it` and `test_a_later_picture_taken_answers_an_earlier_post`.
2. **Met:** a take counts only for the picture actually given. Three tests on the order of take and POST.
3. **Met:** with nobody taking, a POST is answered after `UNTAKEN`.
4. **Met:** a watcher is given pictures and answers no POST; `browser_check` asks as a watcher.
5. **Met:** with two readers, the first given a picture answers its POST.
6. **Met:** stopping the share ends a held POST.
7. **Met:** the reader asks again only once the engine took its picture; closing the reader or stopping the engine ends the wait.
8. **Met:** no other `PushInput` user's test changed; `test_engine.py` and `test_host_process.py` only gained lines.
9. **Met:** the timings: `made_ms`, `upload_ms`, `held_ms` and `waited_ms`.
10. **Not met as written in one of five PC runs.**
    - In round 4's R2, "worker, hidden" sent 3.38 a second against the floor of 3.6.
    - That case had no untaken picture, no connect tried again, and a made + uploaded + held median of 96 ms. Every other run of that case gave 3.88 to 4.0.
    - The time went somewhere the check does not measure: waiting for Chrome's frames, or between a POST's answer and the next picture.
    - Five more PC runs have been asked for. If the dip recurs, the check must show where the time goes, and then it must be fixed or explained.
11. **Met on the PC:** `--reader-ms 400` gave 2.38 to 2.5; no reader gave 0.88 to 1.0; `?most=2` gave 2.0.
12. **Met at round 4's code.**
    - All five round-4 PC runs had untaken 0.0 in every case with a reader, and never two sends at once.
    - The connect stalls were four in five runs. Each was caught by the second try, which connected within 1 ms.
    - Earlier misses came before the connect fix, or with another game running (rounds 2 and 3).
13. **Met:** the made + uploaded + held median was 80.5 to 99.5 ms with the 150 ms reader (limit 300), and 439.5 to 447 ms with the 400 ms reader (limit 550).
14. **Met:** with an old share, or main's page, the pace stays at about 2 a second; without a reader the page keeps sending.
15. **Met:** without `MediaStreamTrackProcessor`, the page's own loop follows the same answers.
16. **Partly met.**
    - M1 and D9's decision are in the rounds in full. So are W4 and W5.
    - W1 and W2, and the PC reruns of rounds 2 to 4, are in the rounds only as summaries and selected record lines. The criterion asks for their printouts.
    - M4's task exists, and `leafpeek run --rate` works. Its printout waits on W6, which the spec says does not hold up review.
17. **Met:** the grep prints nothing, and the changed lines describe the code.
18. **Met in part.** The three capability records changed and validate, and `tools/browser-share` matches the code. But see finding 3.

**Not checkable here:** the owner's QA scenarios, and W6.

## Capabilities

**`tools/browser-share` (record and `description.md`): matches the code.** The pace, `?most=N`, one a second with nobody reading, the fastest reader setting the pace, the browser check only looking, and the measured rate are all as the code does them.

**`helpers/gain-messages` (line 55), and `docs/design.md:542`: do not match this item's measurement.** Both still say "on 11 recordings with about 20 messages, two pictures a second told as much as four". This item's M1 measured otherwise on 4-a-second recordings. On gains-2560, every picture told 930 EXP and one in two told 846. On gains-bright and gains-bright-2 the two told the same. The spec asked these records to say what the share was measured to tell. Read together, design 5.5 and section 19 now look contradictory.

## Findings and decisions

**Codex**, verdict line `NOT DONE 2`:
1. **No defect** in the hold, `taken` and `stop` under one Condition.
2. **Narrowed: a wording defect, kept in this change.**
   - `Connection`'s comment and docstring, and `latest`'s docstring, say the two tries never take longer than the limit given.
   - `socket.create_connection` gives each address of a name its own time-out. A name with several addresses, such as `localhost` (::1 and 127.0.0.1), can therefore take longer. Name lookup is also outside the limit.
   - The reader's default and documented addresses are IP literals: `127.0.0.1:8772`, `--share 192.168.x.y:8772`, and `docs/displays.md` says readers keep 127.0.0.1. Such an address resolves to one address, where the bound holds.
   - Before this change, one try had the same per-address limit, so behaviour is no worse. The new words claim too much, and must say the bound holds for one address.
3. **Accepted as existing before this change: a separate item.** `SharedInput.close()` then `open()` soon after can leave the old `_follow` thread running beside the new one. It reuses the same Event, and the old thread is never joined. `origin/main` has the same lifecycle. `wait_used` adds a second place the old thread can sit, but changes nothing in substance.
4. **No defect:** an engine that stops taking makes the reader wait at most `LOST` a picture, the page falls to about one a second, and nothing waits forever after `close`.
5. **No defect within each loop. Accepted as existing before this change: the same separate item as 3.** Stopping and sharing again at once, while a POST is still unanswered, can put two POSTs in flight: stopping does not abort the fetch. Main's page does the same.
6. **No defect:** `_follow` resets its number when `X-Share` changes, and each `Share` starts its own `taken` at 0.

**The reviewer**, verdict line `NOT DONE`:
1. **Criterion 10's one miss: accepted.** Wait for the five reruns. If the dip recurs, the check prints where the time goes, such as `frame_gap_ms` and the time from a POST's answer to the next arrival; then fix it or explain it.
2. **Criterion 16's printouts: accepted.** Each round's PC runs go into the item in full, as each run's printouts or a file beside the round linked from it. Where a printout was received only as a summary, the round says so.
3. **The "two a second told as much as four" sentence: accepted.** Change it in `helpers/gain-messages` (and the `plugins/progression-tracker` record if it says the same) and in `docs/design.md` 5.5, so they say what M1 measured.
4. **A test of `browser-app`'s minute line in development mode: accepted as a small addition.**

## What implement must do (round 5)

1. Correct the connect-limit wording in `leafpeek/tools/browser_share.py` (`CONNECT_FIRST`'s comment, `Connection`, `latest`): the bound holds for an address that is one IP address; a name with several addresses can take longer, as before this change.
2. Bring the gain-messages record (and progression-tracker if it says the same), and `docs/design.md` 5.5, into line with M1.
3. Add a test of `browser-app`'s once-a-minute timing line in development mode.
4. Put the PC printouts in full into the item, as criterion 16 asks, or say plainly where only a summary was received.
5. Criterion 10: record the five reruns. If "worker, hidden" falls below 3.6 again, make the check show where the time goes, then fix it or explain it.

## Separate item to file

- **What:** `SharedInput` restarted at once can run two reader threads, and the page stopped and shared again at once can have two POSTs in flight.
- **Status:** both existed before this change.
