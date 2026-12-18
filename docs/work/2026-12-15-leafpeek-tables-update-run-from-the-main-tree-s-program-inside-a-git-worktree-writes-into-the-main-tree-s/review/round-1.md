---
verdict: accepted
judges: 2
decided-by: "orchestrator, on an independent reviewer's report and its own reading, 2026-12-18 (autonomous run)"
---
# Review round 1

Reviews implement rounds 1 and 2. A separate read-only agent that did not write the code reviewed 9fb895f7 and gave DONE, with four small
findings. Round 2 (4ec3153c) fixes them; the orchestrator read that change.

## Findings, all confirmed by the orchestrator and fixed

1. **A script's message said "it writes into" a copy** also with `--check` or `--out`, where it does not. It now says the script belongs to
   that copy and refuses with every option.
2. **The Windows line was not quoted for PowerShell.** Each word is now in single quotes, with quotes doubled. What Windows PowerShell 5.1
   gets wrong whatever the quoting is named in the docstring.
3. **On Windows the line emptied a PYTHONPATH the person had set.** The old value is put back, also after Ctrl+C.
4. **In a deleted folder the commands ended in a Python traceback.** They now say so in one line, with exit status 1.

## Acceptance criteria

- **1 to 5, 7:** met. The reviewer ran refusals between scratch copies from a copy's top, from `docs/` and `leafpeek/`, through a link and
  with other letter case, and compared checksums of both copies. With each check taken out, its tests failed. The printed line was run
  from each of those folders, with relative paths, spaces, quotes and `$HOME`.
- **6:** checked at QA, after the merge, as the criterion says.
- **8:** met. Full suite on 4ec3153c: 5,047 passed, 117 skipped, 1 failed. The failure was main's, fixed there, and passes here since. The
  full suite is run again before the merge. The capability record says what the code does.

## Not checked

The PowerShell line has been compared as text only. The Windows session is asked to run it after the merge.

## Autonomous decisions

- **`tools/cut_pointer_hand.py --out <another folder>`: refuse or allow?** Refuse, as the builder chose. One rule for every command is
  easier to keep, as for `--dry-run`, and the refusal prints a command that works. The orchestrator had first asked for it to be allowed.
- **Fix the four findings now, or file them?** Now: all belong to this change, and the code they touch is new here.
