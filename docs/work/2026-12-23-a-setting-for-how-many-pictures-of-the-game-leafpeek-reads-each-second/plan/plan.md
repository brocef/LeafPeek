# Plan: a setting for how many pictures of the game LeafPeek reads each second

Each step's tests are in the new file `tests/test_picture_rate.py`.

1. **The low end** (criteria 6 and 7). `leafpeek/engine/state.py`: `IN_A_ROW`, and when the picture before was taken. `leafpeek/helpers/deaths.py`: the same limit.
   Done when `tests/test_state.py` and `tests/test_helpers.py` still pass.
2. **The input's pace** (criteria 3 and 4). `leafpeek/engine/inputs.py`: `BROWSER_RATE`, `FrameInput.usual_rate` and `set_rate`, and `LocalCapture` with them.
   `leafpeek/frames/clips.py`: `Clips` passes both on.
3. **The setting** (criteria 1, 2, 3 and 5). `leafpeek/host/settings.yaml`: the declaration. `leafpeek/host/host.py`: its default is the host's own, it is left out where nothing
   can keep it, and the input is told at the start and after a change. `leafpeek/host/driven.py`: the usual number of a driven host. `tests/test_settings.py` and
   `tests/test_host_settings.py`: their lists of settings.
4. **Records:** the capabilities in `capabilities.yaml`.

5. **The review's findings** (round 2; criteria 7 to 11). `leafpeek/helpers/deaths.py`, `leafpeek/plugins/market_analyzer/visits.py`, `leafpeek/host/settings.py` with
   `host.py` (`auto` in the file), and `leafpeek/tools/following.py`, `read.py` and `events.py`.

## Documentation Sync

- `docs/design.md`: 5.5 (Frame rates), 6.1, 7.3, 8.3, 12.5 (Settings) and question 2 of section 18.
- `docs/displays.md`: where the setting exists, and what a program that drives a host must do.
- `docs/recordings.md`: the size of a recording. `README.md`: the setting. A release note.
- Not changed: `docs/compatibility.md`, whose rate is the browser share's and stays; `docs/plugins.md` and `examples/`, which name no rate.

No source of the web app changes, so it is not built again.

## Verification

- Each part of the change is taken out in turn, and its test is seen to fail.
- The kept recording is read at 4, 2 and 1 pictures a second, before and after step 1.
- Not checked by a test: the real game at 5 a second. That is the owner's, in QA.
