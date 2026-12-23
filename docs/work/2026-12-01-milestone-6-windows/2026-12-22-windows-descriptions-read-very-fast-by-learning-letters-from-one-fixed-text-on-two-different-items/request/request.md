# Windows descriptions: read "Very Fast", by learning letters from one fixed text on two different items

## What and why
On Windows the descriptions of the 12 "Very Fast" weapons, such as Bazlud and Sai, never read in full, because the small letters "V" and "y" of the Attack Speed line are not learned. A letter is learned only when two *different texts* show it. For these two there is only one text in the game: the Windows session went through the item data on 2026-12-22, and no weapon is "Very Slow".

| Number in the item data | Shown in the game | Weapons |
|---|---|---|
| 2 | not seen | 1 |
| 3 | Very Fast (seen on Bazlud, Sai) | 12 |
| 4 | Fast | 81 |
| 5 | not checked | 49 |
| 6 | Average | 44 |
| 7 | Slow | 34 |
| 8, the highest | Slow (seen on Ascetic Path and The Nine Dragons) | 10 |

## Product changes
The Attack Speed of "Very Fast" weapons reads on Windows, and so do their descriptions as a whole.

## The rule to change
The rule of two texts guards against a wrong label. For Attack Speed the label is one of five fixed texts. So a letter may be learned from one text when all of this is true:
- the lines come from at least two different items and show the same ink;
- the part that reads already ("Fast") leaves only one of the five texts;
- it holds for Attack Speed alone, and the learner says so in its output.

## Constraints
- Every other line keeps the rule of two texts.
- Nothing else that reads today may read differently: compare over the kept pictures and the browser's.
- The speed is not in `equipment.json`. Checking the label against the item data would be a second guard; not needed for this.
- `tasks/win-item-descriptions.yaml` no longer asks for a Very Slow weapon.

## References
- `tools/`' learner of bold and small letters, `leafpeek/builtin/templates/windows/`, `docs/compatibility.md` ("every Attack Speed but Very Fast")
- `2026-12-21-windows-descriptions-learn-the-bold-letters-z-y-q-j-and-q-which-no-two-committed-names-show-yet`, beside this one
