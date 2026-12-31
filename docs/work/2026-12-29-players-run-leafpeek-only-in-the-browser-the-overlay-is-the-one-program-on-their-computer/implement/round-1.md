# Implement, round 1

**Written afterwards,** on 31 December 2026, from the commits, the tests and the comments. The writer did not build the change. All 14 steps were in `main` already (ef60b268b), and the item stood at review without a round.

Written on the branch `overlay-round`, in the worktree `.claude/worktrees/overlay-round`, from `main` at 00f067b82. Between ef60b268b and there only files below `docs/work/` changed, so the whole runs of ef60b268b hold for it too.

**In short:** 15 of the 18 criteria are met, 2 in part, and 1 is not met: the checks with the real game. Nothing was released or deployed.

## What was done

| Step | Commit | What |
|---|---|---|
| T1 | – | The trial of the cut on Windows passed (comment of 29 December, 23:26 UTC) |
| 1 | c66ee0273 | Two packages for developers, `mac-dev` and `windows-dev`, still empty |
| 2 | 83ffcddcf | The Mac's capture, https and starting of programs move to `mac-dev` |
| 3 | 8d0091d88 | The same on Windows, to `windows-dev` |
| 4 | c82379408 | `rust/around`: the clock and the logs |
| 5 | 3a26df9d7 | `rust/screen`: what a view looks like on the screen |
| 6 | 3f558f575 | `rust/link`: the connection with the page |
| 7 | 6782db7a8, baf742388 | `open_address`, on each system |
| 8 | acd055860, baf742388 | Titles are read for developers alone |
| 9 | 4bfe6e727, 170d4a11c, 92741f566, c4ffecef6 | The program `leafpeek-overlay`; `leafpeek overlay` is gone |
| 10 | af964bfbe, afead09b5, c01f75786 | The tests on its packages and its source |
| 11 | 4e544f9fe, afead09b5, c01f75786 | The builder makes it, and checks the finished file |
| 12 | 0cf80a269, 9ac834c20, d0f33a890, 76f51d2d1 | The zips. `leafpeek` is no longer given out |
| 13 | up to 33b18dc04 | The site's words |
| 14 | c31de5ccd, 80bfc063b, 745f5b0de, 7ca57447a, b007f1779, b3249c89a, 3582805de | Records, documents, work items |

**A person's reviews:** the owner said yes to steps 2, 3 and 6 on 30 December 2026, and to the later changes in `rust/link`, `rust/mac` and `rust/windows` on 31 December (comments of 14:27 UTC and 13:59 UTC).

## The 18 criteria

Each test named here was opened and read for this round. "Mac today" is a run for this round. Paths without a folder in front are below `rust/`.

