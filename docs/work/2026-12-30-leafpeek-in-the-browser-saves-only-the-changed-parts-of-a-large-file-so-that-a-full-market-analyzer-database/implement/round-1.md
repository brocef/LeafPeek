# Implement, round 1

**Written at the end,** on 31 December 2026. All seven steps are in `main` (669059ed1). The writer built the large file tests of step 5, the faster opening, and steps 6 and 7. Steps 1 to 4 and the kills of step 5 were built by others: for them the tests were opened and read, and run again.

Written on the branch `next-store-parts-5-large`, in the worktree `.claude/worktrees/store-parts-5-large`, from `main` at 669059ed1.

**In short:** all 19 criteria are met, but criterion 14 not each time on Windows. The opening keeps its limit on the development Mac; on Windows 4 of 15 took longer. Nobody has tried this with a player's real records. No rejection came before this round.

## What was done

| Step | Commits | What |
|---|---|---|
| 1 | 84ec64498, 678751b57 | A failed save gives its first reason, in plain words. The site leaves out the advice about the disk when a file is too large |
| 2 | df894b10a, 79c58fbd0 | Files in memory lie in pieces of 64 KB, know which parts changed, and go in and out piece by piece |
| 3 | 8ece077cf, 93abcea0d, 4debec865 | The store has files above 64 KB in parts of 4 KB. The format is 2. A save that does not fit together is refused before anything is put |
| 4 | 92aa0756e, f3f8a5b71, f6a4b250b | Saving and loading by parts, and the test of the whole chain |
| 5 | 262f1b758 | Kills, copies that refuse, and tabs, built on Windows |
| 5 | bffe1435d, 3ca9be8b6, d8b855aca, 72062ac95 | `tests/browser/large-files.test.mjs` and its helpers |
| beside the plan | 1f690747d | The opening reads the first copy once and not twice |
| 6 | 1c14548cb, c647f3025 | The measurements below, and `tests/browser/measure/saving.mjs`, which repeats two of them with made-up data |
| 7 | a065ec0fb | The documents and records |

**Reviews:** each step had one by a fresh agent and one by Codex. What came of them stands in the comments of this item. The review of step 5 and the faster opening found nothing that blocks; its five small points are in 72062ac95.

## The 19 criteria

- **Tests** are named by their file. `store`, `hold`, `large-files`, `whole-chain` and `after-a-fault` are `tests/browser/….test.mjs`; `keeping` and `pair` are `web/library/test/reader/….test.ts`.
- **"By hand"** means a measurement of 31 December 2026 on the development Mac. Its commit is named.

