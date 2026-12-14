`Finder.__init__` (`leafpeek/engine/find.py`) picks the pixels it compares first from the four rarest colours' first
pixels and five pixels spread evenly over the whole picture, then drops every one that its `only` mask does not count. With
a sparse mask most of the spread pixels land on pixels that do not count, so few checking points are left. The covered-dot
item's white-line search (a 16 x 224 picture in which only the line's 224 pixels and the mark's 3 count) was left with
just two, (15, 4) and (0, 0), and every place passing those two got a full comparison in a Python loop.

Found in the review of the covered-dot item (2026-12-13-descriptions-find-a-description-whose-dot-the-mouse-pointer-covers-...,
implement round 2, Codex finding 1). That item did not change `Finder`: on the pictures that made its search slow, the
places were true matches of the picture (all-white rows with CAN rows 15 below), so more checking points measured 647 ms
instead of 1,008 ms, still far over the limit. The item replaced the `Finder` with its own search instead.

The general change is still worth having for other sparse masks: take the spread points from the pixels that count
(for example `np.flatnonzero(only)` at evenly spaced indexes) rather than from the whole picture. It changes no result,
since every place is still compared in full at the end; only the cost changes. To do it: list every `Finder` built with an
`only` mask and how many checking points each keeps today, change `__init__`, and show on the recording-backed tests and
the owner's Mac recordings that every finder finds the same places, with timings before and after.

Related: `descriptions.py` now imports `_packed` from `find.py` to share the packed picture with `_dot`; if `_packed`
gains other users outside `find.py`, give it a public name.