| | Result | Evidence |
|---|---|---|
| 1. Packages | met | `dev/tests/repository/overlay_alone/packages.rs`: `the_overlay_is_built_from_the_listed_packages_alone` asks `cargo tree` for a Mac and for Windows. `a_package_or_a_feature_that_nobody_listed_is_found` adds `host`, `mac-dev`, `Graphics_Capture` and ScreenCaptureKit to a made-up answer, and each is told. Mac today, for both systems |
| 2. Source | met | `overlay_alone/source.rs`: `the_source_of_the_overlay_s_packages_keeps_every_rule`, and `each_planted_fault_is_found` with the lines under `[planted]` in `names.txt`: a forbidden function, a second connection, a start of a program elsewhere, and `impl … Processes for`. The two addresses: `nothing_but_the_two_addresses_is_handed_to_the_system` in `overlay-program/src/opens.rs` |
| 3. Finished program | met | `tests/program/finished.test.mjs`: "the finished overlay holds nothing …" and "the same check finds out the program that takes pictures". Mac today. **On Windows by a run there alone:** both passed at 2c3d68850 (comment of 31 December, 07:29 UTC) |
| 4. Size | met | Mac today: 1,567,888 bytes. **Windows by the same comment:** 2,414,080. The builder stops above 3,000,000 (`isSmall` in `tools/what-it-holds.mjs`; test "the overlay may not grow past its limit") |
| 5. Without words | met | `without_a_word_it_draws_for_the_page_that_it_was_built_for_and_else_ends_with_an_error` in `overlay-program/tests/overlay.rs`, and the tests in `src/words.rs`. That the address given while building is in the program: the builder asks the finished file (`saysItsSite`), Mac today |
| 6. Port, files, addresses | met | `overlay-program/tests/promises.rs`: `it_listens_here_alone_touches_only_its_own_files_and_opens_only_two_addresses` holds all that the criterion names in one run. `its_own_port_is_open_to_this_computer_alone` asks the system about the real port. One thing beyond the table: it may delete `overlay.log.4` to `.20` |
| 7. From 0.4.0 | met | `a_player_of_0_4_0_keeps_the_places_and_need_not_join_again` in the same file, with `data_folder` pointing elsewhere. Its two files were written by the code of 0.4.0, in a test, with made-up keys (`tests/from_0_4_0/README.md`); no player's own files were used |
| 8. The link was only moved | met | `git show -M 3f558f575`: in `page_link*` only `use` lines differ. In `link/tests/link.rs` too, and in `page_link/tests.rs`. Later commits changed the link on purpose: 5d305c07d for another item, and 170d4a11c |
| 9. No titles | met | `git grep` finds neither name in the overlay's packages, only in `mac-dev`, `windows-dev`, tests and lists. The rule "reads a title" of `source.rs` holds it |
| 10. No programs' names | met | `mac/src/choose.rs`: `a_list_in_which_no_other_program_has_a_name_is_nameless` and `a_list_with_a_name_or_without_other_programs_is_not`. `promises.rs`: `where_the_system_names_no_program_it_says_so_once_and_goes_on` and `where_programs_have_names_and_none_is_the_game_it_waits`. No real macOS that behaves so was tried |
| 11. The old command | met | `leafpeek/tests/overlay.rs`: `leafpeek_has_no_command_overlay` and `leafpeek_run_draws_over_the_game_and_shuts_down_from_the_settings_window`. All tests of the package passed, Mac today |
| 12. The zips | in part | **There is no release yet,** so nobody has seen both zips with their common `SHA256SUMS.txt`; that file is put together by hand (CONTRIBUTING.md, "Making a version", step 7). What each zip holds is tested on each system in `finished.test.mjs`. The Mac's zip was built today: the program, `LICENCES.txt`, `Start the overlay.command`, and a checksum |
| 13. `git grep "leafpeek overlay"` | met | Run today: outside the named places only the one line in `dev/src/server.rs` |
| 14. macOS 27 and the permission | met | `README.md` ("Systems and screen size", "If you used LeafPeek 0.4.0 or earlier"), `docs/compatibility.md` ("The overlay beside a page"), the release note, and the site's `TAKE_BACK` with its test in `official-web-app/test/plain/overlay.test.ts`. The site's words are not online yet |
| 15. The design's words | met | Section 2 compared with the spec sentence by sentence today: all there, with the date of the owner's decision added |
| 16. The checks of section 9 | **not met** | See below |
| 17. The share kit | met | `git diff --stat 292fc56c2 HEAD -- web/library/src/share/` is empty, and no commit in between touched it |
| 18. All passes after each step | in part | All passes at the end, but for one test on Windows (below). Not every step had whole runs of its own: 9 to 14 went into `main` together, and step 14 by itself had near tests alone |

## Criterion 16: the checks with the real game

| Check | State |
|---|---|
| 1. Full screen | **Mac: open. Windows: not on record.** The owner used the overlay over the real game there and said "It all works" (comment of 31 December, 15:40 UTC), but not point by point, and not whether the game was in full screen |
| 2. In a window on a Mac | **open** |
| 3. In a window on Windows | **not on record,** as in 1 |
| 4. No permission, in a new user account on a Mac | **open** |
| 5. The three tests on each finished program | Mac: passed today. Windows: 2 of 3. The third needs ten packages for a Mac that the PC does not have; the Mac runs it for both systems |
| 6. From 0.4.0 | **open** with the real site. With made-up files: criterion 7 |
| 7. The firewall | not written down |
| 8. The first start of a downloaded zip | not written down |

**Until the owner's try on the Mac is done, `tools/no-release-yet.txt` keeps its line on the overlay,** and the builder prints it.

## Test result

Run for this round on a Mac, at 00f067b82:

