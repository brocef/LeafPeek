---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-19 (autonomous run)"
---
# Review round 1

## How it was checked

- **The orchestrator,** who did not write it, read the spec, the letters and the tests. No second reviewer.
- **The 495 pictures from Chrome on Windows,** every value of every built-in reader, with and without the new letters: 32 pictures differ, all by something newly read (9 times a seller, 22 times a title, 1 row), nothing lost or changed. The five different lines were compared with their pictures by eye: all right.
- **Full test suite** on the Mac at 675c9c2e, with main merged in: 7587 passed, 151 skipped, exit code 0.
- Nothing under `leafpeek/platform/` and no dependency changed.

## Findings

None to fix. **Accepted:**

- **Item messages:** on Windows, light behind an "i" can no longer make it a "j", as the "j" is one column wider. Such a line gives the right item or nothing. Before, it was misread and put right.
  This is stricter, and a new test holds it.
- **"^":** the top of an "A" looks like it when the rows below are hidden by exactly the background's colour. This is the known limit of titles; the pointer's hand does not do it.
- "[" and "?" stay unread, as no picture shows them.

## Acceptance criteria

All met, by the builder's figures: in 2,298 own captures 46 shop readings gained something and nothing else changed, and the hand over the real titles and sellers gave no other or shorter text.

## Autonomous decisions

- **"$", "]", "^" and "}" were learned from one title each,** with Windows' own drawing as the second witness. The rule is in the design, for this font alone. A sign that no capture shows is not learned.
