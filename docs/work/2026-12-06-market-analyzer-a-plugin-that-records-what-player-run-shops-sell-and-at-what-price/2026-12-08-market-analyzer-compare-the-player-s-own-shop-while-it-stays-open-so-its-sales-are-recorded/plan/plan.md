# Plan: Market Analyzer, compare the player's own shop while it stays open

Each step leaves `.venv/bin/pytest tests/test_market_analyzer.py` passing. No item blocks this one; the reader's
`first_row_visible` it relies on is already on `main` (`leafpeek/builtin/player_shop.py:162-164`). The reader and its
tests are not touched (another agent is changing them).

1. **Sales take the time the visit began.** `leafpeek/plugins/market_analyzer/store.py`: `Store.write` stores
   `visit.started` as each sale's time instead of `visit.seen`. Test (criterion 8 in part): a visit's sale has its
   first picture's time. Done when the market analyzer tests pass.
2. **Comparing a picture at the top with the top view.** `leafpeek/plugins/market_analyzer/visits.py`: a function that
   takes the view and a picture (each a list of `Row` or None, place by place) and answers the same, changed in place
   or changed otherwise, and one that merges a picture into the view. `Visit` gains `top` (the view), `held` (the held
   picture and its time) and `compared` (True unless the part began with a change otherwise). Unit tests on the
   function: same, a count or sold mark changed, another item, a different number of places, None places ignored.
   Nothing calls it yet, so behaviour is unchanged.
3. **Cutting a part (the risky step, isolated after 2 and its tests).** `visits.py`: `Visits.__init__` takes the rule
   for which visits are cut (default: `visit.own is True`). In `Visits.see`, after the visit's seller, title, map,
   channel and character name are updated, for a picture with `first_row_visible` True and a visit the rule cuts:
   the same as the view: merge it, drop any held picture; a change and a held picture that this one confirms (every place that differs from the view, in either picture, read
   in both and the same; amended in implement round 2 after review round 1, finding A): write the
   part as finished, start the next part (started at the held time, rows of both pictures, view from them, `compared`
   from the kind of change), then go on as for any picture; otherwise hold this picture and gather none of its rows.
   Amended in implement round 3 (review round 2, finding C): there is no merging of a single picture. A picture that
   reads anything the view does not hold, a place never taken included, is held; `confirmed(top, held, now)` gives the
   view the two pictures leave (places read the same in both taken, a changed place read in only one refusing) or
   None; a cut happens only when that view changes a place the view held. Every picture at the top adds the view's
   rows to the part; a picture not at the top adds the rows the picture before it also showed (`Visit.last`); a visit
   that becomes the player's own keeps only the rows read in two pictures in a row so far (`Visit.steady`).
   `leafpeek/plugins/market_analyzer/main.py`: `_write` passes no previous visit when `visit.compared` is False; the
   module docstring says the own shop is compared while open. Tests: criteria 1 to 7 and 9 in
   `tests/test_market_analyzer.py` (the `shop` helper gains an optional `first_row_visible`), through `Game`. Done when
   they and the existing tests pass (criterion 10).
4. **The owner's recordings.** A scratchpad script runs the reader and an `Analyzer` with an in-memory store over every
   picture of `m0-p2-1366-sharp-2026-12-03` and `m0-p2-dell-2-2026-12-03` (the character's name taken from the
   seller, so the shop is the player's own), on the recordings' own clock. Done when it reports no cut and no sale
   (criterion 11); it prints counts only, no names.

## Documentation Sync

`CLAUDE.md` names these; each is done in this block, after step 4:

- **Design kept up to date when a decision changes:** the Market Analyzer's visit rules live in the parent item's spec,
  not `docs/design.md` (which only lists the plugin, `docs/design.md:1190`). Add a dated amendment to the parent spec's
  "Scans, listings and sales" (`.../2026-12-06-the-market-analyzer-plugin-record-each-scan-keep-it-and-search-it-in-a-web-interface/spec/spec.md`).
- **Capabilities kept up to date:** `tcw capabilities set leafpeek.capabilities/plugins/market-analyzer` with the Gaps
  changed as the spec's Capability changes say; body unchanged.
- **Taxonomy:** no change (no new term; "part" is described in the capability's Gaps in plain words).
- **Recordings:** none made, nothing to cut or delete.
- **Rules check and validation:** `.venv/bin/leafpeek check-rules leafpeek/` exits 0; `tcw validate` passes.

## Verification

- `.venv/bin/pytest tests/test_market_analyzer.py`, then the full `.venv/bin/pytest -q` once (about 4 minutes, in the
  background); failures in `tests/test_player_shop.py` may come from the other agent's work and are reported, not
  fixed.
- Not checked by tests: how a sale actually shows in the player's own shop (no recording of one exists). QA scenario 7
  asks the owner for one.
