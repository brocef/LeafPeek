# Server part 1: the host process for a server

## What and why

Part 1 of the LeafPeek server (parent item, "Parts"). The server talks to each player's `leafpeek host-process`; before it
can, the host process needs what the parent's spec designs for it: `R` (the last picture sent again), starting in
checking mode with no plugin running until `S` (Start), answers to asked messages (`D`, and `E` saying which message
it is about), a player's logs without details of the operator's computer, and honouring `TZ`.

## Product changes

None that a player sees yet. A program that drives `leafpeek host-process` gets these messages; `docs/displays.md`
documents them.

## Out of scope

Everything in Node; areas and halved pictures (part 6a); kept pictures (part 9); the font-set item's `B`.

## Constraints

- Design and message table: the parent's spec (`../spec/spec.md` from this item's folder), "The host process's messages", "The session service" and "Plugin pages and
  settings" (logs). Each message's exact field layout is written in this item's own spec, within the rules the parent's
  message table sets.
- Acceptance: the parent's criteria 1 to 7.
- Python only; no new dependency; nothing in `leafpeek/platform/`.

## References

- the parent's spec (`../spec/spec.md` from this item's folder): design, criteria 1 to 7, "Decisions taken without the owner".
- `leafpeek/host/process.py`, `leafpeek/engine/inputs.py`, `leafpeek/host/logs.py`.
- Blocked by: nothing.
