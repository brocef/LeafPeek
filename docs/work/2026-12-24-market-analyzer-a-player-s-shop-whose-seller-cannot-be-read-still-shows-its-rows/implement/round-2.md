# Implement round 2

After the code review of b930959e, by the orchestrator:

1. **A row that waits never replaces a newer reading** (`remembered.py`, `take`). A row seen sold while the bar was covered went back to its older price once the bar read again. The test failed first.
2. **The column of prices is headed "Price"** in a shop whose seller is not read, and no longer "Recorded" above "nothing is recorded".
3. The spec of the covered rows says which rows a row brings back, as the code has done since round 1.

Left for later: all shops without a seller share one key for the piece that a player sets in a row (`page.py`, `_settle`). A piece set in one stands in the next one's same item and slot too, and is lost once the seller reads.
