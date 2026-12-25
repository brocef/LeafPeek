# Plan

1. `tests/test_host.py`: fifty sizes and a click leave no entry; one drag, drawn while it is held, leaves one. It fails first.
2. `leafpeek/host/screen.py`: look the places up without making them; the drag puts them under the size.
3. `tests/test_overlay.py`: an error 200 calls deep has five source lines read. It fails first (203 were read).
4. `leafpeek/overlay.py`: `extract_tb` with `limit=-5`.
5. The near tests, `check-rules` and `tcw validate`.
