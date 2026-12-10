# Plan: an overlay.json that cannot be opened or is damaged is set aside or left alone, not written over

Spec: `../spec/spec.md`. Files changed: `leafpeek/host/screen.py`, `tests/test_host.py`,
`docs/capabilities/tools/overlay/description.md`. Nothing else (in particular not `leafpeek/builtin/player_shop.py` or
`leafpeek/engine/glyphs.py`, which other items are changing). Line numbers are from commit d73b861.

## Step 1 — the tests (they fail)

File: `tests/test_host.py`. No new imports are needed (`json`, `pytest`, `Text`, `flat`, `find`, `handle`, `plugin`,
`Display` are already there). Add a small helper after `handle` (`:231-232`):

```python
def shown(screen, part):
    """Whether some text of the first drawing contains `part`."""
    return any(part in (getattr(s, "text", None) or "") for s in flat(screen.now(picture=(1366, 768))))
```

1. Replace `test_a_damaged_file_of_places_is_ignored` (`:296-303`) by one with the same `parametrize` texts and ids and
   one more parameter, whether the file is damaged:

   ```python
   @pytest.mark.parametrize("text, damaged", [("", True), ("[]", True), ('{"One": 5}', True),
                                              ('{"text_size": 1, "places": {"1366x768": {"One": ["a", 1]}}}', True),
                                              ('{"text_size": NaN, "places": {}}', False), ('{"text_size": "big", "places": {}}', False),
                                              ('{"places": {"1366x768": {"One": [1' + "0" * 400 + ', 1]}}}', True),  # too large for a float
                                              ('{"places": ' + "[" * 200_000 + "]" * 200_000 + "}", True)],  # nested too deep for Python's JSON reader
                            ids=["empty", "list", "no places", "a place of text", "not a number", "size of text", "huge place", "too deep"])
   def test_a_damaged_file_of_places_is_set_aside_and_a_new_one_begun(tmp_path, caplog, text, damaged):
       """Criteria 1 and 5."""
       (tmp_path / "overlay.json").write_text(text)
       screen = Display([plugin("One", [[("hello",)]])], tmp_path / "overlay.json")
       assert find(screen, "hello")
       if not damaged:  # readable places, whatever the text size: never moved
           assert not list(tmp_path.glob("*-damaged*")) and not shown(screen, "could not")
           return
       assert (tmp_path / "overlay-damaged.json").read_text() == text
       assert shown(screen, "overlay-damaged.json") and "kept as overlay-damaged.json" in caplog.text
       handle(screen, 1).dragged(100, 50, True)
       assert "1366x768" in json.loads((tmp_path / "overlay.json").read_text())["places"]
       assert (tmp_path / "overlay-damaged.json").read_text() == text
   ```

   (`shown` calls `screen.now` again; the report stays for 10 seconds, so it is still there.)

2. After it:

   ```python
   def test_a_second_damaged_file_of_places_does_not_replace_the_first(tmp_path):
       """Criterion 2."""
       (tmp_path / "overlay-damaged.json").write_text("first")
       (tmp_path / "overlay.json").write_text("second")
       Display([plugin("One", [])], tmp_path / "overlay.json")
       assert (tmp_path / "overlay-damaged.json").read_text() == "first" and (tmp_path / "overlay-damaged-2.json").read_text() == "second"


   def test_a_file_of_places_that_cannot_be_opened_is_not_written_over(tmp_path, caplog):
       """Criteria 3 and 5. Write-only, so that the old code's read fails and its write succeeds."""
       kept = tmp_path / "overlay.json"
       kept.write_text(json.dumps({"text_size": 1, "capture_delay": 0, "places": {"1366x768": {"One": [5, 5]}}}))
       before = kept.read_bytes()
       kept.chmod(0o200)
       try:
           try:
               kept.read_bytes()
           except PermissionError:
               pass
           else:
               pytest.skip("this user can read a file with no read permission (root), so the error cannot be made")
           screen = Display([plugin("One", [[("Go", "go")]])], kept)
           assert shown(screen, "could not be opened") and "could not be opened" in caplog.text
           handle(screen, 1).dragged(100, 50, True)
           screen.press("+")
       finally:
           kept.chmod(0o600)
       assert kept.read_bytes() == before and not list(tmp_path.glob("*-damaged*"))


   def test_a_damaged_file_of_places_that_cannot_be_moved_aside_is_not_written_over(tmp_path, caplog, monkeypatch):
       """Criteria 4 and 5."""
       def refuse(path):
           raise PermissionError(13, "Permission denied")
       monkeypatch.setattr("leafpeek.host.screen.set_aside", refuse)
       (tmp_path / "overlay.json").write_text("not json")
       screen = Display([plugin("One", [[("Go", "go")]])], tmp_path / "overlay.json")
       assert shown(screen, "could not be read or moved aside") and "could not be read or moved aside" in caplog.text
       handle(screen, 1).dragged(100, 50, True)
       assert (tmp_path / "overlay.json").read_text() == "not json"
   ```

