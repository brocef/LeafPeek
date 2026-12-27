# Round 4: the last points of the review of round 3

Built 2026-12-26 on the branch `web-controls-2`, after eba5bcc1. A reviewer found round 3 ready, with five small things to change.

## What changed

1. **The end of `browser-app`.** A new test sends it a stop request, as Ctrl+C does, and asks its real page: the page says that LeafPeek is stopping before the host
   stops. The request is a stand-in, as in the same test of `run`, so it is the same on Windows. Removing `controls.stop()` failed no test before.
2. **The Capture card** says: "The picture shows the whole game, with other players' names and chat, and stays on this computer."
3. **The Report card** says, where it offers the log: "The log can hold your character's name. Look through it before you attach it." The rule for logs
   (`docs/plugins.md`, "What a log may keep") allows that name, and the message of an error can quote what it failed on.
4. **`docs/privacy.md`** says that "on the page" only a browser on the same computer can use Capture, since the overlay can too.
5. **Tests** for what a screen reader is told (the description of the wait field and of the shutdown question, the field's error as a status) and for the `~` in the
   captures' folder.

Each of the five guarded lines was taken out once, and its new test failed.

## Test results

- `npm test`: 1218 passed in the library and 14 in the local app, with the type checks. `npm run check:next`: passed.
- 506 passed, 1 skipped (Windows only): 10 Python test files, `test_built_app` and `test_reader_in_browser` among them.
- `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors.

The full suite and Windows were not run.

The README's pictures do not show these cards, so they were not made again.