| Run | Result |
|---|---|
| `cargo dev test leafpeek-overlay-program` | 34 passed, 0 failed, 1 left out: the part that the browser test plays |
| `leafpeek-link`, `-mac`, `-screen`, `-around`, `-overlay` | 50, 18, 32, 5 and 22 passed, 0 failed, 0 left out |
| `leafpeek-mac-dev` | 67 passed, 0 failed, 5 left out |
| `leafpeek`, `leafpeek-dev` | 133 and 283 passed, 0 failed, 0 left out. `leafpeek-dev` once more after the documents were mended: the same |
| `build-program`, `what-it-holds` and `older-overlay` in `tests/node/` | 16, 20 and 4 passed, 0 failed |
| `npm run test:program` | 3 passed, 0 failed, 0 left out |
| `tests/browser/overlay.test.mjs` | 4 passed, 0 failed, 0 left out |
| The site's `test/plain/overlay.test.ts` | 41 passed |

**Not run again:** the whole suites. For ef60b268b the orchestrator recorded: on a Mac 1,762 Rust tests, 1,807 and 108 of `npm test`, 163 browser tests, 3 of `test:program`, and the site's 1,142, 135, 622 and 175. Windows was clean before the merge. No fault was planted anew in the real files; those of steps 10 and 11 were, when they were built.

## What the plan or spec got wrong

Most of it was corrected in both while building, under "Settled while building". The ones that count:

- **The sentence for a macOS without names** cannot stand in the dock, which is drawn on the window that is not found. It is printed and logged.
- **The three tests passed an overlay that did forbidden things,** which a reviewer had built. So the finished program is now held to a list of what it may take, and no longer only to names that it may not hold.
- **Opening an address on Windows** needs its component system (COM) and a call that waits, so `ShellExecuteExW` took the place of `ShellExecuteW`.
- **The size for Windows** was a guess of 5,000,000 bytes; it is 3,000,000 now.
- **Each step was to be merged by itself.** Steps 1 to 8 went into `main` together with other work, and 9 to 14 at once.

Found in this round, and corrected in the spec: it said that the overlay is ended with "Shut down", while the button reads "Close overlay"; and its table of files did not say that old parts of the log can be deleted.

## Records and documents

- **Capabilities and terms:** all that `capabilities.yaml` declares were changed, in 2878423a3 and c31de5ccd. The term `web-app` was changed too and not declared; it is now.
- **Mended in this round (18e2b052a),** since the owner's try on Windows had made them wrong: `README.md`, `docs/compatibility.md`, and the gaps of `tools/overlay-program` and `official-web-app/overlay`. The two marks for the game in full screen and in a window stay "Untested".
- **Read against the spec and the program's source, and left as they are:** section 2 of `docs/design.md`, "The overlay for a page in your browser" in `docs/displays.md`, "The overlay on your computer" in `docs/privacy.md`, "Building LeafPeek as it is given out" in `CONTRIBUTING.md`, the release note. No wrong statement was found in these parts. The other parts of the design that step 14 changed (5.3, 5.3a, 12.5, 12.8, 13, 15) were not read through again.

## Open

- **The owner's try on a Mac,** with checks 1, 2, 4 and 6. It is also the first time that the overlay opens a browser there: the second part of trial T2 has no result on record (comment of 31 December, 02:54 UTC). Nor has step E, the overlay of 0.4.0 with the real game.
- **On Windows,** one word on whether the game was in full screen or in a window, and checks 6 to 8.
- **The third test of `test:program` on Windows.** CONTRIBUTING.md asks for all of it before a version.
- **The line in `tools/no-release-yet.txt`** says that the overlay was not tried with the real game. That is so for the Mac alone now. It was left, since it has to go on stopping a release.
- **The QA plan** (comment of 29 December, 23:03 UTC) says "Shut down" for "Close overlay", and leaves out the prices beside "To sell", which work from a browser since.
- **For the owner:** the line for `AGENTS.md`, the words for the release page of 0.4.0, the specialist for the Terms and the Privacy Policy, the items to discard and the three old branches (comments of 31 December, 07:14 UTC, and the spec's sections 3 and 11).
- **This item is blocked in the records** by `2026-12-27-the-switch-python-leaves-main-…`, which stands at request although Python is gone.
- **The pictures in `docs/screenshots/`** show the overlay of `leafpeek run`. The README says so.
