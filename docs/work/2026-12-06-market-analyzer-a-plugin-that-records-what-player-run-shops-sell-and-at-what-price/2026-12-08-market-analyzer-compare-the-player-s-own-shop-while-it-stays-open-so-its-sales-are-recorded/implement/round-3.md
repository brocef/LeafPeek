# Implement, round 3

Answers review round 2 (`review/round-2.md`, rejected): finding C and the record findings listed under it. Builds on
rounds 1 and 2, which are still uncommitted. Not committed and not advanced (the orchestrator does both). The code was
written by an earlier agent that paused before this file (`implement/handoff-20261208T205626Z.md`); this round file was
written from that handoff after checking the code and records against it and re-running every check below.

## What changed

### Finding C: a place the top view had never read took its first reading from a single picture

The rule is now: no value from a single picture reaches the top view, or the rows a part is compared by, in the
player's own shop.

1. **`leafpeek/plugins/market_analyzer/visits.py`**
   - `merge` and `confirms` are gone. Two functions replace them:
     - `news(top, picture)` (`visits.py:99`) says whether a picture at the top reads a place the view does not hold:
       a place showing otherwise, a place the view has never taken, or another number of places. A place it does not
       read is no news.
     - `confirmed(top, held, now)` (`visits.py:107`) returns the view that two pictures in a row leave, or None. A
       place read in both must agree, and is taken. A place read in only one keeps what the view held; but if the
       view held a row there and that one picture shows otherwise, the result is None. With no view, or another
       number of places, only places read in both are taken. So a place covered when the shop opened, or covered in
       both pictures of a cut, takes its first reading only when two pictures in a row read it the same, which is the
       review's requested fix.
   - `Visits._at_top` (`visits.py:231`):
     - A picture with news is held (`visits.py:240`). The next picture at the top either confirms it, replaces it (it
       has news of its own), or drops it (it has none).
     - Filling an empty place with no other change does not cut.
     - A cut happens only when the confirmed view changes a place the view already held. For a change otherwise, a
       place read in only one of the two pictures is left empty in the new view (`visits.py:248`), and the new part
       records no sales (`compared=found == IN_PLACE`, `visits.py:253`; used at `main.py:59`).
     - Every picture at the top adds the view's rows to the part, never its own readings. While a picture is held,
       nothing is added.
   - `Visits.see` (`visits.py:189`):
     - A picture not at the top (scrolled, or the scroll bar not read) adds only the rows that the previous picture of
       the visit also showed (`twice = read & visit.last`, `visits.py:211`; used at `visits.py:221`).
     - Every visit also keeps `Visit.steady`, the rows seen in two pictures in a row. When a visit first becomes the
       player's own (`Visit.parted`), its rows are replaced with `steady` (`visits.py:217`). This drops rows that were
       gathered from a single picture before the character's name was known.
2. **Tests, `tests/test_market_analyzer.py`.** Nine new tests. Each was shown failing before the code passed it,
   either against round 2's code (seven) or by deliberately breaking the new code (the "list grows" and late-name
   tests), as the handoff records; this round did not repeat those red runs.
   - `test_a_place_covered_when_the_shop_opened_and_then_read_once_wrong_makes_no_sale` (line 676), review probe N1.
   - `test_the_shop_s_first_picture_read_wrong_makes_no_sale` (line 685).
   - `test_a_place_covered_in_both_pictures_of_a_cut_keeps_its_count` (line 693), probe N2.
   - `test_a_count_read_once_wrong_and_then_covered_until_the_shop_closes_is_no_sale` (line 703), probe N3.
   - `test_a_new_row_read_once_wrong_after_the_list_grows_is_no_sale` (line 715).
   - `test_a_place_first_read_once_wrong_after_the_shop_is_opened_again_is_no_sale` (line 727), a shop opened again
     within a minute (rejoined).
   - `test_a_row_seen_once_while_scrolled_does_not_join_the_part` (line 738).
   - `test_a_view_takes_a_place_only_when_two_pictures_read_it_the_same` (line 751), `confirmed` directly.
   - `test_rows_seen_once_before_the_character_s_name_was_known_are_dropped_once_it_is` (line 761).

   Changed tests:
   - `test_a_change_is_taken_only_when_every_changed_place_is_read_the_same_in_both_pictures` (line 613) checks
     `confirmed` in place of `confirms`.
   - `test_cutting_can_be_switched_on_for_every_shop` (line 653) now shows Opal 5 twice, because a first picture alone
     is no longer taken.

### Two points for the reviewer

- **Three older tests now show the owner's shop in two pictures.** A single picture of the player's own shop now
  gathers nothing, so these tests, which showed it once, were changed to show it twice:
  `test_the_player_s_own_shop_is_marked_and_another_s_is_not` (line 350),
  `test_the_page_s_data_says_which_listings_are_the_player_s_own` (line 434, also with 5-second steps so that the
  open visit is written again) and `test_the_player_s_own_listings_and_sales_still_count_in_prices` (line 447). Their
  assertions are unchanged. Criterion 10 ("existing tests pass unchanged") is amended in the spec to say so.
