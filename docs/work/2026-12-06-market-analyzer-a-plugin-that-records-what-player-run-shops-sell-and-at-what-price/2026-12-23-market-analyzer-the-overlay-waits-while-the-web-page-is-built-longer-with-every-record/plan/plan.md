# Plan

1. **Tests first,** `tests/test_market_names.py`, seen failing: criteria 1 to 5. The queries of before stand in the test as they were, and the store is compared with them after every step of a random run with fixed seeds.
2. `MA/names.py`: `Name` (one entry, and how two become one) and `Names` (the older ones summed up, the newest 100, how many).
3. `MA/store.py`: the indexes, `_known` (reads, or reads anew), `write`, `items`, `counts`, `listing_count`, `listings`, `_had`, `identity`, `last_seen`.
4. `MA/main.py`: `open` asks for the counts once, so that the names are read before the first drawing. Nothing else in that file.
   Tests that change: `test_market_two_values.py` compares tables and columns, no indexes; `test_market_analyzer.py` fills the database behind the store's back and now says so.
5. Measure again; the numbers go into the spec's table.
6. Design document, release note, `check-rules`, `tcw validate`, the Market Analyzer's tests, the whole run and the timing tests.
