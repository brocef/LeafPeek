# Implement round 3

Part 2: LeafPeek reads only the panels that a plugin that is on needs. Branch `read-needed-small`, worktree `.claude/worktrees/read-needed`. Not merged.

## The three steps

| Step | Commit | What |
| --- | --- | --- |
| 1 | `e317f573` | The engine can leave a panel unread. Nobody asks for it yet. |
| 2 | `ce3d9ef3` | The Overview can say which panels are not read, and which plugin does not say what it needs. |
| 3 | `df042b38` | `reads` in `plugin.yaml` and in `Host`, the plugins' lines, the documents and the records. |

**Step 3 waits for a deployment.** `docs/privacy.md` also speaks for leafpeek.app, whose reader is that of the last deployment. The owner is asked first.

## Where it differs from the spec and the plan

- **One sentence for `docs/privacy.md` was not true.** It said that `leafpeek read`, `events` and `record` read everything. `read` reads the status bar alone, and `record` saves pictures and reads nothing. The page now says that,
  and names `leafpeek browser-check`, which does read everything.
- **Smaller changes of the same words:** "both plugins" became the names of the two, since three come with LeafPeek. Of other people's programs it says "and do not say what they need". Of item pictures it says that no *new* one is kept, since the old ones stay.
- **Criterion 13** (pictures for reports) is not built here. The branch `report-pictures` is not in main, so its code is not in this one. Whichever is merged second needs that test.
- **Development reports:** a closed panel that nobody needs keeps `not_open` (point 12), and so counts as not read, as before. Point 15 holds for `not_needed` alone.
- **A plugin of the tests** (`tests/plugins/good`) and the guide's two example plugins got `reads: []`.

## Nothing changes with everything needed

- **252 made pictures,** whole and in parts, at normal and double size, exact and as from a browser: 4,074 values, 2,634 areas, 204 events and 12 pictures with unread parts. The code from before, the new code with no word of
  what is needed, and the new code with all panels needed give the same output, byte for byte. Done again on the code of step 3.
- **The Progression Tracker** shows the same rows in a made session of 24 pictures, whether or not the Market Analyzer and the Debugger are turned on and off in it.

## Tests

- **Seen failing without their change:** 15 changes of step 1, 7 of step 2 and 18 of step 3 were taken back one at a time. One of step 3 was not noticed at first (the first picture of a driven host); it has a test now.
- **Near tests:** 6,181 passed, 9 skipped, 1 failed. The failure compares the guide's example with two files of the tests; mended, and 543 tests of these files passed after it. Skipped: seven that need Windows' job object, a real Windows lock,
  Windows' font. The tests in a real browser ran.
- **Web:** `npm test` 1,020 and 14 passed. `official-web-app`: `npm test` 752; `npm run test:full` 102, 375 and 114 passed.
- **`check-rules`** exit 0, **`tcw validate`** 0 errors.
- **Not run:** the full Python suite, the timing tests, and anything on Windows.

## Records

- **New:** `host/read-what-is-needed`.
- **Changed:** `host/reading-now` (also an old sentence about `explains`, which no longer stands in `plugin.yaml`), `tools/plugins-web-page`, `plugins/progression-tracker`, `reading/learned-items`, and the term `app/manifest`.

## After the review on the Mac (2026-12-24)

A reviewer who had not built it tried a67d0e29: 112 made pictures and 258 events as on main, 12 random runs in which the need changes, three sessions with plugins turned on and off. No number was wrong, and no gain was told twice. Mended:

- **`new_item` also brings the inventory,** since a description is only looked at for a new item while the inventory or an NPC's shop is read. The test had named the inventory itself and hid this.
- **The core's log names a plugin without `reads`, and what is read, at each start.** Both lines were logged before the log was open and never reached the file. The test looks into the file now.
- **`docs/privacy.md`** names `leafpeek recording moments` among the commands that read everything.

## After the review on Windows (2026-12-24)

The full run of a67d0e29 on Windows is green (14,587 and 139 passed), and a real start without the game logs and shows the right panels at each turn. Mended on top of 8662c8bc:

- **A false sign of the player:** `Presence` kept a panel's last value while nobody needed the panel. With a shop open, its page turned while the Market Analyzer was off, and the player away, turning the Market Analyzer on again counted as "another page of a shop", and the waiting session ran. The value is forgotten now while the area says `not_needed`. The same holds for a description that only a plugin of somebody else needs.
- **Two tests held less than their names say.** The one on learning learned from the NPC shop alone; there is one with nothing but the inventory needed. The one on samples watched the stat values alone; there is one for the names. Both new ones failed with the code broken on purpose.
- **"What is read" without a picture of the game** goes on saying "no picture" in every line; section 5 of the spec says so.
