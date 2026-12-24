# Implement round 1

Merged into `main` as `5926d27a` on 2026-12-23, and online at https://leafpeek.app since 22:10 the same evening. Built on the Windows PC, on top of the deletion of accounts.

## What was set by hand, once

- **At Supabase:** the table `players`, with the text that `npm run site -- players` prints. The orchestrator ran it, with the owner's approval. Looked at afterwards: row security is on, the app's user alone has rights, and a row goes with its account.
- **At Vercel:** `LEAFPEEK_CONTACT`, which the privacy notice needs.

## Mended after the reviews

1. A second press after a lost answer sends the same report again under the same id, whatever its details are by then.
2. When no answer came, the page says that it may have been sent or not. Before, it said that it was not.

## Test results

| | Mac | Windows |
|---|---|---|
| All Python tests | 12,502 passed | 12,163 passed |
| Timing tests | 141 passed, on the merged `main` | 139 passed |
| Library, and local app | 762 and 14 | not run |
| Site: plain, build, database, browser | 636, 97, 354, 89 | 625, 50, 351, 88 |
| Containers | 62 | not possible there |

The Mac's full run was at `0b2023a6`. After the two mends (`5e40bb8b`) its plain tests, the build and the reports' own browser tests were run again.

## Reviews

Codex and the orchestrator, for the server's part and the page's.

## Tried on the real site

The owner sent one problem and one suggestion. `npm run site -- feedback` lists both.

## Still open

- One long problem in letters outside the Latin alphabet, sent on the real site (`docs/official-site.md`).
- Nobody is told when a report comes in. The owner was asked whether they want that.
