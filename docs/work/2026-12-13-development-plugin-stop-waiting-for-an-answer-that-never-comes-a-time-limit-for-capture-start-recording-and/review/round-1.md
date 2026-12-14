---
verdict: rejected
judges: 1
---

# Review round 1: a time limit for the Development plugin's waiting states

**Who reviewed:** read-only reviewers who did not write the code. The change reviewed: implement round 1, commit 290ec5d, on
top of the leftovers item's 39ad723
(leafpeek.work/2026-12-13-task-folders-and-discard-last-small-leftovers-from-the-code-review), which touches the same files.

- **The adversarial code reviewer: ACCEPT**, with gaps in the tests and one wording fix (below).
- **Codex: REJECT** for this item (ACCEPT for the leftovers item), on one defect, which the orchestrator checked against the
  code and accepted, and two limits, accepted with no code change (below).

The verdict is therefore rejected; the fixes are implement round 2.

## Codex's defect: a late `saved` of a recording given up on ends the next recording's wait

`Clips._finish` (leafpeek/frames/clips.py) clears the recording's queue as soon as the recording ends, while its writer thread
is still writing the pictures, so a second recording of the same task can start while the first one is being saved. If the
panel had given up on the first one, its late `saved` reached `Panel.answered`, whose branch `elif kind == "record" and task ==
self.recording` ended the second one's wait and took away its Stop Recording button. The host's `record` answers carry the
result's `name` (`TaskCollector.ask`, `tell`). Accepted. To be fixed in implement round 2: the panel keeps the recording's name
from its `started`; after that, only a `saved`, `failed` or `refused` with that name ends the wait; before `started`, only a
`refused` for the task. With a test that fails on the old condition. Spec decision 2 also said the host refuses a second
recording "while one is saved", which is true only until `Clips._finish`: to be corrected, with decision 3, criterion 9 and
the risk about a recording still being saved.

## Codex's limits, accepted with no change

- Capture answers cannot be matched to their own request without a request id: when a later capture of a task is answered
  before an earlier one, the oldest waiting time is removed, so the deadline left is the later capture's. Discard Last can
  then come back early; the host still refuses a discard of a result being written.
- An earlier run's report answer can close the current run's menu while it is saving its own report; the later answer is
  still shown.

Both are recorded in spec decision 3.

## The adversarial code reviewer's findings (applied in implement round 2's commit)

- **A test that `started` checks the task and sets the start only once** (`Panel.answered`): recording `a`, `started` for
  `a` at 1, then for `b` at 5 and for `a` again at 6; `since` stays 1 and `recording_until` is unchanged.
- **A test that two captures of one task are given up one at a time** (`Panel.tick`): captures at 0 and 20; at 30 Discard
  Last is still hidden and `capturing == {"a": [20.0]}`; at 50 it is offered.
- **Wording in docs/recordings.md** ("Collection tasks"): "the same task and result" becomes "the same task (and, for a
  recording or discard, the same result)", since a capture answer is matched by its task alone.

## Autonomous decisions

- The verdict: rejected, because Codex's defect is a real one in this item's code (a Stop Recording button lost while a
  recording runs). The two limits are accepted as they are: fixing them needs a request id in the protocol, which spec
  decision 3 left out.