| | Result | Evidence |
|---|---|---|
| 1. Size | met | **At a065ec0fb as the spec says:** exactly 200,000,000 bytes in both copies, and with one more nothing was saved. **Since step 5b of the plugin kit there are two limits,** and the criterion is judged by them (comment of 31 December, 18:33 UTC): `large-files`, "records are kept until all has exactly 180,000,000 bytes, and other files until 220,000,000 …", each with one byte more. **Firefox and WebKit by hand,** 3 times of 3 in each, with one copy and the limit of 200,000,000; not repeated with the new limits |
| 2. What is written | met | `large-files`, "of 110 MB in which 40 parts have changed …": these 40 and the list go into each copy, no value has more memory behind it than its part, and nothing is read |
| 3. A shop | met | By hand at d95946a6c, three rounds: 21.4, 18.7 and 22.0 MB to each copy in 157 s (limit 25; 0.4.0 had 3,539 to 4,423) |
| 4. Time | met | In the same rounds, middle 3.7, 3.0 and 3.5 ms (limit 20), 95 of 100 at 5.6, 4.6 and 5.6 ms (limit 60). **On Windows,** with made-up changes: middle 12.6 to 12.7 ms, 95 of 100 at 15.2 to 16.8 (the same comment) |
| 5. Killed at any point | met | `store`, "with two copies nothing that was confirmed is lost …": 100 kills by chance. "a browser killed … of a save: …": four moments for each row of the spec's table, and for one row more. "the control: a list in a transaction of its own is noticed …" and "the control: a part that is left out is noticed" are the two planted faults, and stay in the tests |
| 6. Both copies | met | `store`, "a copy that refused a part, a cut and a deletion is whole with the next save that it takes", and "when one copy's files are damaged …". `pair`, "a copy that is missing …", "… empty when a visit begins is made whole by a save of one part", "one that is deleted during the visit is not made anew", and the group "the … copy refuses a save, and a later one changes something else" |
| 7. Two tabs | met | `hold`, "a file in parts goes from tab to tab, and a tab of version 0.4 hands its data on and later says that they are newer". That no two write at once: "a part goes from one to the next …". These tabs have the reader's lock, saving and store, and not LeafPeek itself |
| 8. No room | met | `large-files`, "when the browser has no more room …": the browser itself refuses in both places. Made-up copies that refuse: `pair`, "fails when both refuse …" and "goes on with the other one when the … refuses …" |
| 9. The reason | met | `web/library/test/reader/store.test.ts`, the three tests that begin "tells …" and "breaks a transaction off …". `keeping`, "a save that the browser refuses says why in plain words" with seven rows, and "a save without an answer for 30 seconds is told …" |
| 10. 0.4.0's data | met, two cases with another size | `large-files`, "5 MB that version 0.4 kept as one value …" with two copies and with one, and the same with 130 MB. 0.4.0's own reader then says `newer` and changes nothing. **An end after one copy, and a copy that refuses,** are in `store` ("a file of version 0.4", "… over files of version 0.4") with a file of 2 MB and not of 5. A damaged new copy: `pair`, "a whole one of the lower format takes the place of the newest …" |
| 11. Changes are never missed | met | `rust/files/tests/parts.rs`: `whatever_is_done_to_files_what_is_named_makes_the_saved_ones_the_same` has the 10,000 changes by chance, and the tests after it have each case by itself |
| 12. After a fault | met | An open shop, and a save under way: `large-files`, "LeafPeek breaks while a shop is open …", both copies and a new reader. Between two pieces: `after-a-fault`, "in Node, when it breaks between two pieces of a file …" shows the old file whole in the broken program and in the next one, and "in Chromium, when it breaks between two pieces of a file, both copies have the old file after the next save, byte for byte" shows the rest. That one was written after this round's first form, in which the criterion was met in part. It found no fault. With a planted one, by which a file takes its place before its last piece, it failed: both copies had the first 131,072 bytes alone |
| 13. Memory | met | By hand at d95946a6c, 136 MB: 687 MB after the start and after 50 s of the shop (limits 750, and 20 more). Not measured again since the faster opening. In Rust: `a_file_that_grows_never_asks_for_a_large_piece_of_memory` in `rust/files/src/memory/tests.rs`. At most 1 MB at once: looked at in `large-files` (criteria 1 and 12) and `whole-chain` |
| 14. Opening | met on the development Mac, for which the spec sets its times; on Windows not each time | By hand, `tests/browser/measure/saving.mjs` at c647f3025, three runs of five visits: 1,122 to 1,341 ms (limit 1,500), at a load of 8 to 18. **Windows,** the same script in Edge at 669059ed1 (comment of 31 December, 20:07 UTC): 1,415 to 2,147 ms, and 4 of 15 visits above the limit. See "What stays open". The first save after the update, d95946a6c: 1,276, 1,631 and 1,308 ms; the reader stood still for 136 and 165 ms for the first copy and 79 and 89 for the second; the program had 560 MB |
| 15. A small player | met | `store`, "a save puts the changed parts and the list into each copy …": a small file goes as one value beside the list, "as version 0.4 did" |
| 16. Only what was taken counts | met | `keeping`, "when … while it is saved, that save has what was there at its beginning …" and "when … between the first copy and the second …", each with a part, a cut and a deletion |
| 17. A failed save loses nothing | met | `keeping`, "a cut and a deletion whose save is refused come with the next try …" and "everything is written whole when the refused save lies there all the same" |
| 18. The whole chain | met | `whole-chain`, "after each of 200 saves both copies hold what the program has …". Both faults in the boundary were planted again for this round, "newer or equal" and one number too far: the test failed for each, and passed without them |
| 19. Damage that shows late | met | `large-files`, "a file whose last part has a wrong length in both copies is named alone …", with both answers. `keeping`, the group "a last part of a wrong length" |

