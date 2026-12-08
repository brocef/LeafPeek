# Spec: Market Analyzer, compare the player's own shop while it stays open, so its sales are recorded

## Capability changes

- Changed: `leafpeek.capabilities/plugins/market-analyzer`. What a player can do is the same, but the player's own shop,
  kept open for a long time, now has its sales recorded while it is open, and its newest listings show what it shows now
  rather than every count seen since it opened. The record's Gaps change: the sentence that a visit seeing an item's
  stock change keeps both counts now excepts the player's own shop seen at the top of its list, and a new sentence names
  what is still missed there.
- No taxonomy change.

## Problem

A visit (`Visit`, `leafpeek/plugins/market_analyzer/visits.py:65`) ends only when its window is not seen for
`GONE` = 2 seconds or another seller's shop is seen (`visits.py:113-114`, `visits.py:130-131`). Its rows are gathered
from every picture: each kind of row (name, price, per bundle, count, sold) as many times as it was most seen in one
picture (`Visit.add`, `visits.py:85-87`). Sales are found only by comparing a visit with the same shop's previous
finished visit (`Analyzer._write`, `leafpeek/plugins/market_analyzer/main.py:57-59`; `Store.previous`,
`leafpeek/plugins/market_analyzer/store.py:76-83`).

The player's own shop stays open for long stretches: it is open in all 480 pictures of the owner's recording
`m0-p2-1366-sharp-2026-12-03` (2 minutes, about 4 pictures a second), and in most of the 741 of
`m0-p2-dell-2-2026-12-03`. So it is one visit for as long as it is open:

- **Its listings keep every count seen.** An Opal stack seen at 5, then 4, then 3 is kept as three kinds of row, all
  for sale at once; the page's current listings (`prices._newest_by_shop`, `prices.py:41-47`) show all three.
- **No sale is recorded while it is open**, since nothing is compared until the visit ends.
- **None is recorded when it ends either.** The ended visit holds the old counts beside the new ones, so the next visit
  sees fewer of the item's rows than it held and `compare` skips the item (`visits.py:177`, "at least as many rows").
  The request simulated 20 minutes with two items selling: no sales.

Nothing today says when two pictures show the same part of a shop's list. Rows are kept by what they show, not by where
they are (parent spec, "Its listings"), and a scrolled picture shows other rows at the same places. But the player-shop
reader now says whether the list's first row is visible (`first_row_visible`, from the scroll bar's thumb at the top of
its track, `leafpeek/builtin/player_shop.py:162-164`). Two pictures that both show the first row show the same places
of the list, so their rows can be paired place by place. The Market Analyzer does not use that field yet
(`grep -n first_row visits.py main.py` finds nothing).

What the owner's recordings show (read with the reader over every picture; scratchpad script, item names only):

- `m0-p2-1366-sharp-2026-12-03`: the same 6 rows in all 480 pictures, first row visible.
- `m0-p2-dell-2-2026-12-03`: the same 6 rows at the top almost throughout; at pictures 303-306 the owner drags the list
  to its end and back (rows at other places, first row not known), and pictures 315-319 and 625-627 have most rows
  covered (unread). Picture 305 mixes rows from two places of the list in one picture (a picture taken mid-drag).
- No recording shows a sale in the player's own shop. **Assumption:** when an item sells, its row changes where it is:
  its count drops, or it is shown sold (greyed, no stock), as sold rows are shown in other players' shops
  (`tests/test_player_shop.py:37-39`). That a row stays at its place, rather than the list closing up, is not known.

## Goals

1. While the player's own shop is open and seen at the top of its list, a sale there is recorded soon after it is seen
   (within one picture and the next write), without waiting for the shop to close.
2. Its newest listings show the rows as they are now: a row whose count changed is kept at its new count only in the
   newest record.
3. The same rule as everywhere decides each sale: the existing `compare`, with nothing added that could count a sale
   it would not.
4. Whatever cannot be paired for certain gives a missed sale, never a made-up one.
5. The rule is written for any visit and switched on for the player's own shop only, so turning it on for another
   player's shop watched a long time is a one-line change.

## Non-goals

