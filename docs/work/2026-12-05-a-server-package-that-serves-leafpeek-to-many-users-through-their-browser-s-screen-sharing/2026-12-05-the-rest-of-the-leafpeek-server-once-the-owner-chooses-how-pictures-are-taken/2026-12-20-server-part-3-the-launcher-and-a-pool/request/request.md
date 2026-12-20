# Server part 3: the launcher and a pool of host users, so that one account's host process cannot reach another's

## What and why

Part 3 of the LeafPeek server (parent item, "Parts"). Decision 4: one operating-system user per account, from a pool. The pool in the image; the container's entrypoint that starts the launcher as root; the folders' modes (setgid); the launcher's start, end and recovery; walking without following links, closed folders included; cleaning a pool user's leftovers; the memory limit on the whole process tree; the network denied to host processes. Tested by starting host processes through the launcher directly, before any share exists.

## Product changes

None that a player sees: players' data is kept apart on a server.

## Out of scope

Starting host processes for shares (part 4).

## Constraints

- Design: the parent's spec (`../spec/spec.md` from this item's folder). Its "Decisions taken without the owner" stand. Exact message layouts are written in this item's own spec,
  within the rules of the parent's message table.
- Acceptance: the parent's criteria 16 to 21.
- The launcher runs as root: a person reviews every change to it, as with the platform layer (design section 2). System packages it needs wait for the owner's review. This item's plan must check, in the container, which rights each step needs and what the kernel does at the memory limit.

## References

- the parent's spec (`../spec/spec.md` from this item's folder): the design, the criteria, "Parts", and the review rounds of 2026-12-20.
- The parent's QA plan (its comment of 2026-12-20).
