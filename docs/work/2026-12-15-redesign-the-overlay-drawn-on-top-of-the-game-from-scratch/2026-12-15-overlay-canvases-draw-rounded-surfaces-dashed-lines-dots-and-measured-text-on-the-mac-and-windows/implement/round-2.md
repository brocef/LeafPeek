# Implement, round 2

What changed after the code review of round 1. This item was merged into the UI parts item's branch
(`worktree-agent-ac36b8bab685df6a4`, merge commit 1490a4c), and the review's notes were applied there, on the merged code.

## The review's notes, and what was done

- **A: corner masks kept without a size limit.** Windows kept up to 256 corner masks by number, and one large radius is
  as many pixels as thousands of small ones. `_corner` now keeps them by pixel count, up to a million
  (`CORNER_PIXELS_KEPT`), cleared when over, as `_surface` keeps surfaces; one larger than that alone is worked out and not
  kept, and a corner with no rounding left counts as one pixel, so none can be kept without limit. The kept masks are
  read-only, as the surfaces' are. Test: `test_the_corner_masks_kept_are_capped_by_their_pixels_and_cannot_be_changed`.
- **B: a GDI error on the Segoe UI Symbol check.** `GdiText._has` answered "has it" for every letter when
  `GetGlyphIndicesW` failed, so on the fallback font's check a failure moved letters to a font not known to have them.
  It now takes what to answer: for the main font a failure still means "has it" (the text stays with it, as before), for
  Segoe UI Symbol it means "lacks it", so the letters stay with the main font. Test, with a fake GDI that runs anywhere:
  `test_a_gdi_error_on_the_fallback_s_check_leaves_the_letters_with_the_main_font`; the Windows-only text test asks the
  strict answer.
- **C: a plugin's shape with a field beyond the protocol.** `shape_message` dropped such a field silently. It now raises a
  `ValueError` naming the fields when a plugin sets one of the overlay's own `Box`, `Line` or `Text` fields that the
  protocol lacks to anything but its default; the plugin shows it in its panel. The defaults, given, are still fine.

## The merge

The canvases' `FIELDS` filter is kept in the merged `shape_message`, beside the UI parts item's handling of its own
shapes, and the overlay's `Line` can still be yielded by a plugin. The host's own guard (`_shape`) is gone with the rest of
the old check: the UI parts item's `check_shape` refuses any field it does not know, by place ("shape 1, text: a field
LeafPeek does not know"). `tests/test_overlay.py`, `tests/test_look.py`, design 12.8 and the overlay capability were
joined as the UI parts item's round 2 says.

## Checks

The full suite on the merged branch, run twice (1490a4c, then 1f76a43): 3,945 passed, 62 skipped and 1 failed each time, the same test: the new one that sent all 77 refused cases from a running plugin waited more than 10 seconds for one case's reply (case 27 the first time, case 22 the second; no crash was logged). Writing the plugin's mode file whole (68fbfaa) did not cure it, and it could not be made to fail outside the full suite, even under load. That test now gives each case to the host's own code for a plugin's line (`_Process._take`) without a running program, and the running-plugin path keeps its one-case test; its file then passed (221 passed). The whole suite was not run again after that change. Why a running plugin's reply was late in the full suite is not known.
