---
verdict: accepted
judges: 2
---

# Review round 1

Three reviews: an adversarial code review of the item alone (NOT DONE: old drawings at the old limits refused, `time` values
that crash `clock_text`, refused cases' markers not on the bad value); the fixes in implement round 2; and an adversarial
review of the change combined with the overlay canvases (merge b4a26b5): merge, with notes.

- Old drawings: old rows count by their pieces with the shapes against 2,000 as on main; 1,000 one-piece rows and one row of
  2,000 pieces are accepted. Converted entries carry no mark; only colours change, as the spec says.
- `time` is limited to years 1-9999; `clock_text` cannot raise in that range.
- Every refused case's marker is the bad value itself where it is text, checked in the error and the view's `problem`.
- Combined: plugin `Box`/`Text`/`Line` send only protocol fields; a non-default extra field is a clear error naming the kit's
  `Outline`, `Label` or `Line`; every built-in and test plugin's shapes pass `check_shape`.
- Fixed after the combined review: the error text and `docs/plugins.md` no longer say a line's thickness is outside the
  protocol; `docs/design.md` no longer says nothing draws with the shared look.
- The every-refused-case test now goes through `_Process._take` without a running plugin; a running plugin's reply twice took
  over 10 s in the full suite. The combined review traced a likely cause (the host's reader pauses after each line, so
  stale replies pile up under load); filed as its own item.
- Checks on main after the merge: full suite 3946 passed, 62 skipped; `check-rules` exit 0; `tcw validate` 0 errors; after
  the doc and message fix, the related tests (476) pass.
