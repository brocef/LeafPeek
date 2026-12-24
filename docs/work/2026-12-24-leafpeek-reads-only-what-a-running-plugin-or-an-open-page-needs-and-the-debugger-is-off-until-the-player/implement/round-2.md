# Implement round 2

Branch `owner-answers`. Still part 1 alone: the owner decided on 2026-12-24 that the Debugger is turned off once for everybody who already uses LeafPeek. This replaces round 1's decision "Old settings files are left as they are".

## What was done

- **At its start LeafPeek looks at the Debugger's settings file.** When the comment above `started` still names the old default (`default: true`), the file is from before. The comment gets the new default and `started` becomes `false`; every other line stays.
- **Once only:** the comment no longer names the old default afterwards. It is changed also where the Debugger was off already, so that a player who later writes `started: true` by hand is not turned off.
- **In a browser nothing of its own was needed.** The reader keeps LeafPeek's files themselves there, with their comments.

## Limits

- **A file whose comment somebody took out** keeps the Debugger on: nothing in it says how old it is.
- **Going back to an older LeafPeek and turning the Debugger on there** writes the old comment again, so the next newer one turns it off once more.
- **A file that cannot be written** leaves the Debugger off at every start, and LeafPeek says that it could not save.

## Tests

`tests/test_host_settings.py` (an old file, a new one, turned on again by the button and by hand and started three times, files edited by hand with both line ends, another plugin, a folder that cannot be written), `tests/test_in_browser.py`, and
`tests/test_kept_in_browser.py`, which does it with what a real browser keeps. 15 of them fail without the change.
