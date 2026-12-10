# Spec: a kept session that cannot be opened is not replaced by the next save

Part of the epic `2026-12-08-overlay-clean-up-…`. Found by plan review 1 of the wrong-kind values item. Line numbers are
from commit b41fdd8 (the code is unchanged since 2d38a7d).

Words used here. The **kept session** is `current.json` in the Progression Tracker's folder: the running or paused
session, saved so that a crash or a restart does not lose it. **Opening** it fails with an `OSError` when the file is
there but cannot be read (no permission to read it, or it is a folder); it fails with `FileNotFoundError`, a kind of
`OSError`, only when there is no such file.

## Capability changes

Changed: `leafpeek.capabilities/plugins/progression-tracker`. Its description
(`docs/capabilities/plugins/progression-tracker/description.md:1`) says "A kept session that cannot be read is kept as
`current-damaged.json` (never written over), and the panel says so." That is true only of a file that opens but holds
something wrong. This item adds the file that cannot be opened at all: it is left where it is, untouched, and not saved
over while LeafPeek runs. It also makes "the panel says so" true before a session is started. Taxonomy: none.

## Problem

What happens now, from the code:

1. `Tracker.open` (`leafpeek/plugins/progression_tracker/main.py:171-187`) reads `current.json` and catches every
   `OSError` as "there is none" (`:175`), returning with `self._keeps` still `True` (set at `:169`) and no notice.
2. The next save, `_keep` (`:249-261`), writes `current.json.new` and moves it over `current.json` (`:256-257`). Moving a
   file over another needs only permission to change the folder, not to read the file, so the kept session is replaced.
   `_keep` runs on Pause (`:204`), on End (`:221`), on Close of a running session (`:213-214`), and every `SAVE_EVERY`
   seconds while a session runs (`:270-271`).
3. Reproduced with the virtual environment's Python: a valid kept session in `current.json` with its mode set to 000,
   then `Player(folder)`, Start session, 20 seconds with 10 EXP, Pause. The notice was `''`, no session was shown, and
   `current.json` afterwards held the new session (`"exp": 10`). The old one was gone.
4. The panel shows no notice before a session is started: with no session, `rows` returns only the Start session
   button (`:267-268`), and the notice row is added only further down (`:281`). So for the damaged files handled today
   (`:180-187`) the panel says nothing until the player clicks Start session.

`_write` (`:223-238`) already respects `_keeps`: when it is `False` it adds an ended session to `sessions.jsonl` but
does not delete `current.json` (`:235-236`). `_keep` returns early when `_keeps` is `False` (`:252-253`). So the existing
"cannot be moved aside" path (`:183-185`) already does everything this item needs once `open` takes it.

**Sweep.** Every `except OSError` in `leafpeek/` that follows a read was checked for "treated as missing, then written
over":

- `leafpeek/host/settings.py:387-393` (`read_values`): only reads; nothing is written from it. Not affected.
- `leafpeek/host/settings.py:494-500` (`File._read`) already treats only `FileNotFoundError` as none, and an unreadable
  file as damaged and not written over (`:502-504`).
- `leafpeek/host/screen.py:39-45` (`old_values`): only reads, for a first core settings file. Not affected.
- `leafpeek/host/screen.py:101-109` (`Screen._read`): any `OSError` (and any damage) gives empty places, and `_save`
  (`:111-119`) later writes `overlay.json` over the file it could not read. **Same kind of defect, out of scope here**
  (see Non-goals); it is to be filed as its own item.
- `leafpeek/tables/items.py:135`, `leafpeek/tables/seen.py:74`, `leafpeek/tools/tables.py:149` catch only
  `FileNotFoundError` (and `NotADirectoryError`). Not affected.

## Goals

1. Only `FileNotFoundError` on opening `current.json` means there is no kept session.
2. Any other `OSError` leaves `current.json` untouched for the rest of the run: not replaced, not moved aside, not
   deleted. A session the player starts still counts, and an ended one is still added to `sessions.jsonl`.
3. The notice says the kept session could not be opened, gives the system's reason, and says it is not written over
   this run.
4. The notice is on the panel from the start, before a session is started, for this case and for the damaged-file cases
   that already set a notice.

## Non-goals

- `overlay.json` being written over when it cannot be read or is damaged (`leafpeek/host/screen.py:101-119`). Same kind
  of defect, but another file, owner and capability; it gets its own item.
- Retrying the read later in the run, or saving the new session somewhere else while `current.json` is blocked. The
  session the player starts this run is not kept across a crash; that is already so for the "cannot be moved aside"
  case and stays so.
- Changing when the notice is cleared (Resume, End, a successful write, `:207`, `:220`, `:234`).
- Errors on writing `sessions.jsonl` or `current.json` (already shown as "could not save the session", `:240-243`).

## Design

In `Tracker.open`, split the first `except`:

- `except FileNotFoundError: return` — there is none, as now.
- `except OSError as error:` set `self._keeps = False` and
  `self.notice = f"the kept session could not be opened ({error.strerror or error}); it is not written over this run"`,
  then return. No session is loaded and `set_aside` is not called (the file's contents are unknown, and moving it is a
  change the player did not ask for).

In `Tracker.rows`, when there is no session, return the Start session row followed by the notice row in red when the
notice is not empty — the same `Row(self.notice, colour=RED)` used at `:281`. With an empty notice the panel is just the
Start session button, as now, so `player.text() == "Start session"` in existing tests still holds.

Capability description: replace its last sentence with one that names both cases (see the plan).

## Acceptance criteria

1. With a valid kept session in `current.json` whose mode is 000, after `Player(folder)`: `tracker.session is None`;
   `tracker.notice` contains `could not be opened` and `not written over`. Then Start session, 20 seconds with 10 EXP,
   Pause, End, 5 seconds, and `rows()`: once the mode is set back to 600, `current.json` holds exactly the bytes
   written at the start, no `current-damaged*.json` exists, and the first line of `sessions.jsonl` has `"exp": 10`.
   Test: `test_a_kept_session_that_cannot_be_opened_is_not_written_over`. It fails on b41fdd8 (the notice is empty and
   Pause replaces the file).
2. With a `current.json` that is not UTF-8 (the case already set aside), `Player(folder).text()` before any button is
   pressed contains `Start session` and `current-damaged.json`. Test:
   `test_the_panel_says_why_before_a_session_is_started`. It fails on b41fdd8 (the text is just `Start session`).
3. With no `current.json`, nothing changes: criterion 2's test first checks that `Player(empty folder).text()` is
   exactly `Start session` and its `tracker.notice` is `""`. (This part passes before and after; it guards the
   `FileNotFoundError` branch.)
4. `.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/` and `tcw validate` all pass.
5. The capability description says a kept session that cannot be opened is left untouched and not written over that
   run, and the panel says so.

## Risks

- **A test run as root.** Root can read a 000 file, so criterion 1's test cannot make the error. The test checks that
  the file is unreadable after `chmod(0)` and skips with a reason when it is not, rather than passing wrongly.
- **The test's own cleanup.** pytest removes `tmp_path` later; a 000 file in a writable folder can still be deleted,
  and the test sets the mode back to 600 before reading anyway. `tests/conftest.py` allows writes in `tmp_path`.
- **A file that is briefly unreadable** (another program holding it on another system) now stops saving for the whole
  run instead of losing the old session. That is the safer side, and the notice tells the player.