- Turning this on for other players' shops. The parent work kept "a sale seen while a visitor watches" out of scope
  (sibling item's Non-goals), and the request asks for the player's own shop at least. Design, "Other shops", says what
  it would take.
- Changes to the player-shop reader or its tests (`leafpeek/builtin/player_shop.py`, `tests/test_player_shop.py`):
  another work item is changing them now.
- Pairing pictures that do not show the list's first row (the list's end, or the middle). See Risks.
- A change to the database's tables, the usual price, the web page or the overlay, apart from what they show from the
  new records.
- Telling a sale from the owner taking stock back. Whether an owner can change an open shop is not known; a count that
  drops is a sale under the existing rule, as it is between visits today.

## Design

### Parts of a visit

An open visit of a shop that is compared while open is cut into **parts**. Each part is an ordinary visit record: its
own listings, written as open and then as finished, compared with the record before it by the existing `compare`
through `Store.previous`. No new table or column. A cut happens only on a change seen at the top of the list:

- **The top view.** The visit keeps, place by place, the rows of the list's first places as pictures showing the
  list's first row (`first_row_visible` True) read them, but a place takes a reading only when two such pictures in a
  row read it the same (amended in implement round 3, review round 2 finding C: before, a place the view had never read
  took its first reading from a single picture). A place covered when the shop opened, or in both pictures of a cut, is
  empty in the view until two pictures in a row read it. A picture that does not show the first row (scrolled, or the
  scroll bar not read) changes nothing here.
- **Only rows read twice are gathered** (amended in implement round 3). A picture at the top adds the top view's rows
  to the part, never its own readings. A picture not at the top adds the rows it shows that the picture before it (any
  picture of the visit) showed too. So no row read in a single picture reaches a part's listings or the comparison. A
  visit not yet known to be the player's own (the character's name not read) gathers every row as any visit does; when
  it becomes known, the rows not read in two pictures in a row are dropped from it.
- **A picture at the top is compared with the top view, place by place**, over the places read in both:
  - every place it reads shows the same as the view, and it reads no place the view has not taken: **the same**. The
    view's rows join the part. A picture that reads a place the view has not taken is held, as a change is (below),
    and the view takes that place when the next picture at the top reads it the same; that alone cuts nothing.
  - every place shows the same item at the same price and bundle, and the number of places is the same, but at least
    one count or sold mark differs: **changed in place**.
  - any place shows another item, price or bundle, or the number of places differs: **changed otherwise** (the list
    itself changed, a row closed up, or a misreading).
- **A change must be seen twice.** The first picture at the top showing a change is held back: its rows join nothing
  yet. The next picture at the top confirms it when every place where the view holds a row and either picture shows
  otherwise is read (not covered) in both and shows the same in both, and the places read in both agree. The view then
  takes every place read the same in both; a place read in only one keeps what the view held (nothing, if it held
  nothing). With no view yet (the shop just opened), or another number of places than the view, no place is known, so
  only places read in both are taken. Then the change is taken. If this picture shows the
  view again, the held picture is dropped (a misreading for one picture makes nothing); if it differs from the view but
  does not confirm (another change, or a changed place covered in either picture), it is held instead. So a picture
  with one place changed and another covered, followed by one with the second place changed and the first covered, is
  no change seen twice and cuts nothing (review round 1, finding A). At about 4 pictures a second this delays a cut by
  a quarter of a second, longer while a changed place is covered.
- **A taken change cuts the part.** The part so far is written as finished (its last picture is the one before the
  change), and a new part of the same shop begins, started at the time of the held picture, with the new view as its
  top view and its rows. For a change otherwise, a place read in only one of the two pictures is left empty in the new
  view rather than keeping the old view's row, since the list itself changed. It is written at once as open, so
  `compare` runs then.
- **Changed in place: the new part is compared** with the part before it. That is the case where the two parts saw the
  same places, so the belief `compare` rests on ("both saw the same rows") holds at the top of the list.
- **Changed otherwise: the new part is not compared.** It records no sales and no old price ("from") against the part
  before it, but it keeps the listings current. The part after it, and the shop's next visit, are compared with it as
  usual.

`compare` itself does not change. Its conditions still apply to each part: an item is compared only when the new part
saw at least as many of its rows (at that price) as the part before. So when the part before also gathered rows from
scrolled pictures, an item with more rows there than the new part has seen is skipped, a missed sale.

### Which visits are cut

