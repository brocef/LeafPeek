# Implement, round 2

Answers `review/round-1.md`.

## What was done

| The review's point | Now |
|---|---|
| 1. One program collects into a folder | `docs/recordings.md`, "The lines", says it, what a second program does, and how that one can collect again |
| 2. Answers for an earlier run | `docs/recordings.md`: only an answer with the request's number ends its wait |
| 3. The two capabilities | Their last sentences name `leafpeek run` without the variable, the site with `--plain`, and what players are given. `development-tasks` has exact and a browser's pictures, and that the site offers captures alone |
| 4. A held answer's number | It is given before the site is asked |
| 5. The measurement | A step that is open when the numbers are asked for is closed first. The longest step of all while reports were saved is held against the limit, with the longest handing over of a picture added |

**The smaller points:**

- The whole-way test checks that the secret is 64 hexadecimal digits, and that the report the panel names is the one on the disk and the only one.
- LeafPeek keeps no `Blob` in the browser. The search stops with an error if it meets one, so this cannot change unseen.
- `results.test.ts` has a task folder of its own.
- With `--plain` the overlay joins as well, and no view that it gets holds the plugin.
- `docs/recordings.md` names `pictures` in a report's line, and says that the count of left-over folders is fresh after each answer. `docs/privacy.md` names the setting `data_folder`.
- **How much the kept data may grow in the test of criterion 14:** all files together, but for logs, by less than a twentieth of the saved picture's file. The list of files has to be the same as before.

## Criterion 13, measured again

Three runs on the Windows computer with the game closed:

| Milliseconds | Run 1 | Run 2 | Run 3 |
|---|---|---|---|
| A step without reports, the middle | 17.5 | 17.6 | 17.6 |
| The longest step of all while 20 reports were saved | 24.7 | 26.4 | 25.8 |
| Handing the picture to the browser, the longest | 8.9 | 8.6 | 8.1 |
| **Longer by, both together** (limit 50) | 16.1 | 17.4 | 16.3 |

4.00 pictures a second were read with reports and without.

The plan and `docs/browser-reader.md` have these numbers in place of the first ones.

## Tests

On Windows, with `main` at 63803a209 joined in, 0 failed in each:

| | Passed | Left out |
|---|---|---|
| The site's group `dev`, in Edge without a window, through a change that is not committed | 9 | 2 |
| `npm test` at the top | 2,115, and 117 of Node's | 4 |
| `tests/browser/development.test.mjs` and `reader.test.mjs` | 6 | 0 |
| The site's `npm test` | 1,184 | 11 |
| `cargo test -p leafpeek-dev --test repository` | 71 | 0 |

Round 2 itself changes no Rust and nothing under `web/`. The built files, made anew after the joining, are those of `main`. The whole Rust run was not repeated.

## What the plan or spec got wrong

Nothing new. Round 1 measured only the steps that take a picture against the limit, and so would have missed a slow step beside them.
