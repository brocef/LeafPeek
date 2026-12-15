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
