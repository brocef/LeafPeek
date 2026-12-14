# Spec: the Debugger keeps drawing what was read before when the mouse covers it

## Capability changes

- **Changed** `leafpeek.capabilities/tools/overlay` ("See on top of the game what is being read"). After the sentence about
  outlining each item, add: "A shop row or inventory slot that the mouse or a description covers keeps its outline and what
  was read in it, in violet and marked with how many seconds ago it was read, as long as the list it is in has surely not
  moved; a value of the status bar or the minimap that cannot be read now shows, in violet with its age, the last value
  LeafPeek accepted for it." Status, gaps and subjects do not change.
- **New vocabulary term** `leafpeek.taxonomy/game-state/remembered-part`, "Remembered part": "A part of a value, such as a
  row of a shop or a slot of the inventory, that cannot be read in the current picture (the mouse or a description covers
  it) and that a plugin still shows from the last picture it was read in, because everything else read in the same list
  shows that the list has not moved. It is always shown as remembered, with its age, never as read now." A sibling of
  `game-state/gap`.
- No other capability changes. The Market Analyzer's capability already says a covered row keeps its label while the list
  has surely not moved; it keeps that behaviour exactly (decision 2).

## Problem

The Debugger (`leafpeek/plugins/debugger/main.py`) draws each item value only from the newest reading:

- `items()` (lines 126-136) draws `inventory`, `shop` and `player_shop` when their area was read and the value was read
  less than `OLD` (2 s) ago. Each of those values is one whole value in the game state (`leafpeek/engine/state.py`), and a
  frame in which the mouse covers one row is a new, complete reading in which that row is `None` (the readers never guess:
  design 6.5). The game state accepts it at once (none of the three has an `is_unusual` rule), so the covered row is gone
  from the game state too. The Debugger then draws that row as `"unreadable or covered"` in red, with no outline
  (`shop()` line 61-62, `player_shop()` lines 84-85, `inventory()` line 51-53). When the pointer moves over a shop, rows
  lose and regain their outlines and names many times a second.
- `boxes()` (lines 139-162) draws, for each other read area, a red box and the reason when it was not read
  (`area.reason`), and nothing of the value, although the game state still holds the last accepted value (design 7.3:
  "Hidden or covered values keep their last accepted value"). When the area was read, the label is the game state's
  accepted value, drawn in green whether or not it was read in this picture (during an identity check nothing read is
  accepted, design 7.4, and the old value is drawn green as if it were current).

