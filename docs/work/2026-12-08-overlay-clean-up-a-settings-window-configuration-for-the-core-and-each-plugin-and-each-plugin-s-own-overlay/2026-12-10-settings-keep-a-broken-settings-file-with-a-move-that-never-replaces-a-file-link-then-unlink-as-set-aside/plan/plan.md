# Plan: keep a broken settings file with a move that never replaces a file

Spec: `../spec/spec.md`. Files changed: `tests/test_settings.py` and `leafpeek/host/settings.py`. Nothing else: not
`leafpeek/plugin.py` (its `_move` is used as it is), not `docs/plugins.md` (no public name is added), and nothing in
`leafpeek/engine/` or `leafpeek/builtin/`, which other items are changing. Line numbers are from commit 5ef706a.

## Step 1 — the tests (three fail until step 2)

File: `tests/test_settings.py`. Add `import errno` and `import re` beside `import os` (`:3`), and
`from pathlib import Path` after `from datetime import date` (`:6`).

1. New test, after `test_a_file_that_cannot_be_opened_or_kept_is_not_written_over` (which ends at `:707`). It covers
   acceptance criterion 2. Today `Path.rename` writes over the file made in between, so `made[0]` no longer holds
   `"other"` and the test fails.

   ```python
   def test_a_broken_file_is_kept_under_the_next_name_when_one_appears_before_the_move(tmp_path, monkeypatch):
       file = plugin_file(tmp_path)
       write(file, "lookback_days: 3\nstarted: [\n")
       file.open()
       real, made = Path.exists, []

       def exists(self, *args, **kwargs):
           there = real(self, *args, **kwargs)
           if not there and ".broken-" in self.name and not made:  # another program makes the name just after it was found free
               self.write_text("other", encoding="utf-8")
               made.append(self)
           return there

       monkeypatch.setattr(Path, "exists", exists)
       changed, problems = file.set("lookback_days", 4)
       monkeypatch.undo()
       kept = made[0].with_name(f"{made[0].stem}-2.yaml")
       assert changed == {"lookback_days": 4} and problems == []
       assert made[0].read_text() == "other" and kept.read_text() == "lookback_days: 3\nstarted: [\n"
       assert on_disk(file)["lookback_days"] == 4
   ```

2. New test, after the one above. It covers acceptance criterion 3. Today `os.link` is never called, so the copy is
   made, `problems` is empty, and the test fails.

   ```python
   def test_a_broken_file_on_a_disk_without_hard_links_is_left_where_it_is_and_not_written_over(tmp_path, monkeypatch):
       from leafpeek import plugin as library
       file = plugin_file(tmp_path)
       write(file, "lookback_days: 3\nstarted: [\n")
       file.open()

       def link(source, target):  # FAT and exFAT cannot give a file two names
           raise OSError(errno.EPERM, "Operation not permitted")

       monkeypatch.setattr(library.os, "link", link)
       changed, problems = file.set("lookback_days", 4)
       monkeypatch.undo()
       assert changed == {"lookback_days": 4} and len(problems) == 1
       assert re.fullmatch(r"settings/plugins/tester\.yaml cannot be read, and could not be kept as "
                           r"tester\.broken-\d{8}-\d{6}\.yaml \(.*Operation not permitted\); it was not written", problems[0])
       assert file.path.read_text() == "lookback_days: 3\nstarted: [\n"
       assert not list(file.path.parent.glob("tester.broken-*"))
   ```

3. Change `test_a_file_that_cannot_be_opened_or_kept_is_not_written_over` (`:690-707`) so that it refuses the move
   where the move will now happen. Add `from leafpeek import plugin as library` as its first line, and replace

   ```python
           def refuse(self, target):
               raise PermissionError("not allowed")

           monkeypatch.setattr(type(file.path), "rename", refuse)
   ```

   by

   ```python
           def refuse(source, target):
               raise PermissionError("not allowed")

           monkeypatch.setattr(library.os, "link", refuse)
   ```

   Nothing else in it changes. Until step 2 it fails (the rename still succeeds and makes a copy).

Done when: `.venv/bin/pytest tests/test_settings.py` fails in exactly these three tests and passes the rest.

## Step 2 — the move

File: `leafpeek/host/settings.py`.

1. After `import yaml` (`:22`), add a blank line and:

   ```python
   from leafpeek.plugin import _move  # the host's own use of the move set_aside makes; not offered to plugins
   ```

2. In `_refresh`, replace `:520-531` (from `stamp = ...` to `return []`) by:

   ```python
           stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
           number = 1
           while True:
               copy = self.path.with_name(f"{self.path.stem}.broken-{stamp}{'' if number == 1 else f'-{number}'}.yaml")
               number += 1
               if copy.exists():
                   continue
               try:
                   _move(self.path, copy)  # never replaces a file: a name another program makes meanwhile means the next number
               except FileExistsError:
                   continue
               except OSError as error:
                   return [f"{self.label} cannot be read, and could not be kept as {copy.name} ({error}); it was not written"]
               break
           self._broken = False
           return []
   ```

   The names are the same as before: no number for the first, then `-2`, `-3`, and so on. The message text is the same.
   Update the docstring of `_refresh` (`:502-504`) by adding one sentence at its end: "The copy is made by giving the file
   a new name first, so a file already at that name is never replaced, even one made at the same moment."

Done when: `.venv/bin/pytest` passes in full (criteria 2, 3 and 4); `grep -n "rename" leafpeek/host/settings.py` shows
no call in `_refresh` (criterion 1); `.venv/bin/leafpeek check-rules leafpeek/` exits 0.

## Documentation Sync

`AGENTS.md`, `CLAUDE.md` and `tcw work docs` name no documentation entry that this change fires. `docs/plugins.md:80`
describes the `<name>.broken-<time>.yaml` copy; the names do not change, so it stays as it is. No capability record or
taxonomy term changes (`capabilities.yaml` is empty). Nothing to schedule.

## Verification

- `.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/` and `tcw validate` all pass (criterion 5).
- A real second program making the name at the same instant, and a real FAT or exFAT disk, are not tried; the tests in
  step 1 stand in for both by replacing `Path.exists` and `os.link`.
- The hand check in the QA plan comment confirms that the names and the written file look the same as before.
