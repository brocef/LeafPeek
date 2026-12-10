# Plan: a huge number in overlay.json, or lists nested too deep in a file LeafPeek reads, no longer stop it

Follows the spec (`../spec/spec.md`); criteria are numbered as there, and `NESTED`, `TOO_DEEP` and `ITSELF` are defined
there. The plan assumes the recommended answers to both open questions (refuse a value that holds itself; leave the
repeated-alias case to a separate item). If the first is answered no, step 2 drops the `holds itself` half of the walk
and criterion 4, and the second half of criterion 6.

Every test lives in `tmp_path` or makes no file at all: the guard in `tests/conftest.py` refuses any write in the home
folder outside the repository. `make` in `tests/test_host_settings.py` already puts the LeafPeek folder under
`tmp_path`.

For each new test, the implementer runs it once before changing the code and records in the implement round how it
failed (`RecursionError`, `OverflowError`, `ValueError`, or a failed assertion). A test that passes before the change is
wrong, except the guard of criterion 3, which is recorded as passing before and after.

Steps 1, 3 and 4 touch different files from step 2 and from each other, so their order does not matter; step 2 is the
only one with real logic and comes after the simple ones so that a failure in the suite points at it alone.

## Step 1. overlay.json (criteria 8, 9)

`leafpeek/host/screen.py`:
- `old_values` (`:42-45`): `except (OSError, ValueError, RecursionError):`.
- `Screen._read` (`:106`): add `OverflowError` and `RecursionError` to the tuple; keep the comment, adding "or too large
  or too deep to read".

Tests:
- `tests/test_host.py`, `test_a_damaged_file_of_places_is_ignored` (`:296-299`): add to its `parametrize` list the two
  texts of criterion 8. Build the deep one with an expression in the list (`'{"places": ' + "[" * 200_000 + "]" *
  200_000 + "}"`), and give the list `ids` or leave pytest's own; a 400,000-letter id is unreadable, so add
  `ids=` for the whole list: 8 entries, one for each of the 6 texts already there and the 2 new ones (`"empty"`,
  `"list"`, … , `"huge place"`, `"too deep"`).
- `tests/test_run.py`: `test_a_damaged_overlay_json_gives_no_first_values(tmp_path)`: write
  `"[" * 200_000 + "]" * 200_000` to `tmp_path / "overlay.json"`; `assert old_values(tmp_path / "overlay.json") == {}`
  (import `old_values` from `leafpeek.host.screen`).

Done when: both fail before the change (`OverflowError`, `RecursionError`, `RecursionError`) and pass after;
`.venv/bin/pytest tests/test_host.py tests/test_run.py` passes.

## Step 2. Settings files and declarations (criteria 1-7)

`leafpeek/host/settings.py`:
- Beside `LONGEST_DESCRIPTION` and the other limits at the top, `DEEPEST = 100` with the comment: "the deepest a settings
  file's lists and mappings may be nested, its own top mapping counted: far deeper than any file a player writes, and
  well under what PyYAML can write back (about 330), however deep in the stack it is written".