## Test result

**Run for this round,** on 669059ed1 on the Mac, no failure and nothing left out:

- `store`, `hold`, `large-files`, `whole-chain`, `after-a-fault`, `reader`, `room` and `deleting` in Chromium: 94 tests. In the 100 kills there were 723 saves. Chromium deleted the first copy 4 times, and nothing that was confirmed was lost.
- `web/library/test/reader`: 670 tests.
- `cargo dev test files`: 45 tests. `cargo dev test web`: 95.

**Before it,** on the Mac:

- `npm test` at b2b46f7de: 1,969 tests, and 111 in Node.
- The whole Rust run (1,789), all browser tests (188) and the site's with `test:full`, on the branch `next-kit-5b`, which holds this item up to a065ec0fb. The orchestrator ran and told these; the writer did not see them.

**After the test for criterion 12:** `after-a-fault`, `whole-chain` and `large-files`, which use the same helpers: 16 tests, no failure.

After the runs on 669059ed1 `main` at dd8393da0 was joined, for the numbers of Windows. It also changes the Market Analyzer's groups of gloves, and nothing of this item. Only the three files above were run again after that.

## What the plan and the spec got wrong

- **The opening was too slow as designed.** Each copy was looked at, and the better one read once more. 110 MB took 1,424 to 1,524 ms, so one visit missed the limit. Now the first copy's files go into the folder while it is looked at. Reading both copies at once was tried and gained nothing. The spec's "Risks" says so.
- **The first save after the update stops the reader for longer than the spec said:** up to 0.17 s for a copy, and not some 0.13. Corrected.
- **A damaged file is not "given back at once", and something can have to be taken out again.** Both sentences in the spec, Design, 5, are corrected.
- **The end of a connection counted as damage.** That fault was older than this item. The review of step 3 found it, and step 4 mended it.
- **A whole copy of the lower format was not to stand in for a damaged new one.** The player would have been asked although a good copy lay there. Decided otherwise on 31 December (Design, 8).
- **No copy has to be made to refuse for criterion 8.** The browser's own limit works in both places, when it is set before anything is opened. Corrected in the plan.
- **The kills have four rows and not three.** The older row, data of the first version, stayed.
- **The limit of 200,000,000 bytes did not last.** Step 5b of the plugin kit has two others. The spec stays as it was written, and the comment on criterion 1 says how to judge it.

## Records and documents

- **Capabilities,** as `capabilities.yaml` declares: `apps/reader-in-browser` and `official-web-app/kept-between-visits`. No taxonomy term changed.
- **Documents:** `docs/design.md` (12.5 and the review history), `docs/displays.md`, `docs/browser-reader.md`, and the release note of this item. A comment tells the plugin kit's item what its steps 5a and 5b use from here.
- **Looked at and not changed:** `docs/compatibility.md`, `docs/privacy.md`, `docs/plugins.md` and `README.md`. Where the files lie, for whom, and who can see them stayed the same.

## What stays open

- **The opening on Windows** is at the edge of its limit, on a quick computer with little else running: in the middle 1,494, 1,470 and 1,465 ms in three runs, and 4 of 15 visits took 1,553 to 2,147. A slower computer will go over it. What the time goes into there was not looked at.
- **`large-files.test.mjs` in Edge.** No result of it is known to the writer. The kills and the tabs ran there (comment of 31 December, 09:57 UTC).
- **The opening on a very busy computer takes longer than the limit.** At a load of 26 to 29, with 77 to 89 % of the processors in use, 110 MB took 2,422 to 3,657 ms. In another run that began at a load of 14, two of five visits took 2,304 and 2,154. The spec sets its times for a computer with nothing else running. Saves kept their limits in both runs.
- **The opening when the second copy is the better one** was not measured. There are still three readings then.
- **Nobody has tried it with a player's real records.** All large databases were made up, and the shop in the measurements was a recorded one. The QA plan (comment of 30 December, 18:31 UTC) has the steps for a person.
- **Not tried either:** a computer with little memory, a disk that is really full (that has an item of its own), and weeks of use.
- **For a release:** the reader of 0.4.0 leaves the new data alone and does not show them. Going back to it would hide the players' records until the newer version is there again.
