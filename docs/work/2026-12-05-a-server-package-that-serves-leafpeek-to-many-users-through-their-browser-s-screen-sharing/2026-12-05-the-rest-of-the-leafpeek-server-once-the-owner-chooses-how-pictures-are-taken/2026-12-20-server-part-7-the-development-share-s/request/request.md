# Server part 7: the development share's page rebuilt on the share kit, and browser-check's own page removed

## What and why

Part 7 of the LeafPeek server (parent item, "Parts"). Decision 5: `leafpeek browser-share`'s page becomes a React page in `web/local-app` built on the share kit, so the development pair tests the same picture-taking code as the server; its protocol is extended for halving, areas and `W`; `leafpeek browser-check` keeps `--shared` and loses its own HTML page.

## Product changes

browser-share's page looks different (a React page); `leafpeek browser-check` without `--shared` is gone.

## Out of scope

Anything on the server.

## Constraints

- Design: the parent's spec (`../spec/spec.md` from this item's folder). Its "Decisions taken without the owner" stand. Exact message layouts are written in this item's own spec,
  within the rules of the parent's message table.
- Acceptance: the parent's criteria 43 and 44.
- The owner decided "React, and no plain HTML pages" (2026-12-05); this removes the last two plain pages in the tools.

## References

- the parent's spec (`../spec/spec.md` from this item's folder): the design, the criteria, "Parts", and the review rounds of 2026-12-20.
- The parent's QA plan (its comment of 2026-12-20).