`Visits` takes the rule for which visits are cut, by default "the player's own shop" (`Visit.own` is True: the seller
is the character's name). A visit not known to be the player's own (the name not read yet) is not cut. The visit's own
mark is worked out from the name as it is known at each picture, as today.

### Joining and ending

The top view and any held picture belong to the visit, so a visit opened again within `JOIN` seconds (sibling item's
rule, `visits.py:115-121`) keeps them: a sale made while its window was hidden is seen as a change at its next picture
at the top. A visit that is not opened again, because more than `JOIN` seconds passed or its part began more than
`LONGEST` seconds ago, starts with no view, and the next visit is compared with its newest part as any visit is with
the previous one. A part cut away is not one that can be opened again; only the open part can, as today. When
LeafPeek stops, the open part is written as ended, as today (`main.py:51-55`).

### When a sale happened

A sale is stored with the time of the visit's last picture (`store.py:72-73`, `visit.seen`), rewritten with every write
of the open visit. A part of the player's own shop can stay open for hours, so its sales would drift to its end. Sales
are stored with the time the visit began instead (`visit.started`): for a part, the time its change was first seen;
for any other visit, its first picture. That moves a sale earlier than today by as long as its visit lasted: a few
seconds for a look into a shop, but minutes for a long visit or one continued within `JOIN` (up to `LONGEST`).

### Other shops

Nothing in the rule is specific to the player's own shop: a visitor who watches another player's shop at the top of its
list would see a sale the same way. Turning it on means passing a different rule to `Visits` (for example every
visit). It is left off here because each sale then also makes a visit record for the visitor's view, and the owner has
not asked for it; the decision is the owner's.

### The sweep for the same defect

Every place an open visit gathers rows is `Visit.add`, called only from `Visits.see` (`grep -rn "\.add(" leafpeek/plugins/market_analyzer` finds only `visits.py:123`).
The only other long-lived window that is read is the NPC shop, which the Market Analyzer does not record. So the
endless visit exists only in `Visits`; other long-watched shops are covered by "Other shops" above.

### Where it changes

- `leafpeek/plugins/market_analyzer/visits.py`: `Visit` (top view, held picture, whether it is compared), `Visits`
  (the rule for which visits are cut, and cutting), a small function that compares a picture with the top view.
- `leafpeek/plugins/market_analyzer/main.py`: `_write` passes no previous visit for a part that is not compared;
  the module's docstring says the own shop is compared while open.
- `leafpeek/plugins/market_analyzer/store.py`: sales take `visit.started`.
- `tests/test_market_analyzer.py`: tests for the criteria below.
- The parent item's spec ("Scans, listings and sales") gets an amendment line; the capability's Gaps change.

## Acceptance criteria

Tests 1 to 9 are in `tests/test_market_analyzer.py`, with made-up names, through the `Analyzer` (`Game` helper, pictures
half a second apart), with pictures marked `first_row_visible` True unless said otherwise and the character's name equal
to the seller (the player's own shop) unless said otherwise. "Sales" means `store.sales(name)`.

1. **The request's case.** The own shop is seen at the top for 20 minutes, with Opal 800 at 5, then 4, then 3, and
   Garnet 900 at 1 and then shown sold, each change seen in at least two pictures. Sales: Opal 800, 1 item, twice;
   Garnet 900, 1 item, once. The newest record's listings are Opal 800 at 3 and Garnet 900 sold, and no other count.
   No sale is recorded before the change is seen; each sale is in the store before the shop closes.
2. **A change seen once is no sale.** Opal at 5, one picture at 4, then 5 again for the rest. No sale, and one visit
   record.
3. **Not at the top, no cut.** The same pictures as 1 with `first_row_visible` False (and once with it absent): one
   visit record while it is open, no sale (as today).
4. **Another player's shop is not cut.** The pictures of 1 with the character's name not the seller's, and once with
   no name known: one visit record, no sale (as today).
5. **A change otherwise is not compared.** At the top, Opal 800 at 5 and Garnet 900 at 1; then at the same places Opal
   800 at 4 and Ruby 700 at 1 (seen twice). Two records; the newest lists Opal at 4 and Ruby, not Garnet; no sale.
   Then Opal at 3 (seen twice): a third record and a sale of 1 Opal.
6. **A covered row does not hide or fake a change.** A picture at the top with the changed row unread (None) is the
   same as the view; a change is taken only once the row is read twice at its new count. Picture A with Opal down and
   Garnet covered, then picture B with Garnet sold and Opal covered: no cut and no sale. A changed place covered in the
   second picture, or misread in the third, delays the cut until two pictures in a row read it the same. **No reading
   from a single picture makes a sale** (amended in implement round 3, review round 2 finding C): a count read once
   wrong, followed by the right count for good, records no sale and no extra record when its place was covered as the
   shop opened, in both pictures of a cut, after the list grew by a row, or when the shop was opened again within
   `JOIN`; nor when the shop's first picture is the one read wrong, nor when the wrong count is read once and the place
   is then covered until the shop closes, nor when a row further down is read wrong in a single scrolled picture, nor
   when that picture came before the character's name was known.
7. **A sale while the window is hidden.** Opal at 5 at the top; the window not seen for `GONE` + 1 seconds (less than
   `JOIN`); seen again at the top with Opal at 4 (twice). One sale of 1 Opal.
8. **A sale's time** is the time of the first picture that showed the change.
9. **A part does not gather from before its cut.** Opal at 5 at the top, the list scrolled (`first_row_visible` False)
   showing Garnet 900 at 2, back at the top with Opal at 4 (twice). The new part lists Opal at 4 only; one sale of 1
   Opal (the Garnet row is in the part before only, so it is not compared).
10. The existing tests in `tests/test_market_analyzer.py` pass (their pictures carry no `first_row_visible`). Amended
    in implement round 3: three of them showed the player's own shop in a single picture, which now gathers no row;
    they show it in two pictures in a row (and one also waits for the open visit's next write).
11. Over the owner's recordings `m0-p2-1366-sharp-2026-12-03` and `m0-p2-dell-2-2026-12-03`, read picture by picture
    through the reader and the `Analyzer` (scratchpad script, not a test, reported in the implement round): no part is
    cut and no sale is recorded (the recordings have no sale).
12. `.venv/bin/pytest -q` passes (apart from failures in `tests/test_player_shop.py` caused by the other work in
    progress, which are reported), `.venv/bin/leafpeek check-rules leafpeek/` exits 0 and `tcw validate` passes.

## Risks

- **The assumption about how a sale shows.** If a sold row closes up (the rows below move up) instead of being greyed,
  every sale is "changed otherwise": the listings stay current and no sale is recorded while the shop is open, which is
  a missed sale, not a made-up one. The first recording of a sale in the own shop settles it; QA asks for one.
- **A change made while scrolled away is counted late, not missed.** The top view is kept while the list is scrolled,
  so a row at the top that changed meanwhile is a change at the next pictures at the top, and is counted then.
- **Sales missed on purpose, and listings that go stale:**
  - Rows never shown at the top of the list (further down, seen only when scrolled) are gathered into the part as
    today, so within a part they keep every count seen and their listings can be stale. A sale among them is counted
    only when a cut (made by a change at the top) falls between two sightings of them, and then only if the new part
    sees at least as many of the item's rows as the part before.
  - A shop whose scroll bar is not read is not cut while it is not read: a short list, whose bar has never been
    recorded, or the pointer over the bar. A short list is one visit while open, as before.
  - A change otherwise (an item, price or bundle at a place at the top changed, or the number of rows) makes a part that
    is not compared at all: a sale elsewhere in the list at that moment is missed, and if a sold row closes up instead
    of staying greyed at its place, every sale is missed (see the first risk).
  - A change while a changed place stays covered: it waits until two pictures in a row read it.
- **A misreading seen twice.** Only a count misread the same way in two pictures in a row can make up a sale: it makes
  a cut, `compare` then counts a drop (and a rise back makes another cut with no sale). A misreading in a single
  picture reaches neither the top view nor a part's rows. The reader leaves a row unread when anything covers it, so
  this needs a misreading of clean text twice running.
- **A row seen in a single picture is not listed.** In the player's own shop, a row passing by in one picture (the
  list dragged) is not gathered, and a look at the own shop lasting one picture records no rows.
- **The scroll bar read wrong.** If the reader said the first row was visible when it was not, a scrolled picture would
  be paired with the top. It is "changed otherwise" unless the list repeats the same items in the same order a few rows
  apart, so the risk is a list of one item at one price in several stacks of different counts.
- **More records.** Each sale and each change otherwise in the own shop adds a visit record; "N shop visits" on the
  overlay counts them.
- **Sale times move earlier** for every visit by the time between its first and last picture: seconds for a short
  look, minutes for a long visit or one continued within `JOIN`.
