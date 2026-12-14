# Spec: the Debugger keeps drawing what was read before when the mouse covers it

Revised on 2026-12-13 after two reviews of the first version (comment of that date): the coordinator's adversarial spec
review (NOT DONE) and the Windows session's review, which applied the first version's rule to the owner's real Windows
pictures and found that it kept **no** covered row or slot in any of them, so the flicker would have stayed. The rule
changes in three ways (decisions 2 to 4: shifts that compare nothing, key fields that are unknown, entries read in part),
the shared module moves to `leafpeek.helpers` (decision 5), "held" is renamed "remembered" throughout, and tests on the
owner's real pictures are added.

## Where this comes from: the plugin's memory, not the game state

The request asks for the overlay to draw "from the game state". This spec does **not** do that for shop rows and inventory
slots, and says so plainly here, in the decisions and in the QA plan: the rows and slots the Debugger keeps drawing come
from **a memory kept by the plugin itself**, of the earlier pictures it was given. The game state keeps whole values only:
`player_shop`, `shop` and `inventory` are each one value, and a picture with one covered row is a new, complete reading
of the whole value, which the game state accepts at once, so the covered row is gone from the game state too. Why the
memory is not added to the game state is decision 1. The status bar's and the minimap's labels (decision 10) do come from
the game state, which keeps their last accepted value (design 7.3).

## Capability changes

- **Changed** `leafpeek.capabilities/tools/overlay` ("See on top of the game what is being read"). After the sentence about
  outlining each item, add: "A shop row or inventory slot that the mouse or a description covers keeps its outline and what
  was read in it, remembered by the Debugger from earlier pictures, in violet and marked with how many seconds ago it was
  read, as long as everything else read shows that its list has not moved; a count the pointer hides is shown the same way.
  A value of the status bar or the minimap that cannot be read now shows, in violet with its age, the last value LeafPeek
  accepted for it." Status, gaps and subjects do not change.
- `leafpeek.capabilities/plugins/market-analyzer` does not change: its description says nothing about covered rows,
  so the rule's change ("What changes for the Market Analyzer" below) leaves its wording true.
- **New vocabulary term** `leafpeek.taxonomy/overlay/remembered-part`, "Remembered part": "A part of a value, such as a row
  of a shop or a slot of the inventory, or a field of one such as a count, that cannot be read in the current picture (the
  mouse or a description covers it) and that a plugin still shows from its own memory of an earlier picture, because
  everything else read in the same list shows that the list has not moved. It is always shown as remembered, with its age,
  never as read now. It is the plugin's memory, not the game state's: the game state keeps whole values only." Under
  `overlay`, not `game-state`, since it is about what plugins draw.

## Problem

The Debugger (`leafpeek/plugins/debugger/main.py`) draws each item value only from the newest reading:

- `items()` (lines 126-136) draws `inventory`, `shop` and `player_shop` when their area was read and the value was read
  less than `OLD` (2 s) ago. In a picture where the mouse covers a row, the readers give that row as `None` (they never
  guess, design 6.5), and the Debugger draws it in red as "unreadable or covered", with no outline (`shop()` lines 61-62,
  `player_shop()` lines 84-85). A slot the mouse covers is red too (`inventory()` lines 51-53). A slot or NPC-shop row whose
  count the pointer hides is read with its name and `count` None (`inventory._slot`, `shop._rows` line 168) and drawn green
  without a count, as if it had none. When the pointer moves over a shop, rows lose and regain their outlines and names many
  times a second.
- `boxes()` (lines 139-162) draws, for each other read area not read now, a red box and the reason, and nothing of the
  value, although the game state still holds its last accepted value (design 7.3). When the area was read, the label is the
  game state's accepted value in green whether or not it is current: during an identity check (design 7.4) nothing read is
  accepted, and the old value is drawn green as if it had just been read.

The Market Analyzer has a rule for its own labels (`_unmoved` and `_matches`, `leafpeek/plugins/market_analyzer/main.py`
lines 89-109): a covered row keeps its label while the list has surely not moved. Applied to the owner's Windows pictures,
that rule keeps nothing, for three reasons the Windows review measured:

1. **A shift that compares nothing counts as a match** (`_matches`, lines 91-94). At shift n-1 only `picture[0]` is compared
   with `memory[n-1]`; when that place is covered, no pair is compared and the shift "matches", so condition (e) refuses.
   Covering the first or the last place, or rows running to the list's end, is therefore always refused, and short lists
   are never kept. Windows report 184541 (row 6 covered) and task captures 7, 9 and 10 were all refused for this alone.
