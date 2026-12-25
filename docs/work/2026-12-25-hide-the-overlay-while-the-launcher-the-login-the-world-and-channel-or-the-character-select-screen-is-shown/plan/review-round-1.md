---
verdict: accepted
judges: 1
---

# Review round 1 of the plan (25 December 2026)

The review's points as the orchestrator passed them on, each checked against the code before it was written in. The orchestrator read the corrected plan in full and accepts it.

| # | Finding | Checked | Changed |
|---|---|---|---|
| 1 | `plan.md:36`: Show does nothing at the login for a player who hid the overlay | Right | Step 4: `not self._opened if before_play else self.hidden` |
| 2 | `_hide_all` was not named | Right | Step 4: it sets `_opened` before play, through the same method as Hide |
| 3 | `plan.md:58`: "No picture of the login is saved by itself" would be false | Right | Step 5: `Clips` and `Failures`; step 7: the sentence for `docs/privacy.md` is narrower |
| 4 | The flag belongs inside `Looked`; `bare` drops it while settling | Right | Steps 3 and 4 |
| 5 | The release note does not say where it does not work yet | Right | Step 7 |

## Found while checking

- `Clips.next` hands a picture on before the engine has read it, so nothing is known of the newest one yet. Step 5 asks about each picture at the start of the next call.
- Captures, collection tasks and `--record` go through the same class. They stay whole: `tasks/before-play-2560.yaml` needs these screens.
- `Clips._write` fails when a recording has no picture at all, which can happen now. Step 5 names it.
