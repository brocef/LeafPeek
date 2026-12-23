---
verdict: accepted
judges: 5
---

# Review round 1

23 December 2026. The orchestrating session wrote this round.

## Who reviewed

| What | By | Result |
|---|---|---|
| Steps 1 to 3, the pages | A code reviewer, before their merge | Five findings, settled in implement round 2 |
| Steps 4 to 6, the reader's files, at 9ace30aa | A separate reviewer that did not write the code, with trials of its own in Docker | DONE: nothing must be mended, three findings that should be |
| f6e38ca9, the mends of those three | The orchestrating session, which read the whole change to `container/` and `shared/` | Sound: a start without room removes only what it brought, or what a good start would remove too |

## Acceptance criteria

- **1 to 8 and 15,** the pages, the welcome, the account and the notices of the library: met since the first merge (cfa7add6). Their tests pass with the files too.
- **9 to 14,** the files, the volume and the version: met, by the reviewer's judgement one by one. It tried about 50 addresses to get out of the folder, and found no way. For 13 it did not repeat the two real builds; `test:full` did.

## Runs of the tests

| Where | What | Result |
|---|---|---|
| Mac, f6e38ca9 | `npm test` | 349 passed |
| Mac, f6e38ca9 | `npm run test:full` | 1, 359 and 36 passed |
| Mac, f6e38ca9 | `npm run test:container` | 58 passed |
| Windows, f6e38ca9 | `npm test` | 349 passed |
| Windows, f6e38ca9 | the project `database` | 354 passed, 5 skipped, each about SIGTERM |

## Not proved until there is a real reader

- That the reader runs under this policy (child 4), and the whole way (child 7).
- The time and the room that real files take, and what the flush costs on a rented server.
- An open page of the old version that loads its files after an update. It was tested by requests alone.

## For later

- 2026-12-23-web-app-a-version-counts-as-started.
- While the disk has no room, Docker starts the server again and again, and each try fills the disk for a moment. Left as it is: the message says what to do.

**Capabilities:** `official-web-app/plugin-pages` and `profile` stay Partial, and their words hold.
