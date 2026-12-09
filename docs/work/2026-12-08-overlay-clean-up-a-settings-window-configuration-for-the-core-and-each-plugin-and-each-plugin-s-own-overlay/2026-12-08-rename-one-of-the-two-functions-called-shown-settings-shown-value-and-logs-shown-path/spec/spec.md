# Spec: rename `settings.shown(value)` to `settings.written(value)`

Part of the epic "Overlay clean-up" (the parent folder). Filed from plan review 1 of the settings window item. Both
functions it names now exist: the configuration item made `settings.shown` and the logs item made `logs.shown`; both
items are at qa.

## Capability changes

None. This renames a function inside the host; nothing a player, a plugin author or a display sees changes. No
taxonomy changes: neither function is named in `docs/taxonomy/` or `docs/capabilities/` (checked with
`grep -rn "shown(" docs/taxonomy docs/capabilities`, no output).

## Problem

Two modules of the host each define a function called `shown`, and they do different things:

- `leafpeek/host/settings.py:41-43`: `shown(value)` gives a setting's value as the player would write it, with text in
  double quotes (`json.dumps(value, ensure_ascii=False, default=str)`).
- `leafpeek/host/logs.py:45-48`: `shown(path)` gives a path with the home folder written as `~`.

Both take one argument and return text, so calling the wrong one does not fail: it writes the wrong text (a path in
double quotes with the full home folder, or a value without its quotes). `settings.py` also declares a plugin setting
called `shown` (`settings.py:29`, `ADDED = ("started", "shown")`, and `settings.py:181`), so inside that module the
word means two things already.

## Goals

1. Only one function in the host is called `shown`.
2. Every message that uses the renamed function reads exactly as before.

## Non-goals

- Renaming `logs.shown`. The settings one is renamed (see Design for why).
- Renaming the plugin setting `shown`; it is part of every plugin's settings file and of the plugin interface.
- Editing the records of finished stages of other items (their plans and implement rounds mention `logs.shown`, which
  stays true, and none mentions `settings.shown` by that name outside this item's own request).
- Any change to what the messages say.

## Design

**Which one.** `settings.shown` becomes `settings.written`. Reasons:

- It has six uses, all inside `settings.py`: the definition at :41 and five calls (:92, :100 twice, :119, :150); nothing
  outside the module calls it (`grep -rnE "(declared|settings)\.shown\b" leafpeek tests` finds nothing; `host.py:21`
  imports the module as `declared`, `tests/test_settings.py:9` and `tests/test_market_deals.py:10` import it, and none
  of them calls `shown`).
- `logs.shown` has 11 uses in 7 files (`leafpeek/host/logs.py:45, 151, 163`, `leafpeek/desktop.py:72`,
  `leafpeek/host/host.py:120` twice, `leafpeek/host/plugins.py:384, 483`, `leafpeek/host/targets.py:45`,
  `tests/test_logs.py:75` twice, `tests/test_plugins.py:311`), and the settings window and logs items' plans and
  implement rounds name it, so renaming it would make those records wrong.
- In `settings.py` the word `shown` is also a setting's name, which the rename removes as a second meaning.
- The function's own description is "A value as the player would write it", so `written` says what it gives.

`written` is not used as a name anywhere in `settings.py` today (it appears only in comments and docstrings:
:174, :187, :211, :261, :263, :287, :349, :374).

**What changes.**

- `leafpeek/host/settings.py`: `def shown(value: Any) -> str` becomes `def written(value: Any) -> str`, same body and
  docstring; the four lines that call it (:92, :100, :119, :150) call `written`.
- `tests/test_settings.py`: one new test that pins the name and what it gives (see criterion 3).

`tests/test_host_process.py:62` and `:135` define local functions called `shown(view)` inside tests; they are neither
of these two functions and are not touched.

**Order with the other settings.py item.** The item "Settings files: keep a number exactly as the player wrote it"
(`2026-12-08-settings-files-keep-a-number-exactly-…`) also changes `settings.py` (its lines 184-213 and the `File`
class). That item goes first; this one is blocked by it, and is done on top of its change. The two touch different
lines, so either order would merge, but one order keeps two implementers from working on the same file at once.

## Acceptance criteria

1. `grep -rnE "def shown\(" leafpeek` prints exactly one line, `leafpeek/host/logs.py:45`. (`leafpeek/tables/items.py:103`
   defines `shown_anywhere`, an unrelated name, which the `\(` leaves out.)
2. `grep -nE "\bshown\(" leafpeek/host/settings.py` prints nothing, and `grep -n "def written" leafpeek/host/settings.py`
   prints one line.
3. A new test in `tests/test_settings.py`, `test_a_value_is_written_as_the_player_would_write_it`, asserts
   `settings.written("red") == '"red"'`, `settings.written(7) == "7"`, `settings.written(None) == "null"`, and
   `not hasattr(settings, "shown")`.
4. The existing tests that check the messages built with the function still pass unchanged, in particular
   `tests/test_settings.py::test_a_problem_names_the_file_the_setting_the_value_and_what_is_allowed` and
   `test_the_written_text_has_a_comment_above_each_setting_and_reads_back_as_the_values`.
5. `.venv/bin/pytest` passes, `.venv/bin/leafpeek check-rules leafpeek/` exits 0, `tcw validate` is clean.

## Risks

- **A caller outside the module missed.** Low: the repository-wide sweep (`grep -rnE "\bshown\(" --include=*.py
  --include=*.md --include=*.yaml --include=*.js --include=*.html .`, leaving out `.venv` and `docs/work`) found only the
  uses listed above. A missed caller would fail at once with `AttributeError`, which criterion 5's full test run would
  show. Nothing in `examples/` or `leafpeek/plugins/` imports `leafpeek.host.settings` (`examples/web_page.py:7` imports only
  `leafpeek.host.web_page`); a plugin's interface is `leafpeek/plugin.py`, so plugins written elsewhere are not affected.
- **Clash with the other settings.py item.** Handled by the order above and a recorded blocker.
