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

## After two reviews (2026-12-24)

One agent on the Mac and one on Windows read 4c9c6412. Both found the three changes to do what the owner decided.

- **The list for an assistant is asked for with a word without dashes,** `npm run site -- feedback for-assistant`. Without the lone `--`, npm kept `--for-assistant` for itself, and the command listed everything new.
- **An editor that still held the old file** brought the old comment back, and the next start would have turned the Debugger off a second time. The comment is now made new while LeafPeek runs too, with a test.
- **The notice says** that we do not know how long Anthropic keeps what it reads.
- **A browser test** holds that a copy of the app names no assistant.
- **Two tests** wrote line ends twice on Windows; mended.
- **Left:** when the first writing fails and the player then changes something else in the old file by hand, the Debugger comes on (docs/design.md says so). `feedback`, `--all` and `show` print the reports that are not for an assistant too, with a mark at each: that is a rule for whoever runs the command, not code.

**Found by the full run:** the switch-off took a Debugger that its own manifest has on at first for one from before, and turned it off at the second start. It now holds only where the Debugger is off at first, with a test.

**Full runs** on edc8a1d0. Mac: Python 14,826 passed, timing 141, library 1,016 and 14, plain 752, two builds 102, containers 62, database 373 of 375 (two time limits on a busy computer, passed alone and longer since), browser 113 of 114 (the point above, passed after its mend, with 369 near tests). Windows: Python 14,479 passed and one failed, which reads a file while it is replaced; timing 139.
