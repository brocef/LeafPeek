# Implement round 1

Branch `pause-messages`, worktree `.claude/worktrees/pause-messages`, on top of `exp-need`.

## What was done

1. **`docs/capabilities/plugins/progression-tracker/tcw-capability.yaml`**: one sentence at the end of `Gaps` about gains from just before
   Start or Resume.
2. **`docs/design.md` 8.4**: one paragraph on what an event's time means, how late a message can be told, what the tracker can count wrongly,
   the same limit at Pause and End, and why there is no rule.
3. **The spec** now states the decision. The rule for items that was not built stays there with its numbers.

No code, event, command or setting changed.

## Checks

- `tcw validate`: 0 errors, 0 warnings.
- `git diff --stat exp-need -- leafpeek` prints nothing.
- **No test was run.** No test reads the capability records or the text of the design document; `tests/test_web_library.py` only names the
  document in a comment.

## What the spec or plan got wrong

- The spec's first version proposed the limit without its counterpart at Pause and End in the design text. It is there now.
- The plan and the steps it names held.

## Records

`plugins/progression-tracker` changed, as `capabilities.yaml` declares. No taxonomy term changed.

## Autonomous decisions

- **The limit was chosen over the field `first_read`** (by the orchestrator). The field would stay in every plugin's `item_gained` event, for
  one extra item in about 50 clicks of dense play. Covered messages would not be helped.
- **Items read once before Pause or End and again after it** get no item of their own. The design text names them as the same limit the other
  way round.
- **No release note**, since nothing changes for a player.

## Left for the orchestrator

- The QA plan at the end of the spec is not posted yet.
