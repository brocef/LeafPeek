# Plan: search large frames faster

1. Tests in `tests/test_find.py` (or the finder's test file): the same places as an `np.nonzero` listing for equal scores,
   over MOST, empty, and a mask that is a view (criterion 2). The listing is a function of its own (`_listed`) so it can be
   compared directly.
2. `leafpeek/engine/find.py`: `_listed(mask)` with `cv2.findNonZero`, used in `Finder.near` (D1–D3).
3. Compare places and readings before and after on every browser picture in the data folder (criteria 1, 3). A scratch
   script; nothing written there.
4. Measure again (criterion 4).
5. Documents: design (where finding a browser's windows is described), section 19; no capability record changes.
6. The full suite, `check-rules`, `tcw validate`.
