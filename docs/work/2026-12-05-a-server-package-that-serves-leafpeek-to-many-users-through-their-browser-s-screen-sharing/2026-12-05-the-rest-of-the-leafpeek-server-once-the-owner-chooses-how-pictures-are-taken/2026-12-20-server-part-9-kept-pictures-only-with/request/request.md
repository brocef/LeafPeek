# Server part 9: kept pictures, only with the player's consent

## What and why

Part 9 of the LeafPeek server (parent item, "Parts"). Consent (off by default, with the text the parent's spec gives), `K` in and out with its answers, the list, opening, downloading and deleting, the limits (50 a day, 200 per account, the disk's floor) and the 30-day sweep. Kept pictures live outside the account's folder, written by the session service.

## Product changes

A player may agree to keep pictures of moments LeafPeek could not read, see them, and delete them.

## Out of scope

Collecting pictures for the shipped tables.

## Constraints

- Design: the parent's spec (`../spec/spec.md` from this item's folder). Its "Decisions taken without the owner" stand. Exact message layouts are written in this item's own spec,
  within the rules of the parent's message table.
- Acceptance: the parent's criteria 48.
- Owner's decisions of 2026-12-05: 30 days, 50 a day, only after reading failures or when asked.

## References

- the parent's spec (`../spec/spec.md` from this item's folder): the design, the criteria, "Parts", and the review rounds of 2026-12-20.
- The parent's QA plan (its comment of 2026-12-20).
