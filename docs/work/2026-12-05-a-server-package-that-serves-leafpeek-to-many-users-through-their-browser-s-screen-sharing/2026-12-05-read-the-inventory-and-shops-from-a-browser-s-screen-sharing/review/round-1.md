---
verdict: accepted
judges: 1
---

# Review, round 1

Reviewed by a separate read-only agent (tcw:reviewer), which did not write the code. It ran every check itself; the
repository was unchanged by it (`git status --porcelain` hashed the same before and after, HEAD 8a32561). Its findings
were checked against the repository by the author before this round was written.

## Checks, run by the reviewer

- `.venv/bin/pytest -q`: 731 passed, 4 skipped, exit 0.
- `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

## Acceptance criteria

1. **Met.** The nine Chrome pictures read to every value listed (`test_chrome_s_pictures_of_an_inventory_and_a_shop_are_read`;
   `browser_check.read` on 030.png by hand).
2. **Met.** The reviewer's own run, at all four block starts and with buy-back compared, over every `sweatbottom-shop` frame
   with a window open (108) and every 8th `auto-session` frame: no value differs, except 28 slots named where the exact
   reading names nothing (the allowance the round disclosed). `own-shop-open` contributes nothing: the exact reader reads
   none of its 32 frames (the round did not say so). The author's full run used one block start per frame.
3. **Met.** The reviewer unpacked HEAD and read all 6,545 frames with both versions and all five built-in extensions
   (the author's baseline left out `gain_messages`): every value and area identical, once the new `browser=False` field is
   left out. This covers the reworked panel finding in `analyse`, which runs for every picture.
4. **Met as written.** All the named tests exist and pass. The test of a count under the hand covers one position only; see
   the separate finding below.
5. **Met.** 98 pictures, 32 × 32, each named by its fingerprint and in the table; the closest two different items are 34
   apart, the boar teeth 0 apart and left unnamed. Documents describe the store and the accepted limit.
6. **Met.** On a real Chrome picture the output lists named items with counts, the unnamed number, and shop rows.
7. **Met, with little room.** The reviewer measured 4.75 ms added (median of 8 runs; 4.94 ms between the fastest runs),
   the author 4.2 to 4.5 ms; the limit is 5 ms.
8. **Met.** `tests/test_browser_like.py` passes.
9. **Met.** As above.

## Capability records

All five in `capabilities.yaml` are present and describe what the code does: `reading/inventory`, `reading/shops`,
`reading/learned-items` (the early return in `learning.py`), `tools/items` (98 of 103), `tools/browser-check`.

## Findings that belong to this change

- **The design said the searches add "about 2 ms".** Accepted; fixed during this round: `docs/design.md` now says 4 to 5
  ms, with the measurements.
- **Implement round 1 states frame 596 backwards.** Accepted, checked in the comparison script (the exact reading is listed
  first): the exact frame read the tab "deco", and the browser copy read none. So the browser lost a value, which is the
  safe direction, and no reading was added. The round is left as written; this is the correction.
- **`own-shop-open` gives nothing to criterion 2.** Accepted as a gap in the round's account, not in the code: its frames
  are at a display mode the readers do not support.
- **The author's full run used one block start per frame, and the repository test does not compare buy-back.** Accepted;
  narrowed: the reviewer's four-start run with buy-back found no difference, so no code change.
- **The baseline left out `gain_messages`.** Accepted; the reviewer's own comparison includes it and matches.

## Findings that need a separate change

- **A count can be read short when the pointer's hand covers its next digit, on the Mac too.** Accepted and checked by
  running the reviewer's script: the Mac's exact reader, unchanged since HEAD, read 62 of 7,500 hand positions short
  (Red Potion 63 as 6, Mokbi 700 as 7 or 70, Orange Potion 100 as 1 or 10); the browser path 79, the extra ones where it
  names a slot the hand covers a little. No item was named wrongly. The hole is in the existing check for a partly hidden
  digit, so it was filed as `leafpeek.work/2026-12-06-never-read-a-count-short-when-the-pointer-s-hand-covers-its-next-digit`.

## Decision

Every criterion is met. The reviewer ended with DONE. Accepted.