- After `_too_long` (`:61-83`), `_shape(value: Any) -> str | None`, with a plain-language docstring. Contract:
  - Returns `None`, `f"lists or mappings nested more than {DEEPEST} deep"`, or `"a list or mapping that holds itself"`.
  - Containers are `dict` (its names and its values), `list`, `set`, `tuple`, `frozenset`. Anything else is a leaf of
    depth 0; a container's depth is 1 plus the deepest of what it holds (an empty one is 1).
  - No recursion: an explicit stack of `(container, iterator over its children)` frames, so that a 60,000-deep value
    does not exhaust Python's stack.
  - `finished: dict[int, tuple[object, int]]`, the depth of each container already walked, by `id`, holding the
    container itself so that its id cannot be reused during the walk. A child found there is not walked again: its
    depth is taken from there. This is what keeps repeated aliases (criterion 2) to one visit per distinct container.
  - `walking: set[int]`, the ids of the containers on the current way down (each of them is held by a frame on the stack,
    so their ids cannot be reused either). A child whose id is in `walking` means the value holds itself: return at once.
  - When any depth exceeds `DEEPEST`, return at once (no need to finish the walk).
  - It does not use `.items()` pairs or any other object made during the walk as a container to remember (the defect of
    `_too_long` in 17dedbd's review round 2): a dict's children are `[*d.keys(), *d.values()]`.
- `parse` (`:267-290`): add `except RecursionError: return None, f"it has a value that cannot be read (lists or
  mappings nested more than {DEEPEST} deep)"` after the `ValueError` branch, with a comment that PyYAML reads by calling
  itself once or more for each level. After the `_too_long` check (`:284-285`):
  `if reason := _shape(found): return None, f"it has a value that cannot be read ({reason})"`.
- `_declaration`, after the `_too_long` check (`:155-156`):
  `if reason := _shape(dict(entry)): raise ValueError(f"it holds {reason}")`, under the same comment (before anything
  below writes a part of it into a message).

`tests/test_settings.py`, after `test_a_whole_number_too_long_to_write_while_running_keeps_the_values_it_had` (`:322`),
with module constants `TOO_DEEP`, `ITSELF` and a helper `nested(n)` returning `NESTED`'s text:
- `test_a_file_nested_too_deep_cannot_be_read(tmp_path, text)` (criterion 1), parametrized over the four texts with ids
  `"101 deep"`, `"too deep for PyYAML"`, `"mappings"`, `"alias chain"`. Body as
  `test_a_whole_number_too_long_to_write_makes_the_file_unreadable` (`:302-311`), with `TOO_DEEP`.
  Fail before: assertion (three texts), `RecursionError` (5000).
- `test_repeated_aliases_too_deep_are_refused_quickly` (criterion 2). Fail before: assertion (`parse` gives a mapping).
- `test_a_file_100_deep_is_read_and_written_back` (criterion 3, the guard): `parse(nested(99).encode())[0]["a"]` is the
  99-deep list; `plugin_file(tmp_path)`, `write(file, nested(99))`, `file.open() == []`, and
  `settings.parse(file.path.read_bytes())[0]["a"] == settings.parse(nested(99).encode())[0]["a"]`. Passes before.
- `test_a_value_that_holds_itself_cannot_be_read(tmp_path, text)` (criterion 4), parametrized over the three texts.
  Fail before: assertion (two), `ValueError` (the third).
- `test_a_file_nested_too_deep_while_running_keeps_the_values_it_had(tmp_path)` (criterion 5): as `:322-336`, changing
  the file to its own text plus `nested(400)`; then `file.set("shown_rows", 3)` returns without raising, and
  `list(tmp_path.glob("**/tester.broken-*.yaml"))` has one file. Fail before: assertion (the check gives `({}, [])`).
- `test_a_declaration_nested_too_deep_or_holding_itself_is_left_out(default, why)` (criterion 7), parametrized over the
  three defaults (built in the test body from an id, so that the parametrize list holds no 60,000-deep list) and their
  problems. Fail before: assertion, `RecursionError`, assertion.

`tests/test_host_settings.py`, beside `test_a_number_too_large_for_a_float_in_the_core_s_file_does_not_stop_the_host`:
- `test_a_core_file_nested_too_deep_or_holding_itself_does_not_stop_the_host(tmp_path, text, why)` (criterion 6),
  parametrized over (`nested(400)` text, `TOO_DEEP`) and (`"text_size: &x [*x]\n"`, `ITSELF`): `write(tmp_path, "core",
  text)`, `host = make(tmp_path, local=True)`, the message is in `host.view()["notice"]`, and
  `host.view()["settings"]["text_size"] == 1.0`. The host is not started. Fail before: `RecursionError`, `ValueError`.

Done when: every test above fails before as recorded and passes after; `.venv/bin/pytest tests/test_settings.py
tests/test_host_settings.py` passes (the whole-number tests of 17dedbd keep their reason, since `_too_long` runs first).

## Step 3. The items seen (criterion 10)

`leafpeek/tables/seen.py:49`: `except (ValueError, KeyError, TypeError, RecursionError):`.

`tests/test_items.py`, beside `:73-78`: `test_a_list_nested_too_deep_is_kept_and_a_new_one_begun(tmp_path)`, the same
body with `seen.json` holding `"[" * 200_000 + "]" * 200_000`. Fails before with `RecursionError`.

Done when: `.venv/bin/pytest tests/test_items.py` passes.

## Step 4. The Progression Tracker's kept session (criterion 11)

`leafpeek/plugins/progression_tracker/main.py:139`: `except (OSError, ValueError, KeyError, TypeError, RecursionError):`.

`tests/test_progression_tracker.py`: `test_a_kept_session_nested_too_deep_is_ignored(tmp_path)`: write
`"[" * 200_000 + "]" * 200_000` to `tmp_path / "current.json"`; `player = Player(tmp_path)`; `"kept from before" not in
player.tracker.notice` and `player.tracker.session is None`. Fails before with `RecursionError`.

Done when: `.venv/bin/pytest tests/test_progression_tracker.py` passes.

## Step 5. Documentation Sync

The project declares no Documentation Sync entries (`tcw work docs` says none; neither `CLAUDE.md` nor `AGENTS.md` has
the section). No capability record changes (`capabilities.yaml` declares none). `docs/plugins.md` describes what makes a
settings file or a declaration unreadable, so:
- `docs/plugins.md:71-72`: the list in brackets becomes "a YAML mistake, or a value YAML cannot build, such as the date
  `2024-02-30` or a whole number of more than 4300 digits, however it is written, or lists nested more than 100 deep, or a
  list that holds itself".
- `docs/plugins.md:91-92`: "(a declaration holding a whole number of more than 4300 digits anywhere is one)" becomes
  "(a declaration holding, anywhere, a whole number of more than 4300 digits, lists nested more than 100 deep or a list
  that holds itself is one)".
