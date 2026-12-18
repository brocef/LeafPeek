# Plan: design section 14.1 forbids the game's JPEG screenshots in tests

1. Search `tests/` and the tracked files for a JPEG. If a test used one, this item would stop and be reported.
2. Change section 14.1's bullet, and section 10's sentence on templates.
3. Add a dated line to section 19.
4. `tcw validate`.
