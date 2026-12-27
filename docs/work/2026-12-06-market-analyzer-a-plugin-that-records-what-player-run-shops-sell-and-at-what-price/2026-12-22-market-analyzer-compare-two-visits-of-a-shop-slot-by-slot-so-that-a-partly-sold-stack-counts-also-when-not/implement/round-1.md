# Implement round 1

Built on Windows, on the branch `slot-by-slot` (a44b5e74), as the spec now says.

- `slot_sales.py` compares two visits place by place. What each place surely showed is kept in the new table `places`; no old row is touched.
- A record of an older LeafPeek knows no places and is compared by its rows, as before.
- With two LeafPeeks on one database, what the other one has counted at the same time is left out.
- **Checks:** Mac 20,260 passed, 259 skipped, timing 153 passed. Windows 19,857 passed, 647 skipped, timing 151 passed. `check-rules` and `tcw validate` are clean.
- No new package, and nothing in `leafpeek/platform/` or `web/` changed.
