---
verdict: rejected
judges: 3
decided-by: "orchestrator, on the adversarial reviewer's report, 2026-12-18 (autonomous run)"
---
# Review round 3

Reviews implement round 3 and the merge of main (`git diff main...b174b4ce`). The orchestrator ran the reviewer's sequences again on
this branch and on main, and got the same numbers.

## Criteria

- Criteria 1 to 13: met.
- Criterion 14 (documents): met as written, but design 7.2 gives a false reason (finding 2).
- Criterion 15 (checks): the builder's full suite passed, 4,946 passed and 0 failed. The reviewer ran the five named test files
  again (279 passed), check-rules (exit 0) and `tcw validate` (0 errors).
- Review round 2's two findings: answered, the first by the code, the second in the text as asked.
- The merge of main: nothing found broken.

## Findings to fix

1. **The count stops in a stint whose level was already read** (blocking, worse than main). `LevelAndExp.complete`
   (`leafpeek/builtin/status_bar.py`, its last line) gives an unexplained reading `level: None` even when the accepted level is
   known. Read twice, it is accepted, and every true reading after it is "need fell". Main gives nothing there, so the reading is
   ignored.

   Level 49 read three times from 100,000 / 20%, then unread; a misread of 300,000 / 20%; then true readings up to 120,200:

   | Sequence | This branch | Main |
   |---|---|---|
   | Two agreeing misreads | 300, stuck | 20,200 |
   | One misread, its picture sent again by the browser share | 200, stuck | 20,200 |
   | The same, the level read again from reading 100 | 10,400 | 20,200 |
   | The same, the name never read | 8,100 | 20,200 |

   Fix: while the accepted level is known, an unexplained reading with no level gives None. The reviewer tried this in memory. Each
   row then matches main, and a level-up while the game was hidden is counted as an estimate again, as on main. Counting with the
   level never read does not change.
2. **A false reason for accepting it.** Design 7.2, the spec's Risks and implement/round-3.md say nothing was counted before with the
   level unread. That holds only when the level was never read in the stint. The spec also says two agreeing misreads are needed; one
   is enough as the stint's first reading, and the count then stays at 0, as on main.
3. **The release note promises too much at levels 1 to 9.** It says level-ups are counted there. The capability's Gaps say they may
   not be.

## Noted, no code asked for

- With the name never read and the level unread, one EXP misread too low starts an identity check, and the status bar's values stand
  still for 30 seconds (0.25 on main). No EXP is lost. To be written in the spec's Risks.
- When a stint starts unread and the level then reads in exactly every fourth picture, EXP is never accepted. With the level readable
  at random, the longest wait was 2.5 seconds (9.75 on main). To be written in the spec's Risks.

## Autonomous decisions

- **Fix finding 1, or accept it as a risk?** Fix. Round 1's finding 4 put this same case in this change, because a stint whose level
  was read must not be worse than main. The fix goes back to main's rule there.
- **What round 1 and 2 decided about a level-up across a gap** (no amount rather than an estimate) is undone by the fix where the old
  level is known: main's estimate is kept. The spec, design and release note change to say so.
- **A repeated picture confirming a held value** is its own item, `2026-12-18-a-picture-sent-again-by-the-browser-share-never-confirms-a-held-value-...`.
  It does not replace the fix: two real misreads cause finding 1 too.
- Only one reviewer was asked this round. Codex reviews the fix.
