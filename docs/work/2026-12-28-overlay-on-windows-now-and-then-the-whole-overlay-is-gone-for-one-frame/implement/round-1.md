# Implement round 1 (2 January 2027)

Built by the Windows session on the branch `overlay-no-contest` (e43c6dac0, 979a65c93, 3c1ca7ec7, f187b0dad), merged into main as 72456e21f.

- **Steps 1 and 2:** `Contest::eased` in `stacking.rs` and its use in `canvas.rs`, with five new unit tests.
- **Step 3, the live test** on the owner's PC with the game closed, three times each. Stacking of before: placed anew at 72 of 72, 72 of 72 and 71 of 71 drawings, and the test fails. With the mend: once in 72 drawings, and it passes. The other six live tests of `own_overlay.rs` pass too.
- **Whole runs.** Windows at f187b0dad: Rust 2,032 passed, `npm test` and the site clean (1,270), browser 210, nothing failed. The Mac with the item pictures joined (b025c1a2c): Rust 2,062, npm 1,973, 51, 608, 844 and 181, site 1,281, browser 233, `test:full` 139, 622, 177 and 10, nothing failed.

**What was wrong before:** the code of the mend and its tests were written before the spec and the plan, since the owner was at the computer and could show the flicker. The live test first judged the order of the windows afterwards, which the other window could have changed by then; Codex found it, and it now counts how often Windows is asked. It also looked at the outline's rounded corner, so that its printed number of gaps said nothing.

**Records:** docs/design.md's part on stacking, and the release note. No capability changes.
