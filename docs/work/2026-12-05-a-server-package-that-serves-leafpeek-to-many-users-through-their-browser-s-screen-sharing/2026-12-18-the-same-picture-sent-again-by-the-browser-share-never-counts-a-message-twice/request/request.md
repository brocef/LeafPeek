# Request

Found on 2026-12-18 in the code review of the share's picture rate. Older than that change.

While the game's window does not change, the share page sends the last picture again about once a second, so that readers do not take
the share for lost. It marks it `again` in `X-About`, but the reader does not use the mark: the engine reads the picture as a new one,
with a new time. The `gains` helper expects messages to fade with time. When they do not, it can take the same lines for new ones.

## What was measured

The helper was given the same lines eight more times (the orchestrator's script, main's code):

| Two equal lines at strengths | 1 s apart | 0.5 s apart |
|---|---|---|
| 0.9 and 0.7 | 10 messages told instead of 2 | 10 instead of 2 |
| 0.8 and 0.6 | 10 instead of 2 | 2 |
| 0.95 and 0.9 | 2 | 2 |

One line alone is told once. So mesos, items and EXP messages can be counted too high, for as long as the picture stands still.

When Chrome stops giving frames while messages show is not known: perhaps a minimised or hidden game, or a frozen one. The owner has
not reported a count that is too high.

## Wanted

- A picture sent again never counts anything, however often it comes.
- The share is still not taken for lost, and the values shown stay current as today.
- A new picture after it is read as usual.

## Product changes

- Fixed: the tracker can no longer count the same message again while the shared picture stands still.

## References

- leafpeek/tools/browser_share.html (`again`), leafpeek/tools/browser_share.py (`SharedInput`), leafpeek/engine/inputs.py (`PushInput`),
  leafpeek/helpers/gains.py (`_moved`).
