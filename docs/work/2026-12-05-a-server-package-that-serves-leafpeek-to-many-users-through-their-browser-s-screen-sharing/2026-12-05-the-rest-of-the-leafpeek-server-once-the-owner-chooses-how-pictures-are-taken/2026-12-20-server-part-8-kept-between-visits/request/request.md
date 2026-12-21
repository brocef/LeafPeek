# Server part 8: kept between visits: account folders, deleting an account, the account page, /settings and /logs

## What and why

Part 8 of the LeafPeek server (parent item, "Parts"). Account folders; durable account deletion (a "deleting" state that survives a crash, the host process ended first); the account page's data; `/settings` and `/logs`, with logs opened without following links; the folder-size warning; upgrades written down.

## Product changes

A player's plugin data, settings and plugin choices are still there when they come back, and go with their account.

## Out of scope

Kept pictures (part 9); the overlay's pairing (plugin-architecture part C, which opens `/settings` and `/logs`).

## Constraints

- Design: the parent's spec (`../spec/spec.md` from this item's folder). Its "Decisions taken without the owner" stand. Exact message layouts are written in this item's own spec,
  within the rules of the parent's message table.
- Acceptance: the parent's criteria 45 to 47.


## References

- the parent's spec (`../spec/spec.md` from this item's folder): the design, the criteria, "Parts", and the review rounds of 2026-12-20.
- The parent's QA plan (its comment of 2026-12-20).
