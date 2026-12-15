# Plan: player shop rows decide a name's capital I's by the item table

Each step leaves the full suite passing.

## Step 1: the failing tests

Create `tests/test_player_shop_capital_i.py`, using the drawing helpers of `tests/test_shop_covers.py` (`drawn`, `window_with`,
`slot_of`, `reading`, `FONT_SETS`, `INTERMEDIATE`):

- `test_a_name_the_capital_i_rule_gets_wrong_is_read` (criterion 1): for each font set and each of "Blue One-lined T-Shirt",
  "Return Scroll to El Nath", "Orange Hard-Rimmed Gl...", a row for sale with the Intermediate crop's picture (count 8) and
  "1 for 9,999 mesos", read through `player_shop._row`: the full name, the item's ID and category from
  `items.shown_anywhere` of the drawn text.
- `test_a_name_the_table_has_both_ways_stays_unread` (criterion 2): `items.known` patched to the two names "Vl Hat" and
  "Blue Inky Hat" and "Blue lnky Hat"; `_row_line` of a drawn "Blue Inky Hat" is None (the rule alone would read "Blue Inky Hat").
- `test_no_drawn_name_with_an_l_or_an_i_reads_as_another_item` (criterion 3): for each font set, every table name with "l"
  or "I" that `Font.load("names").can_draw`, shown as `test_shop_covers.shortened` gives it, drawn uncovered; `_row_line`
  then `shown_anywhere` is None or equals `shown_anywhere(shown)`, and is not None wherever `with_capital_i` then `shown_anywhere` read it; and the three names of criterion 1 are among those read.
  Uses the `cached_text` fixture's idea (remember `_text`).

Done when: the first test fails on `origin/main`'s reader (watched red, by restoring `origin/main`'s two code files from git, with the new ones copied aside and
running it), and the second passes there (they guard what must not change; the third also needs the code to show the
three names read, so it fails before too).

## Step 2: the code

- `leafpeek/builtin/gain_messages.py`: `item_name(text, category: str | None)`, docstring saying None is any category and
  that player shop rows use it.
- `leafpeek/builtin/player_shop.py`: `_only(..., as_read=False)` returns the font's text when `as_read`; `_complete` returns
  the font's text; `_row_line` becomes `_row_text` (the reading as the font has it) followed by `_decided` (a name through
  `item_name(text, None)`, a price as read). Update the module docstring's capital I sentence.

Done when: step 1's tests pass, and `tests/test_player_shop.py`, `tests/test_shop_covers.py`, `tests/test_tier_icons.py`,
`tests/test_gain_messages.py`, `tests/test_descriptions*.py` pass (criterion 5).

## Step 3: the one-time sweep (criterion 4)

Run the scratch script (in the session's scratchpad, not committed) over all drawable names, whole and shortened at every
length that fits, in both font sets, comparing `with_capital_i` then `shown_anywhere` (before) with `_row_line` then
`shown_anywhere` (after) and with `shown_anywhere` of the drawn text (truth). Done when its figures are in the implement round.

## Step 4: records and documents (Documentation Sync)

The agent guide (`CLAUDE.md`) declares no Documentation Sync entries and the project no `work.documentation`; its standing
rules fire:
- "keep `docs/design.md` up to date": add one sentence to the Player shop line (770) on how a row's capital I's are decided.
- Capabilities: `docs/capabilities/reading/player-shops/description.md` and `tcw-capability.yaml` (gaps): row names' capital
  I's are decided by the item table; title keeps the rule; seller as before.
- `tcw validate`, `leafpeek check-rules leafpeek/`, the full suite.

## Verification

Not checkable by the tests: a real shop row of these items in play (none is in the owner's captures; the QA plan's
scenario 1). The tests draw rows with the names font, as the existing sweeps do.
