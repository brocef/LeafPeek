# Plan: a picture sent again by the browser share never confirms a held value

1. Tests first (criteria 1 to 4) in `tests/test_state.py`, with a `Player.again()` that gives the last readings again,
   marked. See them fail on main.
2. `GameState.observe(..., again=False)`; `_judge` returns at once for a held change when `again`; the identity check does
   not take a name read in such a picture as the second reading (D3, D4).
3. `Observation.again`, `PushInput.submit(..., again=False)`, and the engine passing it on (D2). Test (criterion 5) in
   `tests/test_engine.py`.
4. `SharedInput` marks the picture (D1). Test (criterion 6) in `tests/test_browser_share.py`; the existing test that wraps
   `submit` passes the new keyword on.
5. Documents: design 7.2 (a bullet, and the sentence on what can still be accepted wrongly), section 19, `docs/displays.md`'s
   example, the two capabilities, and a release note.
6. Checks: the touched test files, then the full suite once for the piece, `check-rules`, `tcw validate`.