Done when: `.venv/bin/pytest tests/test_host.py -k "file_of_places"` fails in every damaged case of the first test (no
`overlay-damaged.json`), in the second (no `overlay-damaged.json`), in the third (no message shown) and in the fourth
(`monkeypatch.setattr` fails, as `leafpeek.host.screen` has no `set_aside` yet). The "not a number" and "size of text"
cases pass already; they guard against moving a readable file. Do not commit failing tests; go straight on to step 2.

## Step 2 — only a missing file means "none"; a damaged one is set aside; otherwise nothing is written

File: `leafpeek/host/screen.py`.

1. Imports: add `from leafpeek.plugin import set_aside` after `from leafpeek.overlay import Button, Shape, Text` (`:22`),
   keeping the `leafpeek` imports in alphabetical order.
2. In `__init__`, just before `self._saved = self._read()` (`:95`), add
   `self._writes = True  # False when overlay.json could not be opened, or was damaged and could not be moved aside, so it must not be written over`.
   `self._reports` (`:86`) is already made above it, which `_read` now uses.
3. Replace `_read` (`:101-109`) with:

   ```python
       def _read(self) -> dict[str, dict[str, tuple[float, float]]]:
           """The places for each size of the picture. Only a missing file means there are none yet. A file that cannot be opened
           is left alone and not written this run, and a damaged one is set aside, so that the player's places are never written
           over; either is logged and shown."""
           if not self._file:
               return {}
           try:
               data = self._file.read_bytes()
           except FileNotFoundError:  # there is none yet
               return {}
           except OSError as error:  # there, but it cannot be opened (no permission, say): what it holds is not known
               self._writes = False
               return self._tell(f"{self._file.name} could not be opened ({error.strerror or error}); the overlay's places are not saved this run")
           try:
               saved = json.loads(data.decode("utf-8"))
               return {size: {group: (float(x), float(y)) for group, (x, y) in groups.items()} for size, groups in saved["places"].items()}
           # damaged: not UTF-8 or not JSON, or not the shape this writes (no "places", a place that is not two numbers), a place too
           # large for a float (OverflowError), or nesting too deep for Python's JSON reader (RecursionError)
           except (ValueError, TypeError, AttributeError, KeyError, OverflowError, RecursionError):
               pass
           try:
               moved = set_aside(self._file)
           except OSError as error:
               self._writes = False
               return self._tell(f"{self._file.name} could not be read or moved aside ({error.strerror or error}); the overlay's places are not saved this run")
           return self._tell(f"{self._file.name} could not be read; it is kept as {moved.name} and a new one is begun")

       def _tell(self, text: str) -> dict[str, dict[str, tuple[float, float]]]:
           """Logs what happened to the file of places, and shows it on the overlay for a while; there are no places."""
           log.warning("%s (in %s)", text, self._file.parent)
           self._reports.put(text)
           return {}
   ```

4. In `_save` (`:111-119`), change `if self._file:` to `if self._file and self._writes:  # never over a file that could
   not be read and was not moved aside`.

Done when: `.venv/bin/pytest tests/test_host.py tests/test_run.py tests/test_settings_window.py` passes, including all of
step 1's tests. (`tests/test_run.py:49-53` writes an `overlay.json` with no `"places"`; it is now moved aside in its
`tmp_path`, and the test still passes, as it checks only `core.yaml`.)

## Step 3 — the capability description

File: `docs/capabilities/tools/overlay/description.md`. After the sentence ending "…and a Hide button that hides every
drawing at once." add:

"Where I drag the toolbar, the panels and the settings window is kept in `overlay.json` in the LeafPeek folder, for each
size of the game's picture. If that file is damaged, it is kept beside it as `overlay-damaged.json` and a new one is
begun; if it cannot be opened at all, or is damaged and cannot be moved aside, it is left as it is and where I drag things
is not saved until LeafPeek starts again. Either way the overlay says so for 10 seconds, and so does the log."

Done when: `tcw validate` is clean.

## Documentation Sync

`tcw work docs` reports no `work.documentation` entries; the agent guide (`CLAUDE.md`) asks for three things:

- **The capabilities ledger** (`docs/capabilities/`): step 3 changes `tools/overlay`, as `capabilities.yaml` declares.
- **`docs/design.md`, when a decision changes**: checked; it does not describe `overlay.json`'s handling (only names the
  file, `:1202`), so no change.
- **The taxonomy** (`docs/taxonomy/`): no new or changed terms.

## Verification

Run before handing over: `.venv/bin/pytest` (whole suite), `.venv/bin/leafpeek check-rules leafpeek/` (must exit 0), and
`tcw validate`.

Not checked by the tests: how the report looks on the real overlay on the Mac (its length beside the toolbar), and a
real `leafpeek run` with a damaged or write-only `overlay.json`. Both are in the QA plan (scenarios 1 and 2), done by the
project owner at the end.