The Market Analyzer already solves the first problem for its own labels: `_unmoved` and `Memory`
(`leafpeek/plugins/market_analyzer/main.py` lines 71-109, 181-201) keep a covered row's label while the list has surely not
moved. The request asks that the two share one rule (its sibling item, "Market Analyzer: keep a covered row's deal label
while the scroll bar's thumb has not moved", changes that rule).

## Goals

1. A shop row or inventory slot that was read before and is covered now keeps its outline and its description in the
   Debugger, as long as the list it is in has surely not moved, by the Market Analyzer's rule, now shared.
2. A status-bar or minimap value whose area cannot be read now shows the game state's last accepted value.
3. Whatever is drawn from an earlier picture looks different from what was read now, and says how old it is. Nothing old
   is ever drawn as if it were read now; this includes the case found above, a label drawn in green during an identity
   check.

## Non-goals

- **Changing the game state** (`GameState`, the `value_changed` event, the plugin protocol's `State`). Decision 1.
- **Item descriptions and gain messages.** A description exists only while the pointer is on an item, and gain lines move
  up and fade by themselves; neither has a "covered" part to remember. They stay as they are.
- **A whole value whose panel cannot be found** (its coin covered, or the window closed): a reader cannot tell the two
  apart (`Reading.none("not_open")` in both cases), and a closed shop must not be drawn. Nothing is remembered then
  (decision 5).
- **Improving the rule itself.** The scroll bar's thumb rule is the sibling item's work; it will change the shared rule
  once, and the Debugger gets it too.
- **An unusual change waiting for confirmation** (design 7.2: an EXP fall, held for up to 3 observations): the label shows
  the accepted value, which is what the game state knows. Not changed here.
- **The Report menu** (Development plugin, at qa) saves readings, not the overlay's drawings; it is not affected.

## Design

### Decisions

1. **The per-part memory lives on the plugin's side, built on the game state's values; the game state is not changed.**
   The request says "from the game state". The Debugger takes every value from `state.values`, which is the game state's
   accepted values with `read_at` and `visible` (design 7.3); that stays its only source. But the game state cannot keep
   one row of a value: it does not know which parts of a value are "the same row" from one picture to the next, nor that a
   `None` row is covered rather than unreadable; and making it fill covered rows in would change what every program
   receives, including the Market Analyzer's visits, which count sales from rows actually read
   (`leafpeek/plugins/market_analyzer/visits.py`). A general "parts" rule in `ValueDefinition` and a new field in the plugin
   protocol's `State` would be a larger interface change, best decided when the interfaces are reviewed for 1.0 (design
   1.3) with more than one kind of list to go on. So: the game state stays as it is, and a shared helper module in the
   built-in plugins remembers the parts. Why not the core: it would change the meaning of values all programs see, for a
   drawing concern. (Decided by the planner, 2026-12-13.)
2. **One rule, shared with the Market Analyzer, moved to `leafpeek/plugins/covered.py`.** The module holds the rule
   exactly as the Market Analyzer has it now (`_matches` and `_unmoved`, lines 89-109): a covered place takes the entry
   remembered at the same place only when (a) everything that says where the list is (its "key", see below) is the same as
   when the memory was taken, (b) the list has the same number of places, (c) at least one place is read both now and in
   the memory, (d) every place read both now and in the memory is the same entry, and (e) at no other shift do the places
   read match the memory. The module is not part of the public plugin kit (`leafpeek.plugin`), since the interfaces are
   still unstable and this one has been used by two built-in plugins only; it may move there at the 1.0 review. The Market
   Analyzer's behaviour does not change: every one of its existing tests passes unchanged. When the sibling item changes the
   rule, it changes it in this one place.
3. **What "the same list" means for each value** (the key in rule (a)):
   - `player_shop`: its title, seller, `first_row_visible`, `last_row_visible` and `scroll_position`, as read now. The
     Market Analyzer keeps its own key (its seller as `_seller` gives it, the two scroll values and the position): the rule
     takes the key from the caller. A covered seller or title (`None`) differs from a read one, so while the mouse is on the
     seller's name nothing is remembered; that is stricter than the Market Analyzer, which knows the open visit's seller,
     and safe.
   - `shop` (NPC shop): its two lists are scrolled separately, so each has a memory of its own: the stock list with
     `buy_back` as key, the player's own list with `own_tab`.
   - `inventory`: its slots with `tab` as key. A slot counts as read when it is empty or named; a slot that is neither
     (`name` None, not empty) is not read. Two entries are the same when everything but `place` is the same.
   Entries are compared without their `place` (the readers' own equality leaves it out too).
4. **No time limit beyond the rule; the age is always shown.** A remembered part is shown for as long as the rule holds,
   because the rule is the evidence that the list has not moved. Its age is shown with it, so a count that changed under
   the pointer (a potion used while the pointer is on its slot) is shown as what it was N seconds ago, not as now. A fixed
   limit would hide exactly the long pointer rests the owner asked about.
5. **A memory is dropped whenever its value is not drawn.** When the value is missing, older than `OLD`, its area has a
   reason, or its setting is off, the Debugger forgets that value's memory (as the Market Analyzer drops its memory
   whenever it draws no labels). So a shop that closes and another that opens never share a memory, even when the key and
   rows happen to match, and a setting turned on again starts from nothing.
6. **How a remembered part looks.** It is drawn in violet, `#e080ff`, a colour the Debugger uses for nothing else: not green
   (read now), red (not read), blue `#60c0ff` (the player's own shop), the host's default yellow for rows `#ffe060`, nor
   white (the Market Analyzer's label backing). Its outline is in violet at the remembered place (places are relative to
   the panel's window, so a window moved meanwhile is followed), with its number. Its panel row is the usual text followed by
   `, from N s ago` (whole seconds, `state.time` minus the time it was read), in violet. The player's own shop's remembered
   rows are violet too; the header row still says "your shop".
7. **A read area's label from the game state.** In `boxes()`, for an area with a label (`LABELS`):
   - not read now (`area.reason`), and the game state has every value the label needs: the box stays red (nothing was read
     there now); the text above it is violet and reads `{label}, {N} s ago ({reason})`, so the reason is still given.
     Without the values, it is as now: the reason in red.
   - read now, but one of the label's values is not visible (`Value.visible` False, which happens during an identity check
     for every value): the box stays green, and the label is violet with `, {N} s ago`.
   - read now and visible: as now, green.
   N is `state.time` minus the oldest `read_at` among the label's values. `LABELS` gains, for each label, the names of the
   values it uses, so this can be told without guessing.
8. **An item value that is not visible is wholly remembered.** In `items()`, a value drawn while `visible` is False (within
   `OLD`, during an identity check) has its header row and every entry drawn in violet with its age; its memory is not
   changed by it.
9. **No new setting.** The violet colour and the age already tell what was read now from what is remembered, so someone
   debugging a reader can still see exactly what this picture gave. Each kind's existing setting hides its remembered
   parts with the rest.
10. **The memory is kept in the plugin's process, one per value, in a `Remembered` object** that `draw` passes to `items()`.
    `items()` and the per-kind functions take it as an argument (default: none, which remembers nothing), so their tests
    stay plain functions, and the tests' shared fixture can start each test with an empty memory.

### What the overlay draws

| Case | Today | After |
|---|---|---|
| Player-shop row read now | green outline, number, green panel row | the same |
| Row covered now, read before, list unmoved | red panel row "unreadable or covered", no outline | violet outline and number at the remembered place; violet panel row with the remembered text and ", from N s ago" |
| Row covered now, list may have moved (key changed, a read row differs, another shift matches, no row read both times) | as above | as today |
| Row never read | red, no outline | as today |
| NPC-shop row (each list) | same as player shop | same as player shop |
| Inventory slot covered, read before, slots unmoved | red panel row "unknown or covered", red outline | violet outline and panel row ", from N s ago" |
| HP text covered, HP accepted earlier | red box, red "covered" | red box, violet "13/20, 4 s ago (covered)" |
| Status-bar value read, identity check under way | green label of the old accepted value | violet label with its age |
| Shop drawn during an identity check (within `OLD`) | green | violet, with its age |

### Platforms

The change is in the Debugger plugin and a module beside it, plain Python with no platform code: no capture, overlay window
or file is touched. Windows behaves as the Mac does. On Windows the capture leaves the system's mouse pointer out (design
5.3a), but the game draws its own hand pointer and its descriptions into the picture, which is what covers rows there (the
owner saw the flicker on Windows); the rule does not depend on how the cover got there. The violet text and boxes are drawn
by each overlay as any colour is (GDI on Windows, design 5.3a). The tests are plain and run on both (`.venv\Scripts\pytest`
on Windows).

### Game rules

Nothing here reads or sends anything to the game: the Debugger draws only from what the core already read (design 2).

## Acceptance criteria

1. `leafpeek/plugins/covered.py` holds the rule (conditions (a) to (e) of decision 2), taking the key and a function that
   compares two entries from the caller. The Market Analyzer uses it and has no copy of its own; every existing test in
   `tests/test_market_deals.py` and `tests/test_market_analyzer.py` passes unchanged.
2. Player shop: a shop of six rows read, then the same shop with row 3 `None` and the same key: row 3 is drawn with a
   violet outline at its remembered place, its number, and a violet panel row with its remembered text and
   `, from N s ago`; every other row is drawn as before.
3. Player shop: in each of these cases the covered row is drawn as today (red row, no outline): another row differs; the
   title, seller, `first_row_visible`, `last_row_visible` or `scroll_position` differs; one place fewer; the rows read also
   match at another shift; no row is read both times.
4. A remembered part stays remembered over several pictures (the pointer resting on it), with its age growing from the time
   it was read, not the time of the last picture; and when the pointer moves from row 3 to row 4, row 3 is read again
   (green) and row 4 is remembered.
5. NPC shop: the stock list and the player's own list are remembered separately, each with its key; a covered row in one
   is remembered while the other list changes.
6. Inventory: a covered slot whose slots and tab are otherwise unchanged is drawn violet with its remembered name and
   count; a slot that was never named stays red; a changed tab remembers nothing.
7. A memory is dropped when its value is not drawn (missing, older than `OLD`, its area with a reason, or its setting off):
   the same shop shown again afterwards with a covered row draws that row as today.
8. A read area whose reason is set, with every value of its label accepted, shows a violet `{label}, N s ago ({reason})`
   in its red box; without the values, the red reason as today.
9. A read area read now whose label uses a value with `visible` False draws its label in violet with its age.
10. An item value drawn with `visible` False draws its header and entries in violet with the age.
11. Nothing remembered is ever drawn in green, red or blue, and every remembered entry's panel row or text carries its age:
    a test goes over every case above and checks both.
12. With nothing covered, the Debugger's drawing is exactly as before (the stored drawing `ALL_ON` in `tests/test_debugger.py`
    is unchanged).
