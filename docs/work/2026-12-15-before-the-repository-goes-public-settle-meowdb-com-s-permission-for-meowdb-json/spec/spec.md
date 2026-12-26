# Spec: LeafPeek holds and uses nothing of NiaDB's

## Capability changes

None. No capability names the links. "See and update the tables of items and maps" (`tools/items`) stays true: `leafpeek items --find` still finds
the same items and maps.

## Problem

The owner decided on 2026-12-26 that LeafPeek stops depending on NiaDB (meowdb.com), so that it needs no permission of theirs (the request's
"Added"). Today it still holds or plans to use:

- **106 of their item numbers**, `leafpeek/tables/meowdb.json`, read by `items.meowdb_url` (`leafpeek/tables/items.py:203-219`).
- **Links to their pages** in `leafpeek items --find` (`leafpeek/tools/items.py:14, 47-54`), for items by those numbers and for maps by the
  game's own map ID (`leafpeek/tables/maps.py:12, 54-56`).
- **Two EXP figures** in design section 6.5 (977,471 at level 56, 5,684,790 at level 89), which the reference project took from them.
- **Plans** to ask them for their EXP table (design section 11, open question 8).
- **Example numbers:** one in a test of old session files (`tests/test_progression_tracker.py:243`).

Found while looking, and used below:
- **OSMS Data Explorer has the EXP table**, levels 1 to 119, in its site's code (`tabs/formulas-cot2.js` in
  https://github.com/ohmi69/osms_datamine_dashboard, MIT licence). It says that the figures were read out of the game client. All eleven levels
  measured in our own recordings, 22 and 40 to 49, fit it (work item 2026-12-17-narrow-the-exp-need-check-…).
- **OSMS has an address for each item and map** by the game's ID. Its own "Copy link" button writes
  `https://osmsdataexplorer.com/#<tab>?q=id%3A<ID>` (`lib/utils.js`, `makeDeepLinkButton`), with the tab `maps`, `items`, `equipment` or `cashshop`.

## Goals

1. `meowdb.json`, `items.meowdb_url` and `maps.meowdb_url` are gone, with every use, test and mention in current documents.
2. `leafpeek items --find` links to OSMS's page of each item and map instead.
3. Each figure or plan that rested on NiaDB's data names OSMS or our own recordings as its source.
4. `docs/game-data.md` says where the content of every table comes from.
5. A test keeps NiaDB's data and name out of `leafpeek/`, and so out of the reader's files for the browser, which are packed from there.

## Non-goals

- Git history and release 0.1.0, which hold the file (the owner's decision).
- Finished work items, and the older entries of the design's review history. They are history.
- Building the EXP table.
- Opening meowdb.com, for any reason.

## Design

- **Links.** `items.osms_url(id)` and `maps.osms_url(id)` replace the two old functions. An item in OSMS's Cash Shop file goes to `cashshop`, other
  equipment to `equipment`, the rest to `items`, as OSMS's own tabs divide them. An ID that the table lacks gives None. `--find` prints a link for each ID of a
  name, since each has its own page; before, only the first with a link was shown.
- **No link to NiaDB stays.** It would be allowed, but nobody needs it once OSMS's page is there.
- **Old session files** with NiaDB's numbers are still read, and the numbers dropped (`progression_tracker/main.py:329`). Only the comment stops naming the site.
- **The guard** reads every text file under `leafpeek/`, so no exception list is needed.

## Acceptance criteria

1. `git grep -il -E "meowdb|niadb" -- leafpeek web guides examples tools official-web-app README.md` finds nothing. In `tests/` only the guard matches. In
   `docs/`, outside `docs/work/`, only `docs/design.md` (the decision in section 11, open question 8, the review history) `docs/game-data.md`'s note on what was removed and this item's release note match.
2. `leafpeek items --find "Red Potion"` prints OSMS's pages for 2000000 and 2000007, and `--find henesys` prints one for each map.
3. The guard fails when a file under `leafpeek/` names the site.
4. An old session file with numbers under `id` still loads, and they are dropped (existing test).
5. The reader's test in a browser passes with the new package.
6. Each unfinished work item that planned to use NiaDB's data has a comment with the decision.

## Risks

- **OSMS may change its addresses.** Then a link opens its first page. Nothing else depends on them.
- **The EXP table is in OSMS's site code, not in the files it offers for reuse** (`data/api/`, CC BY 4.0). Whoever builds the table should agree the credit with
  OSMS's owner first; design section 11 says so.
- **Programs that call `items.meowdb_url` or `maps.meowdb_url` stop working.** `docs/game-data.md` offered both, so the release note names the replacement.
