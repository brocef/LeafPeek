# Implement round 2: item icons fetched when first shown, steps 1 to 5 of 10

**This round covers steps 1 to 5 of the new plan.** Round 1 was of the old plan, whose packed file is not in this branch. No display draws an icon yet.

- **Left:** 6 (the web library) and 7 (the test plugin), which are merged together with these; 8 to 10 (the overlay). Steps 6, 7, 9 and 10 waited for
  `part-tone`, which was merged on 2026-12-22.
- Branch `item-icons`, worktree `.claude/worktrees/item-icons`. It answers no rejection.

## What was done

1. **Tests cannot reach the internet.** `tests/conftest.py` refuses a connection to another computer and a lookup of its name, and fails the test even
   when the test hides it. In programs the tests start, https goes to a closed port on this computer.
2. **Shared names.** `leafpeek tables icons` writes `shared-icons.json`: 56 names, 3,075 bytes, from OSMS's repository at commit c1c5beef of 2026-12-17.
   `leafpeek.tables.icons.find` gives the ID whose icon shows an item.
3. **The check, the view's `item` and the kit,** as on `item-pictures`.
4. **Fetching and keeping:** `leafpeek/host/item_icons.py`, `ItemIcons`.
5. **The host** (the view's `icons`, the message `icons`, the setting `item_icons`), **the page's server** (`/item-icons/<ID>-<hash>.png`), `leafpeek run` and
   `leafpeek browser-app`.

## Criteria

- **Met, with tests:** 1 to 4, 6 to 12, 14, 16, 18. **The Python half:** 5, 13, 17. **22:** all but the credit at the foot of Settings (step 6).
- **15, 19 to 21:** later steps.

## Tests, run just now

- 38 test files (the guards, tables, UI parts, host, host process, web page, browser app, settings, run, rules and the new ones), `-n 2`:
  **3169 passed, 3 skipped.** Their timing tests in one process: **98 passed, 2 skipped.**
- After step 1, every test file that uses the network or starts a program was run: 2257 passed, 8 skipped. **None needs the internet.**
- `check-rules leafpeek/`: no forbidden names. `tcw validate`: 0 errors, 0 warnings. The full suite was not run.
- **The guard was seen to refuse:** its 9 tests failed without it.
- **52 rules of the new code were broken one at a time.** 5 were not noticed at first; four got a test. The fifth, a second look at the size inside
  the download's loop, changes nothing, since the loop never reads more than the limit and one byte.

## What a stranger's file does

- **All 6,660 real icons** of the copy of 2026-12-22 pass the check, with every visible pixel the same.
- **365,993 files damaged at random** in 12 seconds (seeded; bytes changed, cut, added, and blocks changed under correct check sums): 320,956 refused, 45,037
  taken as whole small pictures. Nothing else was raised, and the slowest took 1.9 ms.
- **One real download** by hand, item 2000000, through the built code: fetched, kept, the same pixels as the repository's file, and read from the
  folder by a second `ItemIcons` with no request.

## What the plan or spec got wrong

The spec is changed in each case.

- **One thread that looks in the folder and downloads** would let a kept icon wait for the network. One thread looks and two download.
- **After a pause** two downloads would begin at once. One is tried alone until one works.
- **"In colour"** did not say about palettes and interlaced pictures. Both are refused; no icon is so.
- **A connection that ends early** is tried again later, not counted as a bad picture.
- **`Sec-Fetch-Site: same-site`** is refused too: another page on this computer sends it.
- **Off and on again** forgets what was asked for, so step 6 must send missing IDs again when `icons` is `null` no longer. The plan says so now.
- **30 days** are counted when LeafPeek first reads the file, so one that runs for longer renews nothing until it starts again.
- **10 seconds for a picture** is looked at when a part arrives: a silence at the end can add 5.
- **The guard** also covers the other ways to look up a name or send, not only the two events named.

## For the next steps and the owner

- The owner reads the new paragraph of design section 2 before the merge.
- `AGENTS.md` is not changed: its two lines are in the builder's report.
- `web/library/test/pages/core-declarations.json` has no `item_icons` yet (step 6).

## Records

- New term `item-icon`; new capability `host/item-icons`, `Partial` until a display draws icons; changed `apps/displays`. `apps/overlay` and
  `tools/plugins-web-page` change with the steps that draw.
- Documents: `README.md`, `CONTRIBUTING.md`, `docs/design.md`, `docs/displays.md`, `docs/plugins.md`, `docs/game-data.md`, a release note. `docs/look.md` waits for step 6.
