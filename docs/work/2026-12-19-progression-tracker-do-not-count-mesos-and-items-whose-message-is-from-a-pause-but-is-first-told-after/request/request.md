# Progression Tracker: do not count mesos and items whose message is from a pause but is first told after Resume

Mesos and items are counted at the time their message is first told. So a message that appeared while the session was paused, and is told only after
Start or Resume, is counted, although it was not gained in the session. Messages fade within seconds, so this concerns only the last few seconds before the click.

## Two cases that show it

Made-up messages through the real gains helper and the tracker:

1. The messages were covered until Resume. Then one of 53 mesos was read, already partly faded: 53 mesos are counted.
2. An item's name, partly faded, was read once before Resume and a second time after it, which is when it is believed: 1 item is counted.

## To find out

- A message's strength says about how old it is (`leafpeek/helpers/gains.py`: `USUAL`, `FASTEST`, `_moved`). Is that exact enough to tell a message from before the
  click from one after it?
- If so, whether the events `mesos_gained` and `item_gained` should say when the message appeared. That changes what plugins get, so it needs care.
- If not, whether the fault is worth a rule at all, or is better written down as a limit.

## Origin

Found on 2026-12-19 by the work on `2026-12-19-progression-tracker-do-not-count-exp-gained-while-the-session-was-paused-when-the-exp-was-read-but-not`, implement round 1,
which corrected the same kind of fault for EXP.
