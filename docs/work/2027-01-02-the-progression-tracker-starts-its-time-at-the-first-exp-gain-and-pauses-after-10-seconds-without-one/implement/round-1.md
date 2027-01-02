# Implement, round 1

Branch `tracker-fighting-time`, worktree `D:/LeafPeekTesting/fighting` on the Windows PC. Not merged.

## What was done

| Step | Done |
|---|---|
| 1. The 12 runs with the switch off | `plugins/test/tracker-not-away.jsonl.gz`, made with the plugin as it was before the rule changed. Both books are played without the old pause: 479 and 12 runs |
| 2. What is a sign | `plugins/progression_tracker/fighting.ts` with 12 tests |
| 3. The rule, the switch, the two states | `session.ts`, `tracker.ts`, `panel.ts`, `card.ts`, `kept.ts`, `plugin.yaml`; 41 tests in `plugins/test/progression-tracker-time.test.ts` |
| 4. The labels per fighting hour | `panel.ts`, `card.ts`. In one commit with step 3 |
| 5. Documents, capability, tasks | as in the plan, but for the pictures (below) |
| 6. The recordings through the plugin | below |

## Tests, run on 2 January 2027 on Windows

| What | Result |
|---|---|
| `test/books.test.ts` and `test/progression-tracker*` in `plugins/` | 633 passed, 2 skipped |
| Type check of `plugins/` | clean |
| `web/library`, `test/pages` | 439 passed |
| `tests/browser/overview.test.mjs` | 18 of 18 |
| `tests/browser/progression-tracker-in-a-page.test.mjs` | 7 of 7 |
| `tests/node/plugins-use-the-kit.test.mjs` | 7 of 7 |
| `cargo test -p leafpeek --test old_folder` | 4 of 4 |
| `cargo test -p leafpeek-web`, with its features, `page::` | 12 of 12 |
| `cargo fmt --check`, clippy of these two packages, `check-rules .` | clean |
| `tcw validate` | 0 errors |

**Not run:** the whole of `npm test`, `npm run test:browser`, `cargo dev test`, clippy of the whole workspace, and the official web app's tests.

**Faults planted in the code,** to see the tests fail: 7 in `fighting.ts` and 19 in `session.ts`, `tracker.ts` and `card.ts`. Four went unnoticed at first. Three have tests now that notice them: the rates not counted from the first sign, the card's numbers made anew at each sign, and time counted before the gain from an EXP that was not read at Start. The fourth showed a part of `card.ts` that did nothing, and it is gone.

## The recordings (criterion 16)

The values that were read from the recordings, played through the built plugin on this PC.

| | Length | Counted | Wanted |
|---|---|---|---|
| Hunting | 464 s | 457 s, and no wait inside a stretch | at least 440 s |
| No fighting | 692 s | 25 s | at most 30 s |

- **457 is a little too good.** The time jumps forward at a sign, so up to 8 seconds of the way before one stretch are in it. Without them it is 449.
- **The first try gave 37 s without fighting.** In one recording the character is changed twice, and the script that plays the values had left out LeafPeek's word of a new character and made the change a gain of EXP. With what LeafPeek did tell there, it is 25, as worked out in the spec.

## What the plan or the spec got wrong

- **The card's height.** With letters 3% further apart "Mesos per fighting hour" takes two lines in a window 700 wide, and the card grew while it asked for the inventory. Below 800 it keeps 32 pixels more free (`web/library/src/styles.css`).
- **The pictures of the README.** The plan wanted `overview.png` and `overlay-tracker.png` made anew. `cargo dev readme-pictures` no longer makes them, since the Tracker is not in that program. They still show "EXP per hour".
- **The settings file of 0.3.0** does not stay as it was to the last byte: LeafPeek adds the new setting. All values in it stay, and the test says so now.
- **The card's numbers** go by the pause and the time without the game alone. The spec had named the wait too, which would have made them anew at every wait.
- **The task `win-player-away`** asked the owner for an absence longer than the old two minutes. The plan had missed it. It is gone; it had no result.

## Records

- Capability `plugins/progression-tracker`: description and gaps. `helpers/rates`: one word of its example.
- New collection tasks: `boss-normal-attacks` and `hunt-few-monsters`.

## Open

- Nothing of this was tried in the game.
- Whether 20 seconds are right, which the log lines of some evenings will tell.
- New pictures for the README.
