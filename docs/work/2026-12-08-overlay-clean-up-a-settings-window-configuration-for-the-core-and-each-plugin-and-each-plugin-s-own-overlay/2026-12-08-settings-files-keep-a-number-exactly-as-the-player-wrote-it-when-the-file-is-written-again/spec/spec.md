# Spec: settings files keep a number exactly as it was read when the file is written again

Part of the epic "Overlay clean-up" (the parent folder). Filed from review round 2 of the configuration item
(`2026-12-08-configuration-for-the-core-and-each-plugin-…/review/round-2.md:45-48`), which made `settings.py`.

## Capability changes

None to the records. The capability `host/settings` ("change the core's and each plugin's settings in a file LeafPeek
made for me …", `docs/capabilities/host/settings/description.md`) does not describe how numbers are written, and its
wording stays true. The player-visible change is a fix inside that capability: a number they typed, and a line LeafPeek
does not know, come back unchanged after LeafPeek writes the file. No taxonomy changes.

## Problem

LeafPeek writes a settings file again at start when a setting is missing (`leafpeek/host/settings.py:282-283`), when a
display changes a setting (`File.set`, `settings.py:314-319`, called from `leafpeek/host/host.py:226-230`), and when
the file was deleted (`settings.py:300-303`). Every write goes through `render` (`settings.py:199-213`), which writes
each value with `_line` (`settings.py:194-196`), which first passes it through `_short` (`settings.py:184-191`).
`_short` writes any number that is not whole with at most 12 significant digits (`float(f"{value:.12g}")`), unless the
shorter number would fail its own setting's checks.

That is meant for numbers LeafPeek worked out itself: the overlay's text size is the old size times a step
(`leafpeek/host/screen.py:162-163`), which gives numbers such as `0.7934999999999999`, and the text size kept in
`overlay.json` from before the settings files is passed in as a first value (`old_values`, `screen.py:39-55`, `host.py:41-42, 73`).
But `_short` is applied to every number, so:

1. A number the player typed with more than 12 significant digits is changed the next time the file is written for
   any reason: `0.123456789012349` becomes `0.123456789012`.
2. Values under `# Not a setting of this version; kept as it was:` (`settings.py:38, 206-212`) go through the same
   `_line` with no setting (`settings.py:210`), so they are shortened too, although the line above them says they are
   kept as they were.

Writing the full number would be exact: PyYAML writes a float with Python's `repr`, which is the shortest text that
reads back as the same number. Checked with the project's PyYAML: `0.123456789012349`, `0.7934999999999999`, `1e20`
(written `1.0e+20`), `1e-7` (`1.0e-07`) and `0.30000000000000004` each read back equal to what was written.

## Goals

1. A value read from the file, whether a setting of this version or not, is written back as the same value, with no
   digits dropped.
2. A declared default (written by the plugin's or the core's author in `plugin.yaml` or `settings.yaml`) is written
   as declared.
3. A number LeafPeek worked out (a display's change, or a first value from `overlay.json`) is still shortened as today,
   including the rule that the shorter number must pass the setting's own checks.

## Non-goals

- Keeping the player's spelling of a number. "Exactly as it was read" means the same number, not the same characters:
  `1.50` is written `1.5`, `0.10` as `0.1`, and a number with more digits than a float holds (`0.12345678901234567890`)
  as the float it was read as (`0.12345678901234568`). Keeping the characters would need a YAML library that keeps the
  text of each value, which LeafPeek does not use; the file's own header already says LeafPeek writes it again and does
  not keep the player's comments (`settings.py:33-37`).
- A whole number above 2^53 typed into a `number` setting is kept as the float it becomes (9007199254740993 becomes
  9007199254740992.0), which is the same number in the accepted meaning (added after plan review 1).
- Text the player meant as a number but that YAML reads as text (`1e-3`, which PyYAML reads as the text "1e-3"
  because it has no dot). That is reported today as a value that does not fit (`settings.py:101-102`); unchanged.
- Numbers inside a list or a mapping kept under "Not a setting of this version". `_short` never looked inside them
  (it returns anything that is not a float unchanged, `settings.py:188-189`), so they are already kept.
- Changing what a plugin is given. The values in memory are not changed by writing; a display's
  `0.7934999999999999` stays that in `File.values` while the file holds `0.7935`, as today.
- A future display on which a player types a number. Today no display has a field for typing a setting's value
  (Configure opens the file in a text editor, `docs/capabilities/tools/settings-window/description.md`); a display's
  value is always worked out. If one is added, the 12 significant digits still keep any number a person would type.
- The configuration item's spec still says "at most two decimals" (`…configuration…/spec/spec.md:263-264`), which its
  implement round 2 already replaced with 12 significant digits. It is that item's record and is not edited here.

## Design

The file remembers which settings hold a value LeafPeek worked out, and only those are shortened when it is written.

- `File.__init__` gains `self._worked_out: set[str] = set()`: the names of settings whose value in `self.values` came
  from a display or from a first value, not from the file or a default.
- `File.open` (`settings.py:272-276`): each first value that fits is added to `_worked_out` along with being put in
  `values`.
- `File.set` (`settings.py:314-319`): after `_refresh` (which may take in the player's edit, and so reset the set),
  `name` is added to `_worked_out`.
- `File._take` (`settings.py:324-336`): every value now comes from the file or is a default, so `_worked_out` is
  emptied there (in the same statement that replaces `values` and `_extras`).
- `File.check`, the deleted-file branch (`settings.py:300-303`): the values go back to the defaults (and the
  remembered `started`, a boolean), so `_worked_out` is emptied there too.
- `render(title, settings, values, extras, shorten=())` (`settings.py:199`): a new keyword argument naming the settings
  whose numbers are shortened. For a setting in `shorten`, `_line` passes the value through `_short` with its setting,
  as today; for any other setting, and for every name under "Not a setting of this version", the value is written as
  it is. `File._save` (`settings.py:382`) passes `shorten=self._worked_out`.
- `_line(name, value, setting=None, shorten=False)`: `_short` is called only when `shorten` is true. The extras' call
  (`settings.py:210`) leaves it false.
- `_short` keeps its body; its docstring says it is for numbers LeafPeek worked out.

Why the file's memory and not the value: a typed `0.7934999999999999` and a worked-out one are the same float, so
nothing in the value says where it came from. Why `shorten` defaults to nothing in `render`: a caller that forgets it
writes the exact value, which is never wrong, only longer.

After a worked-out value is written short, the next start reads `0.7935` from the file as a typed value, and it is
kept as `0.7935` from then on; that is the same as today.

**Order with the other settings.py item.** The item "Rename one of the two functions called shown"
(`2026-12-08-rename-one-of-the-two-functions-called-shown-…`) renames `settings.shown` (lines 41, 92, 100, 119, 150).
This item goes first; the rename is blocked by this one and is done on top of it. The lines do not overlap.

## Acceptance criteria

Each is a test in `tests/test_settings.py`. Tests 1-4 use a file declared with two settings, `ratio` (`number`,
default 0.5, minimum 0, maximum 1) and `rows` (`integer`, default 3, minimum 1, maximum 30), made with
`settings.File(... , sleep=lambda seconds: None)` in a temporary folder.

1. `test_a_number_the_player_typed_is_written_back_exactly`: the file holds `ratio: 0.123456789012349` and
   `rows: 3`; after `open()` (no problems) and `set("rows", 4)`, the file's text contains the line
   `ratio: 0.123456789012349`, and `yaml.safe_load` of it gives `ratio == 0.123456789012349` exactly. It fails on
   today's code (which writes `0.123456789012`).
2. `test_a_setting_of_another_version_is_kept_exactly`: the file holds `rows: 3` and `old_ratio: 0.123456789012349`
   (`ratio` missing, so `open()` writes the file); the line after `# Not a setting of this version; kept as it was:`
   is `old_ratio: 0.123456789012349`; after `set("rows", 4)` it still is. It fails on today's code.
3. `test_a_number_leafpeek_worked_out_is_written_short`: after `open()` with no file and `set("ratio",
   0.7934999999999999)`, the file's text contains the line `ratio: 0.7935`, and `file.values["ratio"]` is still
   `0.7934999999999999`. A second file made with `first={"ratio": 0.7934999999999999}` and opened with no file on disk
   writes `ratio: 0.7935` too.
4. `test_a_number_the_player_typed_over_a_display_s_change_is_kept_exactly`: after `set("ratio",
   0.7934999999999999)`, the player's edit replaces `ratio: 0.7935` with `ratio: 0.123456789012349` in the file; then
   `set("rows", 5)` takes the edit in and writes `ratio: 0.123456789012349`.
5. `test_a_number_with_a_long_tail_is_written_short` (existing, `tests/test_settings.py:348-350`) is changed to call
   `render(..., shorten={"scale"})` and still finds `scale: 0.7935`; the same call without `shorten` finds
   `scale: 0.7934999999999999`.
6. `test_a_written_number_always_passes_its_own_setting_s_checks` (existing, `tests/test_settings.py:353-359`) is
   changed so that it still reaches `_short`'s fallback: the setting's default is 0.5 and its minimum `0.1 + 0.2`; after
   `set("small", 0.1 + 0.2)`, the file holds `0.30000000000000004`, and a second `File` on it opens with no problems and
   that value. (Today the test reaches the fallback through the default, which this change no longer shortens.)
7. Every other test in `tests/test_settings.py`, `tests/test_host_settings.py` and `tests/test_host.py` passes
   unchanged; `.venv/bin/pytest` passes, `.venv/bin/leafpeek check-rules leafpeek/` exits 0, `tcw validate` is clean.
8. `docs/plugins.md`'s "Settings" paragraph (lines 66-73) says that when LeafPeek writes a file again, the values in
   it, numbers included, are kept as they were read, and a number LeafPeek worked out itself (such as the text size
   after a click) is written with at most 12 significant digits.

## Risks

- **A path that sets `values` without updating `_worked_out`.** The places that assign `values` today are `__init__`
  (:258), `open` (:275), `check` (:301), `set` (:318) and `_take` (:335); the design covers each. If one is missed,
  the cost is a worked-out number written in full (longer, still exact) or a typed number shortened as today.
- **Sweep for the same defect elsewhere.** `_short` and `_line` are used only in `settings.py` (`grep -rn
  "_short\|_line(" leafpeek` finds them in `settings.py` and unrelated functions also called `_line` in
  `leafpeek/builtin/descriptions.py`, `player_shop.py` and `shop.py`, which read text from pictures).
  Other files LeafPeek writes again (`overlay.json`, `leafpeek/host/screen.py:108-116`) use `json.dumps`, which writes
  floats in full; no other writer rounds numbers.
- **Clash with the rename item.** Handled by the order above and a recorded blocker on that item.
