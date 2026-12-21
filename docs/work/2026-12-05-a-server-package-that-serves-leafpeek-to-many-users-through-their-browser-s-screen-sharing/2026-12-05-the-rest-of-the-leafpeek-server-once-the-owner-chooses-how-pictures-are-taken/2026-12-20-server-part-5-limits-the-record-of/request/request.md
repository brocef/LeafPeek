# Server part 5: limits, the record of shares, ending a share from the server, and stopping for an upgrade

## What and why

Part 5 of the LeafPeek server (parent item, "Parts"). The limits on messages, connections and addresses (the client's address from the proxy's header, trusted only from the proxy, with an `ALERT` otherwise); ending idle shares; the record of shares in Postgres with why each ended; ending a share from the server with a reason the player sees; counting bytes and pictures per connection, with the "share started" and "first values" log lines; stopping every host process for an upgrade.

## Product changes

A player sees why a share ended; an operator gets limits, counts and alerts. The public server item builds its queue on this.

## Out of scope

The waiting queue and session time limits (the public server item).

## Constraints

- Design: the parent's spec (`../spec/spec.md` from this item's folder). Its "Decisions taken without the owner" stand. Exact message layouts are written in this item's own spec,
  within the rules of the parent's message table.
- Acceptance: the parent's criteria 33 to 37.


## References

- the parent's spec (`../spec/spec.md` from this item's folder): the design, the criteria, "Parts", and the review rounds of 2026-12-20.
- The parent's QA plan (its comment of 2026-12-20).
