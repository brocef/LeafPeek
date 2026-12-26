# Implement round 2 (25 December 2026)

Branch `covered-rows`, in the worktree `.claude/worktrees/agent-a0e36a0d5e969a3f8`, with main (a885dc15) merged in. It answers `review/round-1.md`.

## Done

1. **The dialog.** The value of a player's shop has a new list, `price_end_covered`: True for a row that was read though something certainly lies over the end of its price. `_under_dialog` counts the True of both lists.
2. **Texts:** `docs/design.md` (6.5, 12.5 and the review history), `docs/plugins.md`, the capability `reading/player-shops`, the release note, and this item's spec and plan.
3. **The limit** of a cover with text of its own stands in the design and the spec.

**Why a list of its own.** `covered` speaks only of rows that did not read, and `docs/plugins.md` promises None for every row that was read. A plugin may take True there for "not read". A new list changes nothing that a plugin author knows.

## Stored pictures

Main, round 1 and this round read all 2,375 stored pictures with a player's shop: 495 from Chrome and 1,880 from the Mac. Six of the Mac's were read with both letter sets, so there are 2,381 readings.

| | Main | Round 1 | Now |
|---|---|---|---|
| Readings in which the dialog is known, Chrome | 53 | 48 | 53 |
| The same, Mac | 2 | 2 | 2 |
| Readings that differ from main | | 5, those of the review | 0 |

Who uses `covered`, compared with main:

| User | Result |
|---|---|
| The value itself, for each row that stays unread | The same for all 1,729. Round 1 had changed one from "perhaps" to "covered"; that is undone |
| The Market Analyzer's dialog | The same in all |
| The Debugger's reason for an unread row | The same, but it now says of a covered row whose name is unread that its price was read, which is true |
| Remembered shops, checks, what is said of the item under the mouse, the web | They do not use `covered`, but ask only whether a row reads |
| `tools/measure_browser_player_shops.py` | Writes `covered` as before |

Every row that read before reads the same. 258 rows are new, as in round 1. All but one of them have True in the new list. That one shows its whole price, and only the outline of the scroll bar's red arrow lies beyond it.

## Found on the way

- **A cover right against the last "s"** hides nothing, but round 1 read the price as "meso" there. So 22 rows that read before were first said to have a covered end. `_row_text` now takes the whole line where that column completes it, with a test.
- **What stays:** a row whose whole price stands left of the dialog (below 10,000) does not count, as before this item. With two or more of them labels can lie on the dialog.

## Made-up prices

885 prices with both letter sets, 178,196 lines with a cover near "mesos" and the cover's own ink beside it: 132,176 read, none wrong.

## Tests

- New: the dialog over rows that read, in made-up pictures (exact and as a browser sends them) and in the Market Analyzer; the new list for a covered end, a whole price, an unread row, and a cover that touches the "s". Those that ask for something new failed before the change.
- The near files, 4 workers: 6,003 passed, 36 skipped. A first run had one failure: the list of what a report may hold did not name the new field yet. It is a yes or no for each row and holds nobody's words.
- `check-rules`: no forbidden names. `tcw validate`: no errors, and one warning until the review round has its verdict.

## Not verified

- The full suite, and Windows.
- One test of the reader in a browser was skipped, as the web library is not built in this worktree.
- The running game. For QA: in your own shop, start to sell an item so that the "To sell" dialog lies over rows with short names. No label may lie on it.
- The older QA comment on this item no longer holds, and the one after it says so. The CLI cannot remove a comment.