2. **The key changes when a part of it cannot be read.** In almost every covered Windows shop picture the scroll bar is
   unread (`first_row_visible`, `last_row_visible` and `scroll_position` all None): the description box hangs down to the
   right over the bar, and the hand on a row's right end covers it. The title or seller is covered too in 184311, t10 and
   t11. None against a known value counts as a change, so nothing is kept.
3. **An entry read in part switches the rule off.** A slot or NPC-shop row with its name read and its count hidden "differs"
   from the remembered one, so the whole list is taken as moved (Windows t6 slot 20 and t8 slot 15; the pairs t4 to t6 and
   t9 to t8).

## Goals

1. A shop row or inventory slot read before and covered now keeps its outline and description, and a count hidden now keeps
   its remembered count, as long as everything read shows the list has not moved; and this happens in the owner's real
   covered pictures, on Windows and on the Mac.
2. The Market Analyzer and the Debugger use one rule, from a module every plugin may use.
3. A status-bar or minimap value whose area cannot be read now shows the game state's last accepted value.
4. Whatever is drawn from earlier pictures looks different from what was read now and says how old it is. Nothing old is
   ever drawn as if read now, including the label drawn green during an identity check.

## Non-goals

- **Changing the game state** (`GameState`, the `value_changed` event, the plugin protocol's `State`). Decision 1.
- **Item descriptions and gain messages.** A description exists only while the pointer is on an item; gain lines move up
  and fade by themselves. Neither has a covered part to remember.
- **A whole value whose panel cannot be found** (its coin covered, or the window closed): the readers cannot tell the two
  apart (`Reading.none("not_open")` both times), and a closed shop must not be drawn. Nothing is remembered then.
- **Limiting decision 10's violet last value to areas that are covered**, so that a minimap that was closed on purpose does
  not keep showing its last map. Noted for later: the reason an area gives does not yet say "covered" apart from "closed"
  for every reader.
- **The scroll bar's thumb rule** of the sibling item ("Market Analyzer: keep a covered row's deal label while the scroll
  bar's thumb has not moved"). It changes the shared rule later, once, for both plugins.
- **An unusual change waiting for confirmation** (design 7.2): the label shows the accepted value, which is what the game
  state knows. Not changed.
- **The Report menu** (Development plugin, at qa) saves readings, not the overlay's drawings; not affected.

## Design

### Decisions

1. **The memory of parts is the plugin's, built from the values it is given; the game state is not changed.** The game
   state cannot keep one row of a value: it does not know which parts of a value are "the same row" from one picture to the
   next, nor that a `None` row is covered rather than unreadable; and filling covered rows in at the core would change what
   every program receives, including the Market Analyzer's visits, which count sales only from rows actually read
   (`leafpeek/plugins/market_analyzer/visits.py`). A general "parts" rule in `ValueDefinition` and a new field in the
   plugin protocol's `State` is a larger interface change, for the 1.0 review (design 1.3), with more than one kind of list
   to go on. So the Debugger keeps its own memory, from `state.values`, using the shared rule.
2. **A shift that compares nothing is no match.** Condition (e) becomes: at no other shift do the places read now match the
   memory, **counting only shifts that compare at least one pair of places read both now and in the memory**. A shift that
   compares nothing proves nothing either way, so it neither keeps nor refuses. For the inventory only shifts by whole grid
   rows (multiples of its 5 columns) are considered, since its slots scroll by rows; for shops every shift, since their
   lists scroll by single rows.
3. **A key field that is unknown on either side is no difference.** The key (what says where the list is: decision 6) is
   compared field by field, and a field that is None now or in the memory is "unknown", not "different". Only two known
   values that differ refuse. When every key field is unknown, the rows alone decide (conditions (b) to (e)). **The weak
   case**, written down (corrected in implement round 2 after the adversarial code review): within one shop the title and
   the seller never change when its list scrolls, so only the scroll bar's three fields can show a scroll, and a scroll goes
   uncaught by the key **whenever the bar's three fields are unread in either picture**, which is common on Windows (7 of
   the 14 covered shop pictures). The rows then decide alone, and a list that scrolled so that the rows read happen to match
   the memory in place, at no other shift comparing read rows, is kept wrongly: rows S, S, S, S, S, T scrolled down one to S,
   S, S, S, T, T with rows 1 to 5 covered keeps row 5 as S. The Debugger draws whatever is kept violet with its age
   (decision 8), so it never passes as read now; the Market Analyzer cannot, so it does not use this relaxation (decision 15).
   The real fix is the scroll bar thumb's rule (the sibling item, which has a comment saying so).
