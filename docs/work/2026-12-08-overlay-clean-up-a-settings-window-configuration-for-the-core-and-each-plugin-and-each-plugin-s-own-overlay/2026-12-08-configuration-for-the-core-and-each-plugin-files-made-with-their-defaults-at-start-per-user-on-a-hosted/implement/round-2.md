# Implement round 2: answers to review round 1

This round answers the five findings of review round 1 (A-E), takes two of its three minor items, and adds the line for plugin
authors to `docs/plugins.md`. Nothing is committed yet. The work was done by one agent that stopped on a network error before
checking it, and checked and written up by a second. Each fix was checked by undoing it for a moment and seeing its test fail.

## The findings

**A. A test made `~/x` in the real home folder.** `tests/test_recording.py:30` now points `HOME` at a temporary folder before
`chosen_data_folder("~/x", ...)` is called, and line 38 checks that the folder it gives is inside that temporary folder, so the
test fails if it ever reaches the real home folder again. The code was not changed. The `~/x` that earlier runs made is still
there (dated 15:50, before this round); the orchestrator removes it. A full run left the home folder's listing unchanged and its
date unchanged.

**B. Numbers were rounded to two decimals.** `leafpeek/host/settings.py:184-191` (`_short`) now writes a number with twelve
significant digits, so 0.004 stays 0.004 and 0.7934999999999999 is still written 0.7935. When even that short form would fail
its own setting's checks (a minimum of 0.1 + 0.2, say), the number is written in full. `_line` (194-196) passes the setting in,
and `render` (205) gives it. Tests in `tests/test_settings.py`:
- `test_a_number_is_written_with_its_meaning` (333), for 0.004, 0.000125 and 12345.678: the file made with the defaults reads
  back with no problems and the same values;
- `test_a_number_with_a_long_tail_is_written_short` (342);
- `test_a_written_number_always_passes_its_own_setting_s_checks` (346).

Putting the old rounding back made all five cases fail; leaving out only the "written in full" step made the last one fail.

**C. A file that could not be opened was written over.** `leafpeek/host/settings.py:346-376` (`File._refresh`): a file that is
there but cannot be read (no permission, say) now counts as damaged, so before the next write it is renamed to
`<name>.broken-<time>.yaml` beside the new one. If it cannot be renamed, the write is skipped and the player is told
(`_save`, 380-381, writes nothing while the file is marked damaged). Tests in `tests/test_settings.py`:
- `test_a_file_that_cannot_be_opened_counts_as_damaged_and_is_kept_as_a_copy` (357): the copy holds what the player wrote;
- `test_a_file_that_cannot_be_opened_or_kept_is_not_written_over` (378): when the rename is refused, the file is left as it was.

Both are skipped on Windows and when running as root. Taking out the two lines that mark the file damaged made both fail.

**D. A `settings:` block that is a list or text refused the whole plugin.** `leafpeek/host/plugins.py:64-67` (`Manifest.read`)
keeps a block that is not a list of names as it was written, instead of turning it into a dict (which raised). The host then
passes it to `settings.declarations()`, whose branch for this (`settings.py:158-159`) can run again: it leaves out only the
settings, reports it once, and the plugin starts with `started` and `shown`. Test:
`tests/test_host_settings.py:245` (`test_a_settings_block_that_is_not_a_list_of_names_leaves_out_only_the_settings`), for a
list and for text: the plugin is listed and running, its `hello` holds no settings, its file holds only `started` and `shown`,
and the problem is logged once. Putting the old `dict(block)` back made both cases fail.

**E. The QA plan named log checks that this item cannot pass.** Comment `comments/20261209T014655Z.md` on this item replaces
the QA plan of 20261208T203206Z. It no longer expects the `core.log` line in scenario 1, nor logs in the new data folder in
scenario 9, and says where they went. The logs item has them as
`2026-12-08-keep-the-core-s-and-each-plugin-s-logs-in-files-that-the-settings-window-can-open/comments/20261209T014655Z.md`.

## The line for plugin authors

`docs/plugins.md:83`, in the table of declaration keys, under `local`: a host on a server leaves such a setting out, so it is
then missing from `plugin.settings`; read it with `plugin.settings.get(name, default)`, not `plugin.settings[name]`. That is what
the host does (`host.py:61-62` leaves `local` settings out unless the host is local).

## Minor items

- **`turn()` called twice for a changed `started`: taken.** `Host._change` (`leafpeek/host/host.py:194-202`) now calls `turn`
  itself only when `started` did not change, because `_act` (216-217) already turns the plugin when it did. It must still be
  called when unchanged: a plugin that crashed is off while its `started` is still true. The full suite covers turning on and
  off; no new test, since the double call did no harm that a test could see.
- **Names and limits written in several places: taken.** `ADDED` is written only in `settings.py:29`; `host.py:30` and
  `plugins.py:23` take it from there. The text size limits and the longest delay are read from `settings.yaml` through
  `settings.core_setting()` (`settings.py:173-175`, `host.py:25-26`), and `screen.py:14` imports them from the host.
  `for_plugin` (`settings.py:178-181`) still spells out the two settings, since it declares them.
- **A start finding both a bad value and a missing setting rewrites the file with the default for the bad value: left.** The
  review notes that the spec allows it, and keeping the bad value would mean writing a value that fails its own checks.

## Results (run just now)

- `ls ~` before and after the full suite: no difference. `~/LeafPeekData/settings` does not exist.
- `.venv/bin/pytest -q`: **1328 passed, 4 skipped** in 260 s. The 4 skipped tests need the running game (`LEAFPEEK_LIVE`).
  Round 1 had 1319 passed; the 9 more are the tests for B, C and D.
- `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.
