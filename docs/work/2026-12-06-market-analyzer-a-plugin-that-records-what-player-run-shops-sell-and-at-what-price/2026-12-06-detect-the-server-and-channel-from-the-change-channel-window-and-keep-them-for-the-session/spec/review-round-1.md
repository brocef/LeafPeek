---
verdict: accepted
judges: 1
---

# Review round 1 of the spec (25 December 2026)

The review's points as the orchestrator passed them on, each checked against the code before it was written in. The orchestrator read the corrected spec in full and accepts it.

| # | Finding | Checked | Changed |
|---|---|---|---|
| 5 | A ring on 27, a double click on 4, and the box over 4's ring: 27 is kept | Right. None of the ring's pixels lie under the box but at 3 to 6 and 11 to 14 | Sections 1 and 2, criterion 6 |
| 6 | After a refusal the candidate keeps its 1.25 seconds | Right | Section 2: the last picture decides the limit; criterion 6 |
| 7 | After a change of the game's size an old world stays | Right | Section 4, criterion 6 |
| 8 | Two worlds' prices, and pieces listed twice | Right: `store.py:587` and `:606` go through (seller, server) | Section 7, criteria 11 to 11c |
| 9 | "Always true" | Too much said | Section 5: it says what was chosen, and names its two assumptions |
| 11 | More pictures while the channel screen is shown | Possible: `set_rate` holds from the next picture on | Section 8a, criterion 13 |
| 12 | Other ways to change the channel | Not known from any recording | "Open questions" |

## Narrowed

- **5.** Channels 3 to 6 and 11 to 14 are now unknown whenever a picture catches the box.
- **8.** The three-shop minimum, `leave_out` and `page.py:154` need no key of their own. The rows are chosen by world once, where the store gives them, and a seller's name is one shop within a world. The kept prices do need the world.

## Decided here, for the orchestrator to look at

- While the player's world is unknown, prices are of the world of the newest visit that has one.
- Older visits without a world count for both markets until they are too old, or no value would be left on the first day.
- Changing the game's size in play loses the world until the next login.

## Tried again

The corrected rules on the three recordings: Windia 27, Windia 28, and no channel for the blurred one. With every second and every fourth picture, from each start: the right channel or none. Seven made-up runs also gave what the rules say.
