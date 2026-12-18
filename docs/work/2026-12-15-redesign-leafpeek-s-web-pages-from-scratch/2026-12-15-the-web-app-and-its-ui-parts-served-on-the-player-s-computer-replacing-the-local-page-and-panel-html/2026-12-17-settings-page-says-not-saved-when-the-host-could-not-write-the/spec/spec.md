# Spec: the Settings page says "Not saved" when the host could not write the file

## Capability changes

`host/settings` changes: its description says what the page shows when the file could not be written.

## Problem

`File.set` (`leafpeek/host/settings.py`) keeps a new value also when writing the file fails, and reports the failure. The view then
holds the value, so the page's field says "Saved" (`web/library/src/pages/Settings.tsx`, `useSending`). Seen on main by test.

## Goals

- The view names the values the host holds but could not write.
- The page's field then says "Not saved; see the notices."

## Non-goals

- Trying the write again by itself.
- The Run and Show on game switches, which show no saving status today.
- A field's status after it was shown. It stays as it is until the field changes, as before, even if a later write works.

## Design

- **In the file's object:** `File.unsaved` names the settings whose value is not the one in the file after a failed write. It
  compares what it tried to write with the file as it is then, so a value the file already holds is not named. With no readable file,
  every value is named. It is emptied by a write that works, and when the player's own change to the file is taken in.
- **In the view:** a new key, `unsaved`, as `{owner: [names]}`, without owners that have none. It is a key of its own, so `settings`
  and `declarations` keep their form for older displays.
- **On the page:** when the view holds the sent value, the field says "Not saved; see the notices." if its owner's list names it, and
  "Saved" if not. An older host sends no `unsaved`, and the page then works as before.

## Acceptance criteria

1. With a settings folder that cannot be written, a changed value is in the view's settings and named in `unsaved`, and no other
   value of that file is.
2. After a later write of that file works, `unsaved` no longer names it, and the file holds it.
3. The field says "Not saved; see the notices." whether that view comes before or after the answer to the message.
4. A name listed under another owner does not change a field.

## Risks

- The notice that says why lasts 10 seconds, while the field's text stays. The log keeps the reason.

## QA plan (for the orchestrator to post)

- Make the `settings` folder read-only, open Settings on the web page, and change Text size. Expected: the field says "Not saved; see
  the notices.", and a notice says that `settings/core.yaml` could not be saved.
- Make the folder writable again and change the value once more. Expected: "Saved", and the file holds it.
- Not tested: a full disk.
