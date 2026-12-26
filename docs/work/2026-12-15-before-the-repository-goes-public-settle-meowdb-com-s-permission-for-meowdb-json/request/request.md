## What and why
The repository is private now and is meant to go public. It holds leafpeek/tables/meowdb.json: game item IDs mapped to meowdb.com's (NiaDB's) item numbers, used only to make links to meowdb's pages. Its own note says it is "Kept while NiaDB is asked for permission (2026-12-06); removed if they refuse", and design section 9 plans to ask NiaDB once the repository is public.

On 2026-12-15 an agent fetching meowdb.com for the web redesign was refused. meowdb's answer: requests more often than once every 10 seconds break its rules for automated tools, "any earlier permission no longer applies", and reusing its data needs permission by email plus a credit on every page that shows it. Its terms (checked 2026-12-01) already forbade collecting data from the site with scripts without permission, and meowdb.json's numbers were collected one page at a time.

## Decision needed (the owner's)
Before going public, either:
1. remove meowdb.json and the links it makes (recommended: it only adds links; design 9 already says removing it removes nothing else), and ask NiaDB later if links are wanted; or
2. get NiaDB's written permission first (an email from the owner to contact@meowdb.com), and add the credit they ask for.
Either way, check the other uses of meowdb in docs and code (the EXP figures quoted in design section 5, the credit line in leafpeek/tools/items.py, the progression tracker's links) against its reuse policy: individual facts with a credit linked to the exact page are allowed.

## Constraints
- No more automated requests to meowdb.com from this project's agents (recorded 2026-12-15).

## Added (2026-12-26): the owner's decision
The owner decided on 2026-12-26:

> I think we should fully remove our dependency on NiaDB entirely so that we don't need permissions. The only thing we can have safely is a link to a page on their website, which does not qualify as hosting their data. I did get in touch with the owner of osmsdataexplorer.com and have a good relationship with them, so if we want to use a third-party site's data then OSMS data explorer is the one.

This replaces the two choices above and the answer of 2026-12-18. So:
- `leafpeek/tables/meowdb.json` and everything that reads it goes. NiaDB is not asked for permission.
- Figures, names and plans that rest on NiaDB's data go, or get another source: OSMS Data Explorer or our own recordings.
- A link to a page of theirs would be allowed. A link to OSMS Data Explorer is better where it has the page.
- Players' own old session files with NiaDB's numbers stay readable.
- Git history and release 0.1.0 are not changed. They still hold the file.
- meowdb.com is never opened, by any means.
