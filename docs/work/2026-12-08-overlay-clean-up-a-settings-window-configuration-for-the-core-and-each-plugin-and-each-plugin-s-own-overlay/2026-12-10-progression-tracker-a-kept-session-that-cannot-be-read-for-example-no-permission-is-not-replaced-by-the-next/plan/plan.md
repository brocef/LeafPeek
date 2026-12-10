# Plan: a kept session that cannot be opened is not replaced by the next save

Spec: `../spec/spec.md`. Files changed: `leafpeek/plugins/progression_tracker/main.py`,
`tests/test_progression_tracker.py`, `docs/capabilities/plugins/progression-tracker/description.md`. Nothing else.
Line numbers are from commit b41fdd8.

## Step 1 — the test for a kept session that cannot be opened (fails)

File: `tests/test_progression_tracker.py` (no new imports). Add, after
`test_a_kept_session_that_cannot_be_moved_aside_is_not_written_over` (`:333-348`):

```python
def test_a_kept_session_that_cannot_be_opened_is_not_written_over(tmp_path):
    kept = tmp_path / "current.json"
    kept.write_text(json.dumps(KEPT))
    before = kept.read_bytes()
    kept.chmod(0)
    try:
        kept.read_bytes()
    except PermissionError:
        pass
    else:
        kept.chmod(0o600)
        pytest.skip("this user can read a file with no permissions (root), so the error cannot be made")
    try:
        player = Player(tmp_path)
        assert player.tracker.session is None
        assert "could not be opened" in player.tracker.notice and "not written over" in player.tracker.notice
        player.press("Start session")
        player.after(20, exp=10)
        player.press("Pause")
        player.press("End")
        player.after(5)
        player.rows()
    finally:
        kept.chmod(0o600)
    assert kept.read_bytes() == before
    assert not list(tmp_path.glob("current-damaged*"))
    assert saved(tmp_path)[0]["exp"] == 10  # the ended session is still added to the file of sessions
```

`KEPT` is the valid kept session already defined in this file (used by the wrong-value tests at `:302`).

Done when: `.venv/bin/pytest tests/test_progression_tracker.py -k cannot_be_opened` fails on the notice assertion
(the notice is `''`). This is criterion 1 failing before its change. Do not commit a failing test; go straight on to
step 2.

## Step 2 — only a missing file means "none"

File: `leafpeek/plugins/progression_tracker/main.py`, `Tracker.open` (`:171-176`). Replace

```python
        except OSError:  # there is none
            return
```

with

```python
        except FileNotFoundError:  # there is none
            return
        except OSError as error:  # there, but it cannot be opened (no permission, say): what it holds is not known
            self._keeps = False
            self.notice = f"the kept session could not be opened ({error.strerror or error}); it is not written over this run"
            return
```

Update the comment on `self._keeps` (`:169`) to: `# False when current.json could not be opened, or was damaged and
could not be moved aside, so it must not be written over`.

Done when: step 1's test passes, and `.venv/bin/pytest tests/test_progression_tracker.py` passes.

## Step 3 — the panel shows the notice before a session is started

Test first, in `tests/test_progression_tracker.py`, after step 1's test:

```python
def test_the_panel_says_why_before_a_session_is_started(tmp_path):
    empty = tmp_path / "empty"
    empty.mkdir()
    player = Player(empty)
    assert player.tracker.notice == "" and player.text() == "Start session"
    (tmp_path / "current.json").write_bytes(b'{"started": "\xff"}')  # \xff never appears in UTF-8
    text = Player(tmp_path).text()
    assert "Start session" in text and "current-damaged.json" in text
```

Run it: it fails on the second `assert` (the text is just `Start session`).

Then in `main.py`, `Tracker.rows` (`:267-268`), replace

```python
            return [Row(Button("Start session", self.start))]
```

with

```python
            return [Row(Button("Start session", self.start)), *([Row(self.notice, colour=RED)] if self.notice else [])]
```

Done when: this test passes, and the whole suite passes (`.venv/bin/pytest`); in particular the existing checks that the
panel is exactly `Start session` (`tests/test_progression_tracker.py:215`, `:222`, and `tests/test_host_process.py:64`,
`:137`, which compare only buttons) still hold, since the notice is empty there.

## Documentation Sync

`AGENTS.md`/`CLAUDE.md` define no Documentation Sync entries and `tcw work docs` reports none. The design document has
nothing on the kept session's file handling (checked: no mention of `current.json` in `docs/design.md`). The one
document to change is the capability this item declares changed:

**Step 4.** File: `docs/capabilities/plugins/progression-tracker/description.md`. Replace its last sentence,
"A kept session that cannot be read is kept as `current-damaged.json` (never written over), and the panel says so.",
with: "A kept session that cannot be read is kept as `current-damaged.json` (never written over); one that cannot be
opened at all (no permission to read it, say) is left as it is and not saved over while LeafPeek runs. Either way the
panel says so as soon as LeafPeek starts."

Done when: `tcw validate` is clean.

## Checks before handing over

`.venv/bin/pytest` passes; `.venv/bin/leafpeek check-rules leafpeek/` exits 0; `tcw validate` is clean.

## Verification the tests cannot do

- The notice's look on the real overlay before Start session (a red line under the button, not cut off): QA plan
  scenarios 1 and 2, by the owner.
- Behaviour when run as root: the test skips there by design; not checked.

## Coverage

| Spec criterion | Step |
| --- | --- |
| 1 (cannot be opened: untouched, notice, ended session still saved) | 1, 2 |
| 2 (panel shows the notice before Start) | 3 |
| 3 (no file: nothing changes) | 3 (first part of its test) |
| 4 (suite, rules, validate) | Checks |
| 5 (capability text) | 4 |