- **Before the character's name is known, the owner's shop gathers rows like any other shop.** Until then the
  plugin cannot tell it is the player's own, so it gathers every row read, single pictures included. When the name
  becomes known those rows are replaced with the ones seen in two pictures in a row (`visits.py:217`). They are not
  cleaned up again if the name changes after that (`parted` stays set). This is left open for the owner.

### The record findings

- **Gaps, the spec's Risks and QA scenario 2 said only a misreading seen twice can make up a sale.** With finding C
  fixed this is now true. The Gaps in `docs/capabilities/plugins/market-analyzer/tcw-capability.yaml` (set with
  `tcw capabilities set`) now say: in the player's own shop a row is kept only once two pictures in a row read it the
  same, and only a count misread the same way in two pictures in a row can make up a sale; a row seen in only one
  picture is not listed; a change at a row the pointer keeps covering waits until two pictures in a row read it.
- **Minor: "a row replaced by another records no sale" understated what is missed.** The Gaps now say that when an
  item, price or bundle at a place at the top changes, or the number of rows does, the new part is not compared at
  all, so a sale elsewhere in the list at that moment is missed, and every sale is missed if sold rows close up rather
  than staying greyed.
- **Minor: the pointer over the bar as a reason the scroll bar is not read.** The Gaps now say a list whose scroll bar
  is not read, "a short list or one with the pointer over the bar", is not cut while it is not read.
- This item's spec (`spec/spec.md`, lines 84, 88, 196, 209): the "top view", "the same", "seen twice" and "cut" rules
  were rewritten; a new rule "Only rows read twice are gathered"; criteria 6 and 10 and the Risks amended, each marked
  as round 3.
- The plan's step 3 has an amendment note (`plan/plan.md:23`). The parent's spec amendment (in
  `2026-12-06-the-market-analyzer-plugin-record-each-scan-keep-it-and-search-it-in-a-web-interface/spec/spec.md`)
  gained a sentence.
- New QA plan comment at 2026-12-08T20:16:46Z. It replaces both earlier QA plans (2026-12-08T19:44:59Z and
  2026-12-08T20:06:09Z) in full, which also settles round 2's note that the first plan was out of date.

## Test results (run just now, for this round file)

- `.venv/bin/pytest -q tests/test_market_analyzer.py`: 63 passed.
- `.venv/bin/pytest -q` (full suite): 1307 passed, 4 skipped, exit 0 (278 s). The count is higher than the handoff's
  1204 because another agent is adding configuration tests in the same working tree at the same time; nothing failed.
- `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.
- From the handoff (run in the session that wrote the code, after its final change; not re-run for this file):
  - Review round 2 probes (`/private/tmp/claude-501/s/974008623165/scratchpad/r2/probe_r2.py`): N1 gives no sale and
    1 visit; N2 and N3 give only the real Opal sale and no Ruby sale; N4 gives nothing; N5 gives 3 visits and no
    sales; Q2a to Q2c as in round 2.
  - Round 1 probes (`/private/tmp/claude-501/s/974008623165/scratchpad/probe_cover.py`): probe 3 (a count misread the
    same way twice) still records a sale, the accepted limit; probe 4b is a real sale; the rest as before.
  - Criterion 11 (`/private/tmp/claude-501/s/974008623165/scratchpad/own_parts.py`): `m0-p2-1366-sharp-2026-12-03`
    480 pictures, all at the top, 1 visit, 0 sales; `m0-p2-dell-2-2026-12-03` 741 pictures, 653 at the top, 2 visits
    (split by the existing five-minute `LONGEST` limit), 0 sales, no part cut. The second visit starts at the
    recording's end and has no rows yet, because its first picture is held.

## What the plan or spec got wrong

- The spec let a place the view had never read take its first reading from a single picture, including at a cut
  (finding C). Fixed in the spec, plan and code.
- It gathered rows from single scrolled pictures. Fixed: a scrolled picture adds only rows the picture before it also
  showed.
- Criterion 10 said existing tests pass unchanged, which they cannot now that a single picture of the owner's shop
  gathers nothing. Amended.
- The Gaps' "a row replaced by another records no sale" understated what is missed. Rewritten.

## Records changed

- `docs/capabilities/plugins/market-analyzer/tcw-capability.yaml` (Gaps only; body and status unchanged).
- This item's spec and plan; the parent's spec amendment; a new QA plan comment (2026-12-08T20:16:46Z). The spec, plan
  and comment changes were committed in the pause commits; the Gaps change is still uncommitted.

## Open points for the owner

- Before the character's name is known, the owner's shop gathers rows like any other; cleaned up once the name is
  known, but not if the name changes again.
- A look at the player's own shop lasting a single picture (under half a second) now lists nothing.

## Not touched

`leafpeek/builtin/player_shop.py` and `tests/test_player_shop.py` (another agent's work). The configuration files
another agent is changing in the same working tree.
