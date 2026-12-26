# Implement, round 2

Branch `own-shop-drag`, worktree `.claude/worktrees/own-shop-drag`. Not merged into main. The new base, 32b28780, is merged into the branch.

It answers the two reviews of the spec that the team lead sent on 26 December 2026. No review or qa round has rejected anything.

## The findings

| Finding | What was done |
|---|---|
| **Blocking:** in a browser's pictures a pale box over a row's text ends the list | Mended in `player_shop._row`: a row that looks sold and has no text does not read. Tests with four colours of box, with and without an item, and with windows over several rows |
| How a row counts as sold was not written down | In the spec, with a test for rows for sale and sold rows under the hand |
| Only one rule for an empty slot was asked under the hand | Both are asked now. The test fails when only the second one is |
| What "such columns" means | In sight and of the row's colour in all 11 rows: spec and code comment |
| Goal 2 was too wide | Narrowed. The two false sales that stay are in the spec and the capability |
| The owner's own acts; past records | Non-goals in the spec; the capability says that old false sales stay |
| Criterion 7 must be able to fail | The item is held for two pictures and for eight. A dagger over 23 and an item over 100 record a sale on the old code |
| Another player's shop | One visit shows the count only under the item. It fails on the old code when that is the later visit |
| Criterion 8 | Two rows too many, on a last page of two rows, from its first picture on. It fails on the old code |
| Criterion 9 | Its cases are named and measured, below |
| A hand and a description together | Named as a limit in the spec and the capability |
| The inventory with its real line | Drawn so in `test_an_inventory_s_empty_slots_under_a_dragged_item_are_none_of_the_shop_s` |

## Corrected from round 1

**"Checks were safe already" was wrong.** One row too many ends no check. Two too many, below no more than two real rows, can end one, and did on the old code. The spec says so now.

## Time

Old code (177d8cf4) and new in turns, five times each. The middle of the five, in milliseconds. The shared lock for heavy runs was held; the computer was fairly quiet but not idle (load 8.4 at the start, 5.7 at the end).

| | Hand | Still | 12 rows below moving | List moving |
|---|---|---|---|---|
| The game's own | none | 5.9 to 5.3 | 5.7 to 5.3 | 6.0 to 5.3 |
| The game's own | closed | 5.7 to 5.7 | 5.6 to 5.7 | 5.6 to 5.6 |
| A browser's | none | 15.4 to 10.7 | 15.4 to 10.7 | 15.4 to 10.7 |
| A browser's | closed | 23.4 to 10.8 | 23.4 to 10.8 | 23.2 to 10.8 |

Criterion 9 holds. Why a browser's pictures take less was not looked into.

## Tests, on the final code

- All near tests (shops, Market Analyzer, pointer, inventory, learning, the reader in a browser): 6,299 passed, 35 skipped, none failed. The one that failed in round 1 passes with the new base. Its two timing tests were left out, as such a run does.
- The sweep at new places: 3,960 pictures, nothing read wrong, no list too long or too short.
- The twelve cuts give what round 1's table says.
- `leafpeek check-rules leafpeek/` exits 0, `tcw validate` has no errors.

## Not verified

- No real picture shows an item straight over a count of two digits.
- Nothing ran on Windows, and the full suite did not run.
- Pale boxes were tried in made-up pictures only.
