# Implement, round 1

Branch `page-without-game`, worktree `.claude/worktrees/page-without-game`. All seven steps of the plan.

## What was done

1. **LeafPeek's program can look** (2b86f8e12, 41cf257a1): of its own plugins only those run whose manifest says `without_game: true`, today the Market Analyzer. Every change to another plugin is refused, also loading or removing one from a file.
2. **The reader's option `looking`** (abb8acf45) and 3. **the library's pages** (b03a33859).
4. **The measurement** (7ff264275), on the Mac, with 196 MB of records: 1,353 MB at most over five rounds of looking and sharing (limit 1,500), and 0.45 s more from the window to the first look (limit 2). Sharing five times without looking takes as much.
5. to 7. **The official site, documents and records** (fbeb1822b, 96c11541b, 6c9b740a2): the button "Look up prices without the game", and the handover to a shared game.
8. **After the reviews** (297edbea8, 36d32a23f, 25c9ed2a8): four mends, 300 evenings by chance as a test of the site, and a stricter browser test.
9. **After `main` came in twice** (09b28f958, 420ab994b): tests that had leaned on the Debugger and the Progression Tracker inside the program play the plugins that the page shuts in.

## Tests

On 420ab994b, 1 January 2027, on the Mac: Rust 2,000 passed, 28 left out; the site 1,280. On 034347aa3, after which only tests changed: npm 1,961 + 51 + 328 + 581 and 126 in Node, browser suite 213 with 2 left out, the site's `test:full` 139 + 622 + 177 + 10 with 6 left out. Windows is in the review round.

## What the plan or the spec got wrong

- It did not say what happens when the looking reader itself stops while the chooser is open or during its last save. The share goes on then, and the check says so.
- The two workers' messages come in no fixed order, so for 3 seconds after the handover nothing is said of another tab.
- The question about damaged files and the older copy came into `main` meanwhile. The looking reader asks it in the same words.
- The time of a share began with the looking reader's messages, so a slow last save led to a false "cannot see the game". Found in the review.

## Records

The four capabilities that `capabilities.yaml` names.

## Left out

- "Under the mouse" and "Shop open now" stand empty while no game is shared, and push the search result down. To be settled when the Market Analyzer moves to TypeScript.
- More than five rounds of looking and sharing were not measured.
- The Progression Tracker has no page without a game. The owner was told and did not object.
