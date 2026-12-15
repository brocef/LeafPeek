# Spec: player shop rows decide a name's capital I's by the item table

Written in an autonomous run (2026-12-14). Line numbers are of `origin/main` at 08c23c7.

## Capability changes

`leafpeek.capabilities/reading/player-shops` changes: a row whose item name has a lowercase l at a word's start
("Blue One-lined T-Shirt"), or a word the capital-I rule cannot decide ("Return Scroll to El Nath", "Orange Hard-Rimmed
Gl..."), is read, where it is unread today. Its description and gaps say how a row's capital I's are decided. No taxonomy
change.

## Problem

The names font has no capital I: `gain_messages.font()` drops it, as it looks exactly like a lowercase l
(`leafpeek/builtin/gain_messages.py` 65-70). So every I in a row's name is read as l, and the reader puts I's back by a rule:
`with_capital_i` (73-86) turns an l starting a word into I, turns every l of an all-capitals word into I, and gives None for
a word of one capital followed only by l's ("El", "Gl"), which could be either.

A player shop row's name line goes through that rule in two places: uncovered, `_row_line` (`player_shop.py` 260) calls
`_line`, whose `_only` applies it (241); covered, `_complete` applies it (284). `_row` then looks the result up with
`items.shown_anywhere(name, icon)` (307), and a name the table does not have leaves the row None.

The rule is wrong for item names that have an l starting a word, and gives up on names with a word like "El". A sweep of every
item name the names font can draw (5,100 of the table's 5,139 in each font set), drawn as an uncovered row name line, whole
when it fits and otherwise shortened with "..." as the game does (the line's last ink column at most 153 for crossover, 150
for windows, the limits `tests/test_shop_covers.py` uses), finds three rows the rule leaves unread in both font sets:

| Shown | Rule gives | Why |
|---|---|---|
| Blue One-lined T-Shirt | Blue One-Iined T-Shirt | "lined" starts with l, made I |
| Return Scroll to El Nath | None | "El" could be "El" or "EI" |
| Orange Hard-Rimmed Gl... | None | "Gl" could be "Gl" or "GI" |

None of the 5,100 is read as another item today (each read row's name and item equal `shown_anywhere` of the drawn text).

Gain messages solved the same problem with `gain_messages.item_name` (92-108): it tries each l both ways, keeps the one reading
the item table has (`items.known`, which also matches a name shortened with "..." as a beginning, `items.py` 147-152), gives
None when the table has several, and falls back to `with_capital_i` when it has none.

The same rule is used for NPC shop rows (`leafpeek/builtin/shop.py` 93): there the name is kept even when the table lacks it
(166, `items.named` gives no ID), so "Blue One-lined T-Shirt" would be shown as "Blue One-Iined T-Shirt" with no ID, and "Return
Scroll to El Nath" (sold by NPCs) left unread. Assumption: not swept here (see Non-goals). Descriptions read item names in bold
letters that keep the capital I; `descriptions._plain` (122-124) reads labels and numbers, not item names. The gain messages
already use `item_name`. So within the repository, player shop rows and NPC shop rows are the readers of item names with this
defect.

## Goals

1. A player shop row's name has its capital I's decided by the item table, over every category, with the reading kept only
   when exactly one reading is in the table, whole or shortened.
2. The three rows above read in both font sets, with their item.
3. No row reads as another item, and no row read today becomes unread.
4. The title and seller keep today's rule.

## Non-goals

- NPC shops: filed as item 2026-12-14-npc-shop-rows-decide-a-name-s-capital-i-s-by-the-item-table-... (their name is kept even when the table lacks it, so the fallback differs, and their
  per-tab categories would be passed in; a separate change keeps this one small while other builders work near `shop.py`).
- The item table itself, and names the font cannot draw.
- Title and seller: not item names.

## Design

1. `gain_messages.item_name(text, category)` accepts `category=None`, meaning any category; `items.known(shown, None)`
   already supports that. Gain messages keep passing their category, so they are unchanged.
2. The player shop's row lines are first read as the font reads them, every capital I as l: `_complete` returns the font's
   text (no `with_capital_i`), and the uncovered case reads through `_only(..., as_read=True)`, which returns the font's text
   after the same checks. The structural rules (the "..." rule, the gap rule, a whole price, the outline-or-text column of
   the last-dot fix) look only at ink and the text's end, never at I or l, so they are unchanged. One difference: today a
   line whose text `with_capital_i` refused (an "El" word) at the column left of a cover fell through to the "take that
   column as text" try; now the first try (column left out, as an outline) is taken exactly as it is for every name without
   such a word, and the name is decided afterwards. So such a line is held to the same rules as any other line, and a
   decision of None leaves it None, with no second try.
3. `_row_line` then decides a name line with `item_name(text, None)`: the one reading in the table; None when several are;
   `with_capital_i`'s guess when none is. A price line is returned as read (it is "N for P mesos", no capital). `_row`
   is unchanged: `items.shown_anywhere(name, icon)` still names the item, including the tier icon for a shortened scroll name.
   A guess the table does not have still leaves the row None there.
4. `descriptions._row_text` reads an unread row's name line through `_row_line` (`descriptions.py` 393); it gets the same
   decided name, which `candidates` then looks up. No change there.
5. Cost: `item_name` tries 2^n readings for n l's; the most in any table name is 6 (64 lookups of a dictionary or a sorted
   list), and names with more than 8 fall back to the rule (`MOST_READINGS`).

## Acceptance criteria

1. In both font sets, a drawn player shop row (for sale, with an item picture whose count reads) of "Blue One-lined T-Shirt",
   "Return Scroll to El Nath" and "Orange Hard-Rimmed Gl..." each read through `player_shop._row` with that full name and the
   table's item: "Blue One-lined T-Shirt" (Equip), "Return Scroll to El Nath" (Use), "Orange Hard-Rimmed Glasses" (Equip).
   Each fails before the change (watch it red).
2. With `items.known` patched so the table has both "Blue lnky Hat" and "Blue Inky Hat", a drawn row line "Blue Inky Hat" reads None
   (`_row_line`), never one of them.
3. The sweep, as a test: in both font sets, every table name holding an l or an I that the names font can draw, drawn as an
   uncovered row name line (whole when it fits, else shortened as the game does), gives through `_row_line` and
   `items.shown_anywhere` either None or exactly `items.shown_anywhere` of the drawn text, and every line that `with_capital_i` then `shown_anywhere` read is still read. Names without l or I are not
   affected by this change (`item_name` on text without l is `with_capital_i`).
4. The one-time sweep of all 5,100 drawable names, whole and shortened at every length that fits the line (not only the
   game's), in both font sets, reports how many rows go from unread to read, that none goes from read to unread and that
   none reads as another item; its figures are written into the implement round.
5. Every existing test passes, among them the last-dot tests and sweeps (`tests/test_shop_covers.py`), the tier-icon tests
   (`tests/test_tier_icons.py`) and the title and seller tests (`tests/test_player_shop.py`), unchanged.
6. The capability record `reading/player-shops` says how a row name's capital I's are decided.

## Risks

- The table refresh about to land could add a name making some reading ambiguous; that only turns a row unread, never wrong.
  The tests name three items that are in OSMS's files today; if one is renamed the test names its line.
- A name the table has with both readings is unread forever. None exists today (criterion 3's sweep would show a loss).
- The sweep test costs time (about 10 seconds a font set for the 2,856 names holding l or I); it remembers `_text` answers as
  the existing sweeps do.
- "Never a wrong name" holds against a complete table. A name the game draws that the table lacks (a stale table) can now be
  read as any l/I spelling of it that is a table name, where before only `with_capital_i`'s one guess could match. Gain
  messages already take the same risk; the table is made complete from OSMS's files (docs/game-data.md) and a refresh is
  about to land.

## Spec review (adversarial-spec-reviewer, 2026-12-14)

- Accepted: criterion 2's test used "Vl Hat", which the rule refuses anyway, so it could not catch a lookup that fell back to
  the rule's guess when the table has both spellings. Now "Blue Inky Hat" / "Blue lnky Hat", which the rule would decide.
- Accepted: goal 3's "no row read today becomes unread" was guarded only by the scratch sweep. Criterion 3's test now also
  checks that every line the rule alone read is still read.
- Accepted: the stale-table risk above.
- Rejected: counting a spelling only when `shown_anywhere` resolves it, rather than when `items.known` has it. A spelling
  that is a beginning several names share could be the true text, naming one of those items; reading the other spelling's
  unique item then could be wrong. `known` is the safe count: such a row stays unread.
- Rejected: passing the row's icon in criterion 3's test. The decision happens before `_row` passes the icon to
  `shown_anywhere`, which this change does not touch; the reviewer's text simulation of all 7,144 shortened-scroll and tier
  pairs found nothing wrong or lost, and `tests/test_tier_icons.py` covers that path.
- Accepted: line numbers are of 08c23c7; the branch is rebased onto the newer `origin/main` (male and female items), which
  does not touch `player_shop`, `known` or `shown_anywhere`. Reworded the docstring of
  `test_a_title_or_row_name_with_capital_i_cannot_decide_stays_unread`.