- `docs/design.md` already says a damaged settings file is reported and never stops LeafPeek: no change. The overlay's
  places, `seen.json` and `current.json` have no documented behaviour for damage beyond "ignored" or "kept aside", which
  this item keeps.

Done when: the two sentences read as above.

## Step 6. Checks

`.venv/bin/pytest` (whole suite), `.venv/bin/leafpeek check-rules leafpeek/` (exit 0) and `tcw validate` (clean)
(criterion 12).

## Verification (what the tests cannot check)

- That 100 is enough room below PyYAML's writer when the host writes from deep in its stack (a display's change, on the
  host's thread). The guard of criterion 3 writes at the test's stack depth only. The implementer also runs, once, a
  host started with `make(tmp_path, local=True)` and `host.start()`, sends a `setting` change for the core while
  `settings/core.yaml` holds an undeclared name nested 100 deep, and records that the file was written; this is
  recorded in the implement round, not left as a test, since it measures the stack rather than a behaviour.
- The QA plan (comment `20261210T145130Z`) has the owner start `leafpeek run` with each damaged file.

## Changes after plan review 1

From the review comment of 2026-12-10 (`20261210T145708Z`), made in implement round 1:

1. The spec's figures for how deep Python's JSON reader goes (about 58,000; 200,000 brackets failing at any stack depth)
   are for Python 3.14, the virtual environment's. `pyproject.toml` also allows 3.11, where the reader stops at about
   1,000. The spec now names the version in Problem item 2 and in Risks; 200,000 brackets fail with either, so no test
   changes.
2. Step 1's `ids=` list has 8 entries, the 6 texts already there and the 2 new ones (step 1 above now says so).

Found while implementing (implement round 1):

3. Criterion 2's test compares `found` and `why` one at a time rather than the pair with `(None, TOO_DEEP)`. Compared as a
   pair, pytest, on the failure before the change, tries to describe the whole mapping of repeated aliases and the test
   never ends (seen: stopped after two minutes). The test now fails before the change with a short assertion.
4. Criterion 4's third text (`"scale: &x [*x]\n"`) fails before the change at the test's first line (`parse` reads it, an
   assertion), not with `open()`'s `ValueError`, which the test reaches only once `parse` is right. The `ValueError`
   is seen instead in criterion 6's second case (`text_size: &x [*x]` in the core's file), which fails before the change
   with `ValueError: Circular reference detected`.
