---
verdict: accepted
judges: 1
---

# Review, round 1

31 December 2026, at main bab51fbab. **Reviewed by an agent that did not write the code,** which could only read and planted its faults in a copy, and by Codex with a reading of the program's source. The session that leads the work checked their findings and wrote this round.

**In short:** nothing in the program breaks a rule of the design's section 2 or a promise to players. The checks that hold these promises had five gaps, and they are closed. Criterion 16, the checks with the real game, is not met yet. Its open part belongs to qa, since only the owner can do it.

## The criteria

| | Result | Evidence |
|---|---|---|
| 1. Packages | met | `overlay_alone/packages.rs`: exact lists for both systems |
| 2. Source | met | `overlay_alone/source.rs` and `names.txt`, stricter since this review (below) |
| 3. Finished program | met | `npm run test:program`, 3 of 3 on the Mac, and 3 of 3 on Windows at 899fc1236 |
| 4. Size | met | 1,567,888 bytes on the Mac, 2,414,080 on Windows; the limit is 3,000,000 |
| 5. Without words | met | `overlay-program/tests/overlay.rs`, `src/words.rs` |
| 6. Port, files, addresses | met | `overlay-program/tests/promises.rs`, on both systems. The real port is asked of the system |
| 7. From 0.4.0 | met | the same file, with made-up files that 0.4.0's code wrote. 0.4.0's source keeps both files in the same folder |
| 8. The link was only moved | met | 3f558f575: only `use` lines differ |
| 9. No titles | met | neither name is in the packages, and an entry of macOS' list is read by code that stands word for word |
| 10. No programs' names | met | `mac/src/choose.rs`, `promises.rs`; that the program asks the real list is held by its source |
| 11. The old command | met | `leafpeek/tests/overlay.rs`, by the implement round's run; the reviewer read it and did not run it |
| 12. The zips | not checkable whole | What each holds is tested. Both together with one checksum file exist only once there is a release, and that file is made by hand then (CONTRIBUTING.md, "Making a version") |
| 13. `git grep "leafpeek overlay"` | met | one line, in `dev/src/server.rs`, as allowed |
| 14. macOS 27 and the permission | met | README, `docs/compatibility.md`, the release note, the site's words with their test |
| 15. The design's words | met | compared with the spec |
| 16. The checks with the game | **not met; goes to qa** | see below |
| 17. The share kit | met | no commit touched it |
| 18. All passes after each step | not checkable whole | It cannot be checked afterwards whether each step had whole runs. At the end all passes, on both systems |

**Criterion 16.** Its check 5 is done on both systems. The others need a person with the game: on the Mac 1, 2, 4 and 6; on Windows 1 and 3, since the owner's "It all works" does not say whether the game was in full screen or in a window, and 6; on both 7 and 8. The implement stage could add nothing to them. Until the Mac's are done, `tools/no-release-yet.txt` keeps a release from being made.

## What was found

| | Finding | What came of it |
|---|---|---|
| 1 | A file outside of the program's folder could be read through `files::Disk`, and no check saw it | closed in e68a36aed and 9f84628ad |
| 2 | Every text of a window's entry could be read with `allValues`, the title too | closed in e68a36aed |
| 3 | The program could stop asking whether macOS names programs | closed in e68a36aed, by its source alone |
| 4 | A second call of `served(port)` would open a second connection | closed in e68a36aed; the one at the start is counted by a test |
| 5 | The last run of `test:program` on Windows was old | run at 899fc1236: 3 of 3 |
| 6 | A link in the place of the log makes the overlay write where the link points (Codex, as a MUST) | **not taken.** Whoever can place a link in that folder can write everything there as the same user already |
| 7 | Another program of the same user can read the overlay's key and draw (Codex, a note) | known, and no protection against it is promised |
| 8 | With the page and the game closed the overlay goes on waiting (Codex, a note) | as intended; "Close overlay", Ctrl+C and closing its window end it |
| 9 | The QA plan had old words | a new one replaces it |

The program itself was not changed by this. The limits that the checks still have stand at the top of `overlay_alone/source.rs`.

## Records

All 17 records that `capabilities.yaml` declares are there. The reviewer read `tools/overlay-program` and `official-web-app/overlay` whole and found them right, and the longer ones in part.
