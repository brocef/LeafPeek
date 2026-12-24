# Implement, round 1

Branch `away-pause-build`, from `cards-next` (aba666ec).

- **`leafpeek/helpers/presence.py`:** the signs, the two minutes, and the doubt after a gap. It gives each silence that a sign ends.
- **`leafpeek/helpers/stretches.py`:** time that does not count, each second once. `RateTracker(left_out=…)` rests on it.
- **The tracker:** each session has one such list, with pauses by hand, the time without the game and the time without the player. Its length is all the time since the start less the list. This differs from the spec's first text and is written there now.
- **What the player sees:** `session waits`, the line below it, the same on the Overview's card; the settings `pause_when_away` and `away_after_minutes`; one line in the log for each silence over 30 seconds.
- **`tools/measure_silences.py`** uses `Presence` itself.

## Found while building

- **A sign in the very picture that ends the two minutes** gave another length when its state came before its event. Now both orders say that the player was there.
- **A setting whose description has more than 200 letters is left out,** with a warning in the log only. The first text was longer; a test of the settings found it.

## Criteria

| Criterion | How |
| --- | --- |
| 1 | By hand: 18 short recordings of this Windows computer, 9 to 51 seconds, nobody taken to be away with 60 seconds; the longest silence was 21 s with every sign. **These are too short to test the 60 seconds.** The Mac's three long ones hold the criterion, see below. The longer stored sets of the spec were measured with the older tool only |
| 2, 3, 6, 8 to 10, 13 | `tests/test_progression_away.py` |
| 4, 5 | `tests/test_presence.py`, and the tracker's |
| 7 | `test_against_a_plain_count_of_each_second`: 40 random sessions in the suite, 600 once by hand; length, rate and state |
| 11 | `leafpeek check-rules`: no forbidden names |
| 12 | `test_what_the_player_sees`, `test_the_card_tells_it_at_once`; the card's new state is in `tests/data/overview-cards.json`, which the browser test measures |

## Criterion 1, on the Mac

Measured by the Mac session with `tools/measure_silences.py --away 60` of 6985a60a. No test can hold it, since the recordings stay there.

| Recording | Longest without a sign | Away at 60 s | With the status bar and the messages alone |
| --- | --- | --- | --- |
| grinding, 211 s | 3.5 s | 0 s | 3.5 s, away 0 s |
| looking through windows, 304 s | 27.8 s | 0 s | 304.2 s, away 244 s |
| standing, while display settings were tried, 370 s | 152.0 s | 183 s | 369.8 s, away 310 s |

While grinding nobody is taken to be away, also with the Market Analyzer off. The other two are the known cases of the spec.

## Not done

- **A real absence** was never tried: `tasks/win-player-away.yaml` waits for the owner.
- In an NPC's shop only opening, closing and the item under the pointer are signs. Scrolling its list is none.
