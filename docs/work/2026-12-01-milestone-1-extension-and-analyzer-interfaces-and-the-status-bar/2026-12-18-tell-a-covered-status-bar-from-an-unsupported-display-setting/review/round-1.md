---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-18 (autonomous run)"
---
# Review round 1

## How it was checked

- **The orchestrator** read all of the change and did not write it.
- **An independent read-only reviewer** on the Windows PC read 18a06578. Its five findings and what became of them are in the implement round.
- **The bound was measured on both computers,** on every recorded picture. On the Mac, 208 real UI Size Default pictures score 0.973 to 0.990, and 13,308
  other picture checks score 0.609 or less. The bound is 0.79.
- **Tests.** Full suite on the Mac on 85825727, with main merged in: 5,323 passed, 117 skipped, none failed. `test_status_bar_recordings.py`, which
  reads the Mac's recordings: 15 passed. On Windows on 848dfe10: 5,105 passed, 320 skipped. After it came only the change to one text, checked there with
  the test files it touches (433 passed, 16 skipped).

## Findings

- **Fixed:** after a pause with "timed out", "failed" or "permission missing", the notice went away for good although the setting was still wrong. The
  orchestrator reproduced it, and it is tested for every reason a picture can be missing.
- **Simplified:** the notice had two texts, "Set" and "Try setting", with a table of sizes to choose between them. After the independent review "Set" was
  almost never right. There is now one text, and the table is gone.
- **Filed as items of their own:** the doctor does not report the display mode (2026-12-18-the-doctor-reports-the-display-mode), and UI Size Default at
  exactly double size may be taken for Ideal (2026-12-18-tell-ui-size-default-at-exactly-double-size-from-ideal-...).

## Acceptance criteria

All met, with the spec's dated amendments. Criterion 7 was replaced by the one text.

## Autonomous decisions

- **Look for the bar at other sizes, instead of only weakening the message.** The measurements leave a wide gap between right and wrong.
- **The event `problem_ended` is built** but left for the owner to approve, with the text.
