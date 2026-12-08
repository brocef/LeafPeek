# Implement, round 2

Answers review round 1 (`review/round-1.md`, rejected), findings A and B. Builds on round 1's uncommitted work. Not
committed and not advanced (the orchestrator does both).

## What changed

1. **Finding A, the "seen twice" rule.** Tests first: three new tests in `tests/test_market_analyzer.py`:
   - `test_two_changes_each_seen_once_with_the_other_place_covered_are_no_sale`: the review's case (picture A: Opal
     down, Garnet covered; picture B: Garnet sold, Opal covered). Expected no cut, no sale.
   - `test_a_change_covered_in_the_second_picture_waits_for_a_second_clear_sight`: Opal down; then Opal covered and
     Garnet sold; then Opal misread once (3) with Garnet sold; then Opal 4 and Garnet sold for 10 seconds. Expected one
     sale of 1 Opal and one of 1 Garnet, and no cut until two pictures read every changed place the same.
   - `test_a_change_is_taken_only_when_every_changed_place_is_read_the_same_in_both_pictures`: the new function
     directly.

   The two behaviour tests ran red against round 1's code (the first recorded both sales, `([(800, 1)], [(900, 1)])`;
   the second cut on the once-misread Opal 3, giving 2 visit records where 1 was expected). Then
   `leafpeek/plugins/market_analyzer/visits.py` gained `confirms(top, held, now)`: every place that differs from the top
   view, in either the held picture or this one, must be read (not None) in both and show the same in both, and the
   places read in both must agree; with no view, or another number of places than it, every place counts as differing.
   `Visits._at_top` uses it in place of `change(held, picture) == SAME`; a picture that differs from the view but does
   not confirm is held in place of the old one. Docstrings of the module, `confirms` and `_at_top` say so. All 54
   Market Analyzer tests then pass.
   The review's probe script (`/private/tmp/claude-501/s/974008623165/scratchpad/probe_cover.py`) now gives no sale and
   one visit for its probes 1 and 2. Probe 3 (a count misread up the same way in two pictures) still cuts, and probes 4
   and 4b show the stale lower rows; both are the accepted limits now written in the Risks and Gaps (step 2).
2. **Finding B, Gaps and Risks.**
   - Capability `leafpeek.capabilities/plugins/market-analyzer`, Gaps (`tcw capabilities set --field Gaps=...`): the
     sentence saying a change made while scrolled away records no sale is replaced by: it is counted once the list is
     seen at its top again. New: rows never shown at the top keep every count within a part, so their listings can be
     stale, and a sale among them is counted only when a cut falls between two sightings; a short list, whose scroll
     bar is not read, is never cut; a count misread the same way in two pictures can make up a sale; a sale is dated
     when its visit or part began, so as much earlier as a long or rejoined visit lasted. The older sentence "seeing a
     shop again within a minute ... a sale made in that time is missed" now excepts the player's own shop at the top
     (criterion 7 shows that sale is counted).
   - Spec: "A change must be seen twice" rewritten with the new rule and the review's case; "When a sale happened" says
     times move by the length of a long or rejoined visit, up to `LONGEST`; Risks split into "counted late, not missed"
     (scrolled away), the missed and stale cases above, and the twice-misread count; "Sale times move earlier" made
     consistent; criterion 6 gains the cover cases.
   - Parent spec's 2026-12-08 amendment: a part ends on the same change seen in two pictures in a row, every changed
     place read in both.
   - Plan step 3: "a held picture that this one matches" now says "confirms", with the rule, marked as amended here.

## Test results (run just now)

- `.venv/bin/pytest -q tests/test_market_analyzer.py`: 54 passed.
- `.venv/bin/pytest -q`: 1195 passed, 4 skipped, exit 0 (270 s). No failures in `tests/test_player_shop.py`.
- `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.
- Criterion 11 re-run with the round-1 scratchpad script over `m0-p2-1366-sharp-2026-12-03` (480 pictures, all at the
  top, 1 visit, 0 sales) and `m0-p2-dell-2-2026-12-03` (741 pictures, 653 at the top, 2 visits by the existing
  `LONGEST` rule, 0 sales): unchanged from round 1, no part cut.

## What the plan or spec got wrong

- The spec's "seen twice" rule compared the held and confirming pictures only on the places read in both, so two
  different changes, each seen once with the other place covered, passed as one change seen twice (finding A). Fixed in
  the spec, plan and code.
- The spec's Risks and the Gaps called a change made while scrolled away a missed sale; it is counted late. They left
  out the stale lower rows and the uncut short list, and understated how far sale times move (finding B). Fixed.
- Not fixed here, noted for the orchestrator: the QA plan comment of 2026-12-08T19:44:59Z still says "sale times move
  a few seconds earlier (the visit's start)" and scenario 3 "no sale while it stays scrolled (missed on purpose)"; both
  now read differently in the spec (times move by the visit's length; the sale is counted once back at the top).

## Records changed

- `docs/capabilities/plugins/market-analyzer/tcw-capability.yaml` (Gaps only; body and status unchanged).
- This item's spec and plan; the parent item's spec amendment.

## Not touched

`leafpeek/builtin/player_shop.py` and `tests/test_player_shop.py` (another agent's work in progress).
