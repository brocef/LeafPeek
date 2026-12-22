---
verdict: accepted
judges: 5
---

# Review round 2

**Who reviewed:** a fresh, read-only `tcw:reviewer` agent, which did not write the code. It loaded the stage text itself, ran the checks below and recommended `accepted`, ending `DONE`. The orchestrator checked its findings and wrote this round. The orchestrator wrote no code in this item.

**The code reviewed:** round 5, commits fa9809cc and 848f6fa4. Then:
- 613eb253 took the PC's program lists out of `implement/round-5-pc-runs.md`.
- c62b20c7 added criterion 10's five extra PC runs.

Since the runs at 3afa616d, the product code changed only in comments and docstrings in `leafpeek/tools/browser_share.py` (`git diff --stat 3afa616d c62b20c7 -- leafpeek/tools tools`). So the PC runs stand for this code. `browser_share.html` is unchanged since round 3.

## Checks run

**By the reviewer, on c62b20c7:**
- The item's test files: 228 passed. The new minute-line test: 2 passed.
- `check-rules`: exit 0. `tcw validate`: 0 errors, 0 warnings, 0 unresolved.
- Criterion 17's grep printed nothing.

**By the orchestrator:**
- Full run on 613eb253 (`tools/test.py`): 8367 passed, 154 skipped. The timing pass gave 20 passed, 2 skipped, exit 0.
- c62b20c7 changed only the item's documents.
- Platform check: empty.

## Round 1's points

1. **Answered.** The connect limit's comments, the docstrings and design section 19 say the bound holds for one IP address, and they match `Connection.connect`.
2. **Answered.** `helpers/gain-messages`, `plugins/progression-tracker` and design 5.5 say what M1 measured. The reviewer checked each figure against round 1's printout. Section 5.5 now agrees with section 19.
3. **Answered.** `test_the_app_tells_its_timing_line_once_a_minute_only_in_development_mode` drives the real `browser_app._run` with a stand-in clock. It has no fixed sleep.
4. **Answered in the form round 1 allowed.** `implement/round-5-pc-runs.md` holds the runs as received. It says plainly that W1, W2, W1b and W1c came only as summaries, and which reruns came only in part.
5. **Answered.** Five more PC runs: "worker, hidden" at 3.88 a second in all five, untaken 0.0, and 33 of 33 each.

## Criteria

- **1 to 9: met.** Round 1's findings carry over: round 5 changed only comments in the product code, and the tests pass (228).
- **10: met.**
  - "Worker, hidden" ran at 3.6 a second or more in 12 of the 13 clean PC runs since round 3.
  - The one 3.38, in round 4's R2, lost no picture and had no stalled connection. It is still unexplained, and it did not recur in the five runs after it.
  - In front, shown again, and `MOST_PER_SECOND` 10 passed in every run.
- **11: met,** carried over: `--reader-ms 400` gave 2.38 to 2.5, no reader 0.88 to 1.0, and `?most=2` gave 2.0.
- **12: met.**
  - Untaken was 0.0 in every case with a reader, in all ten runs at 3afa616d.
  - The connect stalls were each caught by the second try.
- **13: met.** The made + uploaded + held median was 90 to 102 ms in the new runs, against 300.
- **14 and 15: met,** carried over; nothing they rest on changed.
- **16: met, with one gap accepted.**
  - M1, W4, W5 and D9's decision are in the rounds in full.
  - W1 and W2 are in only as summaries, since the printouts stayed on the PC. That is accepted for three reasons:
    - their figures were reported;
    - the cases that failed in them were rerun many times, cleanly, at later code;
    - the code they ran has since changed, so their printouts would describe no code that ships.
  - M4's task exists and `leafpeek run --rate` works. Its printout waits on W6, which the spec says does not hold up review.
- **17: met.** The grep prints nothing.
- **18: met.** The three capability records match the code and the measurements; `tcw validate` passes.

**Not checkable here:** the owner's QA scenarios, and W6.

## Capabilities

- **`tools/browser-share`:** unchanged this round, and round 1 found it matches the code.
- **`helpers/gain-messages` and `plugins/progression-tracker`:** now give M1's figures.
- **Taxonomy:** unchanged, as the spec says.

## Findings and decisions

1. **Fixed by the orchestrator in this round.** `implement/round-5-pc-runs.md` and `implement/round-5.md` still said nothing was left out, and that the notes held program names, after 613eb253. Both now say the program lists were left out.
2. **Fixed by the orchestrator in this round.** `round-5-pc-runs.md` said "3.88 to 4.0 in 12 of the 13". Round 3's rates were not received, only its passes. It now says "3.6 a second or more in 12 of the 13 (3.88 to 4.0 where the rate was received)".
3. **Recorded above.** Criterion 16's W1 and W2 gap, and criterion 10's unexplained single dip.
4. **For the owner, at qa:**
   - The other game was named in rounds 2 and 5. Settled 2026-12-22: it is not named any more.
   - The PC's program lists were taken out in 613eb253, but they remain in the branch's history in 848f6fa4, which is pushed to `origin/faster-share`. A squash merge keeps them out of main's history; a normal merge brings them in.
5. **The spec names `tests/test_inputs.py`, which does not exist.**
   - The `PushInput` tests are in `tests/test_engine.py` and `tests/test_browser_share.py`, and they pass.
   - A small error in the spec; noted here, not worth a new item.
6. **Already filed** as its own item on main (0b9859b7): `SharedInput` restarted at once, and two POSTs in flight. Both existed before this change.
