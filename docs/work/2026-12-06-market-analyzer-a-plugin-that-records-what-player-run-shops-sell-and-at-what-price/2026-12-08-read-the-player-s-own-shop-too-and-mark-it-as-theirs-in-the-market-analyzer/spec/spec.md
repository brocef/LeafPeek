# Spec: read the player's own shop too, and mark it as theirs in the Market Analyzer

Line numbers marked "before" are from commit d06b86b, the state this item started from.

## Capability changes

- Changed: `leafpeek.capabilities/reading/player-shops`. The reader finds the player's own shop as well as others' shops,
  and no longer loses the window while the "BUY ITEM" button is lit under the pointer.
- Changed: `leafpeek.capabilities/reading/status-bar`. The status bar also offers the character's name with every capital I
  written as a lowercase l (`character_name_folded`), read even when the name has either letter; `character_name` is
  unchanged (added in implement round 2, after review round 1).
- Changed: `leafpeek.capabilities/plugins/market-analyzer`. Each visit is marked as the player's own shop, another's, or
  not known; the page, the plugin's rows on the game and the Debugger show the own shop as "your shop" in another colour.
- Taxonomy: no change. "Player shop" and the Market Analyzer are already described by the records above.

## Problem

1. The reader finds the window by its coin and then requires part of the "BUY ITEM" button to match a template exactly
   for at least half its pixels, and more than the own shop's button template does (`_visiting`, before
   `leafpeek/builtin/player_shop.py:101-109`, called from `locate` at before line 120). The owner's in-game test on
   2026-12-08 showed two faults: the owner's own shop was read anyway (the request), and with the pointer resting on
   "BUY ITEM" the button lights up, fails the match, and the window was lost for about 3 seconds, which split one Market
   Analyzer visit in two. Measured: on `capture-20261208-132232` the coin is found once, at (300, 334), and the reader
   before this change returns `not_open`; on `m0-p2-1366-sharp-2026-12-03` (the owner's own shop) the coin is found at
   (532, 285) and the reader returns `not_open`.
2. The owner decided the own shop should be analysed ("which I don't think is a bad thing"), but should be told apart and
   shown with a visual cue. Nothing in the Market Analyzer knows which shop is the player's: a visit has seller, server,
   channel, map and title only (`Visit`, before `leafpeek/plugins/market_analyzer/visits.py:58-69`; the `visits` table,
   before `store.py:15-16`).
3. The character's name is already read: `character_name`, from the status bar (`leafpeek/builtin/status_bar.py:206-215`),
   and plugins receive every accepted value with whether it is visible (`leafpeek/host/host.py:100`,
   `leafpeek/engine/state.py:131-133`). The Market Analyzer reads values with `_known`, which takes a value only while it
   is visible (`leafpeek/plugins/market_analyzer/main.py:22-24`). `character_name` is not read at all for a name with a
   capital I or a lowercase l: the two letters have the same pixels, so the reader finds two texts and reports
   "ambiguous" (`status_bar.py:212-214`). The shop's seller is read with a font without the capital I, and
   `with_capital_i` (`gain_messages.py`) then guesses which l's are I's from where they stand in a word (found by review
   round 1).
4. Measured, without writing either name down: on `m0-p2-1366-sharp-2026-12-03` the seller read from the shop equals the
   `character_name` read from the same picture; on `capture-20261208-132232` and `-123008` they differ (other players'
   shops).

## Goals

1. The reader finds the window by its coin alone: exactly one coin found means the window is there. `_visiting`,
   `_buttons`, `BUY`, `MOST_COVERED` and the templates `player-shop-buy.png` and `own-shop-button.png` are removed.
2. A visit carries the character's name as last known during it, and its mark `own`: True when the seller equals that
   name, False when both are known and differ, None when either is not known. The two names are compared with a capital I
   and a lowercase l taken as the same letter (decided after review round 1), so names with either letter are marked too. The mark is worked out every time the
   visit is written, not only when it is created, because a visit reopened within `JOIN` seconds
   (`visits.py`, `Visits.see`) may get the name only later. A name once known in a visit is kept when the status bar is
   briefly not visible.
3. The `visits` table gains a column `own` (1, 0 or null). A database made before this change gets the column when the
   store opens it (`alter table visits add column own integer`), keeping all its rows; its old visits stay null (not
   known), since the character's name at their time was not kept. Opening it again does not try to add the column twice.
4. Listings the store returns, the page's data (`prices.stream`, and `listings` of `prices.item`) carry `own`
   (True, False or None).
5. The own shop's listings and sales still count in usual prices, averages, history and sales (request, Assumptions).
   `prices.usual(..., leave_out=seller)`, which keeps a shop's own rows out of the price they are judged against
   (`prices.py`, `_newest_by_shop` and `usual`), behaves as before, including for the own shop.
6. Visual cue, colour `#60c0ff` (light blue; the other colours in use are green `#40ff80`/`#00ff00`, red, orange and yellow):
   - Page (`web/index.html`): in "Newest listings" and in an item's "Current listings", a listing whose `own` is true shows
     its seller cell as "<seller> · your shop" in that colour. Everything players wrote is still put in with `textContent`.
   - The plugin's rows on the game (`Analyzer.rows`): while the open shop is the player's own, the last row reads
     "Your shop: N cheaper than usual" in that colour, in place of "<seller>'s shop: …" in green.
   - The Debugger's `player_shop` drawer: when the seller equals the character's name, the first row begins
     "your shop:" instead of "player shop:", and its readable rows and their outlines are in that colour.
   - The plugin's row and the Debugger agree while the status bar is hidden: both take the last name read (below).

## Non-goals

- Telling the own shop apart from the picture itself (for example the "OPEN STORE" button): the request chose the name.
- Leaving the own shop out of prices, or a setting to do so.
- Marking old visits in the owner's existing database after the fact.
- Hired merchants or other windows; NPC shops (`leafpeek/builtin/shop.py`).
- Browser pictures: the reader still returns `not_open` there (`from_browser()`, unchanged).
- The stale sentence "it waits for the player-shop reader, which is not built yet" in `README.md` and `docs/plugins.md`
  (left to whoever owns those documents; noted in the report).

## Design

- Reader: `PlayerShopWindow.locate` returns `PanelPlace(coin_x - 110, coin_y - 132)` when `_coin().places` finds exactly
  one coin, else `not_open`. The module's description says why the button check was dropped.
- Status bar (implement round 2): a reader of its own, `FoldedName` (`name_folded_text`, on the name's area), produces
  `character_name_folded`: the name read with the names' letters less the capital I, so every I is read as l and the
  reading is unique wherever the only doubt was I or l. It is a separate value, not a change to `character_name`, because
  `character_name` tells characters and sessions apart and must stay never guessed; a separate reader, because values of one
  reader are accepted together, and `character_name_folded` must be accepted while `character_name` is not read. It is
  declared with `announced=False`: plugins see it in their values, and it makes no events. Whenever `character_name` is
  read, `character_name_folded` is read and equal to it (a unique reading has neither letter). Names that differ only by I
  and l are taken for the same character by the plugins below.
- Market Analyzer: `own(seller, player)` in `visits.py` compares the seller with every capital I written as l against
  `player`, the folded name; `Visit.player` and the property `Visit.own`; `Visits.see` takes `character` in its context and
  sets `visit.player = context["character"] or visit.player` on every picture of the shop. `Analyzer.step` passes
  `character` from `character_name_folded` as last accepted, also while the status bar is hidden (`_player`).
- Which name, while the status bar is hidden (implement round 2): the last name read, in the plugin's row, its stored mark
  and the Debugger alike. The name changes only with the character, and the core forgets every value when it starts a new
  session, which a change of character does (`state.py`, `_replace` and `_start`), so the last name read is the current
  character's. Taking only the visible name would make the cue blink off whenever a window covers the status bar while the
  shop stays open, and would disagree with the stored mark, which keeps the name for the whole visit. `Store.write` writes `visit.own` on insert
  and on update. `Store.__init__`, after its `create table if not exists` script, adds any column of `ADDED` that
  `pragma table_info` does not list. The new column is last in `create table` too, so both kinds of database have the
  same column order.
- Overlay: `Analyzer.rows` works the mark out from the seller shown and the last name read, as above.
- Debugger: `player_shop(area, value, player=None)`; `items` passes the last `character_name_folded` read to it, and the
  drawer folds the seller the same way. The folded name's reader shares the name's area, so the Debugger does not outline
  or label that area a second time (`SAME_PLACE`).
- Store upgrade: between one program finding the `own` column missing and adding it, another program opening the same
  database may add it first; "duplicate column name" from `alter table` is then taken as done (review round 1).

## Acceptance criteria

1. `tests/test_player_shop.py`: the own-shop recording `m0-p2-1366-sharp-2026-12-03` is found and read: 6 rows, none
   unread, its seller equal to the `character_name` read from the same picture. `capture-20261208-132232` is found and
   read, 6 rows with a seller. The pointer-over-button test still passes. The other tests in the file are unchanged
   (including the expected None for `capture-20261208-123013`'s last row).
2. `grep -n "_visiting\|_buttons\|MOST_COVERED\|BUY" leafpeek/builtin/player_shop.py` and
   `grep -rn "player-shop-buy\|own-shop-button" leafpeek tests` print nothing, and the two template files no longer exist.
3. `tests/test_market_analyzer.py`: a visit to a shop whose seller is the character's name is stored with `own` 1, another
   shop's with 0, and one with no known character name with null; a visit first written without the name and reopened
   within `JOIN` seconds with the name is stored with 1, and keeps 1 when the name is not visible later in the visit. A
   seller with capital I's is marked 1 against the folded name with l's; a visit made while the status bar is hidden, its
   last name known, is marked 1 and the row says "Your shop".
4. The same file: `listings()`, `stream` and a searched item's `listings` carry `own`; the own shop's sales are recorded;
   the usual price counts the own shop's listings, and `leave_out` of the own seller leaves them out.
5. The same file: a database made with the old `visits` table opens, keeps its rows, reads `own` as None, gets new
   visits marked, and opens again without error. When another program adds the column between this one looking and adding
   it, the store still opens and the column is there once. The same upgrade run on a copy of the owner's real database (in the
   scratchpad, never the original) keeps the counts of visits, listings and sales and adds the column.
6. The same file: the plugin's last row reads "Your shop: 0 cheaper than usual" in `#60c0ff` for the own shop, and
   "<seller>'s shop: …" in green for another's or when the name is not known.
7. `tests/test_debugger.py`: the drawer's first row starts "your shop: " and all its rows and outlines are `#60c0ff` when
   the seller, with I's written as l, equals `character_name_folded`, visible or not; "player shop: " and green otherwise,
   or with no name. The folded name's area is not drawn a second time.
8. The page: run with a stubbed page, a stream listing with `own` true shows "<seller> · your shop" with class `own`;
   others show the seller alone; a seller containing `<b>` appears as text.
9. `.venv/bin/pytest -q`, `.venv/bin/leafpeek check-rules leafpeek/` and `tcw validate` pass, apart from failures that
   another item's in-progress font change causes (named in the implement round).
10. `tests/test_status_bar.py`: a name with a capital I or a lowercase l is still not read as `character_name`
   ("ambiguous"), and is read as `character_name_folded` with every I as l ("Ivy" as "lvy"); a name with neither letter is
   read the same as both values; a covered name gives neither.

## Risks

- Character names are assumed to be unique (not checked in this repository). With I and l taken as one letter, two
  characters whose names differ only by those letters are taken for the same one: another player's shop would then be
  marked as the player's own. The recording of the own shop shows the seller and both name values equal.
- `character_name_folded` is read by a second search of the same ink each picture; the name's area is small and the
  search stops after two texts, as `character_name`'s does.
- With the button check gone, any window with the same coin is taken for a player shop. The coin template is
  `player-shop.png`, cut from the shop window; no other window captured shows it, but that has not been checked against
  every window in the game. A wrong window would read as rows that do not parse (None), not as wrong prices.
- Old visits stay unmarked (null) in the owner's database.

## Sweep

The defect was a check that tried to tell the own shop apart by a button that lights under the pointer. Searched the
repository (`grep -rn "own shop\|own-shop\|BUY\b\|_visiting" leafpeek tests docs/design.md docs/plugins.md README.md`):
the reader was the only place. Other panels that require button pixels to match exactly were not swept for the lit-button
problem: that is a different defect, and none is reported.