13. The vocabulary term and the capability text are recorded; design 12.8 (or 6.5's Debugger line) says what the Debugger
    remembers and why the game state does not; `docs/plugins.md`'s Debugger line mentions the violet remembered parts.
14. `.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/` and `tcw validate` pass.

## Risks

- **A stale value drawn as fresh.** The main risk, and the reason for decisions 6 to 8: every remembered part is violet and
  carries its age, and the rule withholds whenever the list may have moved. Criterion 11 is the check that covers every
  path.
- **The rule can be wrong.** Its known weakness (the Market Analyzer's criterion 7: a page further on that repeats the rows
  place for place, with the thumb not shown to move) can show a row of the previous page as remembered. It is drawn
  violet with its age, so it is not passed off as read, and the sibling item makes the rule stricter for every user at
  once.
- **A count changing under the pointer** (a potion used from a covered slot) is shown as its old count, marked with its
  age (decision 4).
- **Moving the rule could change the Market Analyzer.** Guarded by criterion 1: its tests pass unchanged, and the move is
  its own step in the plan, before the Debugger uses the module.
- **Memory shared between tests.** The module-level memory would carry from one test to the next; the tests' fixture empties
  it (decision 10).
- **Performance.** The rule compares at most n × 2n entries per list per drawing (n is 6 for shops, 30 for the inventory):
  about 1,800 comparisons at most, several times a second, which is negligible.