4. **An entry read in part is no difference, and is completed from the memory.** Two entries are compared field by field
   (without `place`), and a field that is None on either side is no difference. An entry read now with a field None that
   the remembered entry has (a count the hand hides) is **partly remembered**: it is drawn with the remembered field, in
   violet, with the age of the reading that gave it. A field that is None in both stays unknown. The Market Analyzer keeps
   its own comparison (`_same` over `row_of`), whose rows never have a None field (`row_of` refuses one), so this changes
   nothing there.
5. **The shared module is `leafpeek/helpers/covered.py`, which every plugin may use.** `leafpeek/plugins/__init__.py` says
   the built-in plugins "use only what every plugin can use", so the rule cannot live inside the built-in plugins' folder.
   It goes beside `RateTracker` in `leafpeek.helpers` (analyses many programs need, design 8), which plugins already import,
   rather than into `leafpeek.plugin`, since it is a plain analysis with no part in the protocol; `docs/plugins.md` gets a
   line for it, as `same_name` got one (df8be08). It is labelled unstable like every interface before 1.0 (design 1.3).
6. **What "the same list" means for each value** (the key; each field compared as decision 3 says):
   - `player_shop`: title, seller, `first_row_visible`, `last_row_visible`, `scroll_position`. The Market Analyzer keeps
     its own key (its seller as `_seller` gives it, the two scroll values and the position).
   - `shop` (NPC shop): its two lists scroll separately, so each has a memory of its own: the stock list with `buy_back` as
     key, the player's own list with `own_tab`. These keys are weak: they do not tell one NPC shop from another. What keeps
     two shops apart is decision 9's forgetting, together with the rows (decision 6's conditions).
   - `inventory`: its slots, key `tab`. A slot is read when it is empty or named; a slot neither empty nor named is not
     read (None in the picture).
7. **What the memory holds.** For each place: the entry (None where nothing is known), where it is, and when it was last
   read whole. After each drawing the memory is the merged list: when the rule keeps the list, a covered place keeps the
   remembered entry and its time, a place read in part keeps the remembered fields and the remembered time, and a place read
   whole takes the new entry and the picture's `read_at`. **When the rule refuses, the memory becomes the picture as read now:
   a place not read stores None**, and its earlier entry is forgotten; it is remembered again only once it is read again. So
   a row is never brought back across a picture that showed the list may have moved.
