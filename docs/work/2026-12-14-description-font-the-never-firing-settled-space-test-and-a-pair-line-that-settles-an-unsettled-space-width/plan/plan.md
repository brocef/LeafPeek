# Plan: the never-firing settled-space test, and a pair line that settles a guessed space width

1. Add a comment above `_changed`'s settled-space check, saying why it cannot fire and why it stays (D1).
2. Correct `learn`'s docstring (D2).
3. Run `tests/test_description_font.py`, `leafpeek check-rules leafpeek/` and `tcw validate`, and commit this item on its own.
