---
verdict: accepted
judges: 1
---

# Review round 1

23 December 2026. The orchestrating session wrote this round.

## Who reviewed

| What | By | Result |
|---|---|---|
| 5408b686 | A code reviewer that did not write it | Eight findings, all mended by 957f30f1 |
| 957f30f1 | Codex (read-only) | One mend taken (de79f832); the others rejected, for the reasons below |
| 957f30f1, in small pieces | The local model (gemma4) | Nothing that holds |
| Every mend after 5408b686 | The orchestrating session | Sound |

**Taken from Codex:** a question of the page that could not be sent was kept until the reader ended.

**Not taken**
- **The local model: a visit can end without a second picture.** That is meant: when no newer picture comes for 2 seconds, the visit must not stay open.
- **A shop visit that never ends when pictures stop.** Tried with the real host: 3 seconds after the last picture the plugins are told that there is no picture time, and that ends the visit.
- **Pictures of the time of a long click are read late.** The next picture is at most one turn older.
- **A reader that never finishes loading** keeps the share. The player sees that it loads and can end it. How a page tells of it belongs to "Two tabs, slow computers, a stuck reader".
- **Messages that Python refuses reset the count of broken pictures.** A refusal shows that Python works.

## Runs of the tests

| Where | What | Result |
|---|---|---|
| Windows, 957f30f1 | All Python tests | 12,079 passed, 481 skipped; 139 timing tests passed on a quiet PC |
| Windows, bd1172d0 | `npm test`; the small page in a browser, the built page and the built worker | 682 and 14; 26 passed |
| Windows, 79dcc43a | The ten test files nearest to the change | 225 passed |
| Mac, bd1172d0 | All Python tests | 12,420 passed, 156 skipped |
| Mac, 79dcc43a | `npm test` with types and imports | passed |
| Mac, 79dcc43a | All Python tests, once more with the overlay's change from `main` | 12,494 passed, 156 skipped; 141 timing tests passed |

**The timing tests on the Mac** first failed by small margins while other work kept it at a load of 100 and more. On the quieter Mac all passed.

**The version** of the reader's files was the same on both computers: `0.1.0-813e2f9e70f6`.

## Found by the merge with `main`

Two tests changed the text size, which the overlay now keeps itself. They change the pictures a second instead.

## Still to come

- **Criterion 7,** Python's memory over two hours of pictures. It takes about 50 minutes on a quiet Mac, and is done before the site opens to players.
- **The real game,** by the owner.
