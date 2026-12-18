# Implement round 2

Text only, after the code review of round 1 (an adversarial reviewer on 96a6a84b, which already held the orchestrator's README
corrections: Chrome on Windows is supported, a few equipment stats are read there, and how to update). Each finding was checked in the
code and is right.

| Finding | Change |
|---|---|
| The Market Analyzer does not mark every row | Notes and README: only rows whose item it has a price for, never equipment |
| From about level 57 no EXP is counted | Notes and README say so |
| Automatic recordings have no size or limit given | Notes and README: more than 100 MB each, never deleted by themselves, and where they are. Worked out from 25 seconds at the 300 MB a minute in `docs/recordings.md` |
| What is saved was incomplete | Notes and README: pictures for shortened names and unread messages, and the Market Analyzer's names and titles |
| What `--network` shows was understated | Notes: the share gives whole pictures, with names and chat |
| Where plugins go, and that they must be trusted | Notes and README give the folder; the notes have the README's warning |
| No step pushed `main` before the tag | `CONTRIBUTING.md`, step 5 |

Also from its list of what can wait: how often item messages are missed on Windows, the Screen Recording permission in the notes,
and `py -m venv` on Windows.

Left for later: the notes' links point at `main`, so a later README may no longer match them.