8. **How a remembered part looks.** Violet, `#e080ff`, a colour the Debugger uses for nothing else: not green (read now),
   red (not read), blue `#60c0ff` (the player's own shop), the host's default row yellow `#ffe060`, nor white (the Market
   Analyzer's label backing). Its outline is violet at the remembered place (places are relative to the panel's window, so
   a window moved meanwhile is followed), with its number. Its panel row is its usual text followed by `, from N s ago` (whole
   seconds: `state.time` minus the time it was read), in violet; for a partly remembered entry, `, count from N s ago`. The
   player's own shop's remembered rows are violet too; the header still says "your shop". The constant is `REMEMBERED`, not
   "held", since "held" means design 7.2's unusual change waiting to be confirmed.
9. **A memory is dropped whenever its value is not drawn**: missing, older than `OLD`, its area with a reason, or its setting
   off. This is what separates one shop from the next, since the NPC shop's keys cannot. Its limit: the host replaces a state
   still waiting for the plugin with the newer one (`send_state`, `leafpeek/host/plugins.py` line 284), so a plugin that is
   slow may never be given the picture in which a shop was closed. Closing one shop and opening another takes the player
   well over a second, and drawings come several times a second, so this needs the plugin to fall seconds behind; and the
   rows must then still match. Written down as a risk.
10. **A read area's label from the game state.** In `boxes()`, for an area with a label (`LABELS`):
    - not read now (`area.reason`), and the game state has every value the label needs: the box stays red; the text above it
      is violet, `{label}, {N} s ago ({reason})`. Without the values, the red reason as now.
    - read now, but a value the label uses has `visible` False (during an identity check): the box stays green, the label
      violet with `, {N} s ago`.
    - read now and visible: green, as now.
    N is `state.time` minus the oldest `read_at` among the label's values. `LABELS` gains each label's value names.
11. **An item value that is not visible is drawn wholly as remembered** (within `OLD`, during an identity check): its header
    and entries violet with its age; its memory is not changed by it.
12. **No time limit beyond the rule; the age is always shown.** The rule is the evidence that the list has not moved; a
    fixed limit would hide exactly the long pointer rests the owner asked about. A count that changed under the pointer is
    shown as what it was N seconds ago.
13. **No new setting.** The colour and the age tell what was read now. Each kind's setting hides its remembered parts too.
14. **The memory is kept in the plugin's process, in a `Remembered` object** that `draw` passes to `items()`; the per-kind
    functions take the merged list as an argument (None: everything as read now, as the existing tests call them), and the
    tests' shared fixture empties the module's memory before and after each test.
15. **The Market Analyzer takes an unknown key field as a change** (decided in implement round 2, after the adversarial code
    review reproduced the weak case of decision 3 with a known title and seller and the bar unread in either picture). Its
    price labels are drawn unmarked, beside the row, with no age, so a kept row of the wrong item would pass as read now; and
    "bar unread" is common on Windows. So `covered.remember` takes `unknown_differs`, and the Market Analyzer passes True: a
    key field known on one side only is a change, as before this item. It keeps decision 2 (a shift that compares nothing
    is no match), which is safe: such a shift has nothing to show a move with, and with the key strict, a scroll that a known
    bar shows is still refused. The Debugger keeps the relaxed rule, since it marks everything it keeps.

### What changes for the Market Analyzer

The rule's change to shifts applies to it too (the request asked for one rule): a covered first or last row and a row of a short
list keep their label where they lost it before. Its key stays strict (decision 15): a row covered while the scroll bar is unread in
one picture only loses its label, as before. It draws the rows it keeps unmarked (a price label has no age), which is acceptable
only because its key is strict: a wrongly kept row then needs the bar read and unchanged in both pictures, the case that was
already accepted before this item (its criterion 7) and that the thumb rule's item addresses.
Its sales are not affected: `Visits` compares and counts only rows actually read (`rows_of`, `visits.py` lines 69-71), never
the labels' merged list, and the plan's step 1 proves that with its existing visit and sales tests passing unchanged. Two of
its tests describe the old rule and are turned round, with the reason in their docstrings:
`test_a_shift_that_compares_no_rows_is_not_ruled_out` (now: the five covered rows keep their labels) and
`test_a_position_that_is_no_longer_known_is_a_change` (turned round in implement round 1, and back again in round 2 by
decision 15; a new test, `test_a_list_scrolled_by_one_with_the_bar_unread_keeps_no_label`, is the reviewer's case).
Every other Market Analyzer test passes unchanged; if any other has to change, the implementer stops and reports it.

### What the overlay draws

| Case | Today | After |
|---|---|---|
| Row read now | green outline, number, green panel row | the same |
| Row covered now, read before, list kept by the rule | red panel row, no outline | violet outline and number at the remembered place; violet panel row with ", from N s ago" |
| The first or last row covered; a two-row list with one covered | as above (refused by a shift that compared nothing) | kept, as the row above |
| Row covered with the scroll bar, seller or title unread now | as above (key changed) | kept when the rows decide so |
| Row covered, list may have moved (a known key field differs, a read row differs, a shift comparing read rows matches, no row read both times) | red | red, as today |
| One-row list covered | red | red (no row read both times) |
| Row never read | red | red |
| Slot or NPC-shop row with its count hidden | green, no count | violet, with the remembered count and ", count from N s ago" |
| Inventory slot covered, read before, kept | red outline, "unknown or covered" | violet outline and row |
| HP text covered, HP accepted earlier | red box, red "covered" | red box, violet "13/20, 4 s ago (covered)" |
| Status-bar value read, identity check under way | green old value | violet with its age |
| Shop drawn during an identity check (within `OLD`) | green | violet with its age |

### Platforms

Plain Python in the Debugger, the Market Analyzer and `leafpeek.helpers`: no capture, overlay window or file is touched,
and Windows behaves as the Mac does. On Windows the capture leaves the system's pointer out (design 5.3a), but the game
draws its own hand pointer and its descriptions into the picture; those are what cover rows, the scroll bar, the title and
the seller there, and they are why decisions 2 to 4 are needed (the Windows review's findings). The real-picture tests
(plan step 6) use Windows crops and Mac crops, so both computers' pictures are covered, and they run on both
(`.venv\Scripts\pytest` on Windows).

### Game rules

Nothing here reads or sends anything to the game: the Debugger draws only from what the core already read (design 2).

## Acceptance criteria

1. `leafpeek/helpers/covered.py` holds the rule (conditions (a) to (e), with decisions 2 and 3), taking the key, the
   comparison of entries and the allowed shifts from the caller; `docs/plugins.md` names it. The Market Analyzer uses it and
   has no copy of its own.
2. The Market Analyzer's tests pass, with only the two tests named above turned round; its visit and sales tests pass
   unchanged.
3. Player shop: six rows read, then row 3 covered with the same key: row 3 violet at its remembered place with its number and
   ", from N s ago"; the others as before. The same for row 1 and for row 6, and for a two-row list with one row covered.
4. A one-row list whose row is covered keeps nothing.
5. Player shop: each of these refuses (row drawn as today): a known key field that differs (each of the five); another row
   differs; one place fewer; a shift comparing read rows also matches; no row read both times.
6. Player shop: with the scroll bar's three fields, or the title, or the seller None now (or in the memory) and the rows
   unchanged, the covered row is kept.
7. A remembered part keeps the time it was read over several pictures; the pointer moving from row 3 to row 4 shows row 3
   green and row 4 violet; after a refusal, the covered place is forgotten (decision 7).
8. NPC shop: each list is remembered by itself; a covered stock row is kept while the own list changes.
9. Inventory: a covered slot is kept when the other slots and the tab are unchanged; only shifts by whole grid rows are
   considered (a one-slot shift that would match does not refuse); a slot never named stays red; a changed tab keeps nothing.
10. A slot, and an NPC-shop row, with its count hidden now is drawn violet with the remembered count and ", count from N s
    ago", and does not stop the other covered places being kept.
11. A memory is dropped when its value is not drawn (missing, older than `OLD`, its area with a reason, its setting off).
12. A read area not read now, with its label's values accepted, shows a violet `{label}, N s ago ({reason})` in its red box;
    without them, the red reason as today. A read area read now with a label value not visible shows its label violet with
    its age.
13. An item value drawn with `visible` False is wholly violet with its age.
14. Nothing remembered is ever drawn green, red or blue, and every remembered entry carries its age (one test over every
    case).
15. With nothing covered, the Debugger's drawing is exactly as before (the stored `all-on.json` unchanged).
16. On the owner's real covered pictures, cropped to panel areas (plan step 6; the Windows crops are in `tests/fixtures/windows/covered/`,
    and the exact expected results, from the Windows session's re-simulation of the revised rule, are in the plan): the Windows covered pictures that the Windows
    review found refused are kept: in real pairs (an earlier picture of the same shop or inventory), the shop t5, t6 or t7 to
    t8 or t9 (row 3) and the inventory pairs listed in the plan, among them t6 slot 20 and t8 slot 15 with a hidden count;
    and, for the covered shop pictures that have no earlier real picture with their covered rows read (184541 row 6, 184311,
    t10 and t11 among them: 184541 to 184550 and t10 to t11 keep nothing, since those rows are covered in both, and 184311
    has no earlier picture), against a clear picture made from their own reading (`kept_against_a_made_up_clear_before` in
    `crops.json`), as the Windows session's reviewer asked in implement round 2. The Mac NPC-shop recording
    `sweatbottom-shop` keeps its covered rows between the frames named in the plan.
17. The vocabulary term, the overlay capability text, design 6.5 and 7.3 and `docs/plugins.md` are updated; `.venv/bin/pytest`,
    `.venv/bin/leafpeek check-rules leafpeek/` and `tcw validate` pass.

## Risks

- **A stale value drawn as fresh.** The main risk. Every remembered part is violet and carries its age (decisions 8, 10, 11),
  and criterion 14 checks every path.
- **The rule is looser than before.** Decisions 2 to 4 keep more, which is the point, but the weak case (decision 3: nothing
  of the key known) rests on the rows alone, and the known repeated-page case (the Market Analyzer's criterion 7: a page
  further on that repeats the rows place for place) is caught only when the scroll position is known both times. What is
  kept wrongly is drawn violet with its age; the sibling item's thumb rule tightens the rule for both plugins.
- **The Market Analyzer shows more labels.** A label kept wrongly is a price percentage beside the wrong row, in the Market
  Analyzer's own colours, with no age. Its sales and history are not affected (they use rows read). Since implement round 2
  its key is strict (decision 15), so it shows more labels only for a covered first or last row and short lists; a wrong one
  needs the bar read and unchanged in both pictures. The QA plan asks the owner to watch for it.
- **A count that is legitimately absent.** The game shows no count for one of an item, so a count going from 2 to 1 under
  the pointer reads as None and is shown as the remembered 2, violet, with its age. Accepted: it is marked.
- **Shops told apart only by forgetting** (decision 9), with the `send_state` limit.
- **Real pictures in the repository.** Only cropped panel areas, with the title and seller strips and any other player's
  name painted over, are committed (design 14.5); whole frames stay in the data folders.
- **Performance.** At most n × 2n comparisons per list per drawing (n is 6 for shops, 30 for the inventory, whose allowed
  shifts are only 11): negligible.
