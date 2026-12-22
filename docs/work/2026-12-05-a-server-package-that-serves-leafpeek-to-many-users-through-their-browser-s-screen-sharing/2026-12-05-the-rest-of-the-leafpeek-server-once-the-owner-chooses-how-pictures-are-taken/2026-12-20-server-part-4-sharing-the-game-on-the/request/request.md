# Server part 4: sharing the game on the server's page, and the plugin pages over the WebSocket

## What and why

Part 4 of the LeafPeek server (parent item, "Parts"). The share kit (`web/library/src/share/`) and the share page: whole pictures at two a second from a worker, `again`, the check step with no plugin running until Start. The session service's host processes through the launcher: admission and "The server is full", replacement with generations and the gate, 60 seconds of grace, restart once, answers, the size bound and the whole picture's waiting slot, views to pages, the time zone's check. The library's pages over the WebSocket; "LeafPeek cannot see the game".

## Product changes

A player shares the game's window on the server's page, checks what LeafPeek reads, presses Start and sees their plugins.

## Out of scope

Sending less (parts 6a and 6b; this part works on a local network); limits and the record of shares (part 5); the pages' look (the server's pages item).

## Constraints

- Design: the parent's spec (`../spec/spec.md` from this item's folder). Its "Decisions taken without the owner" stand. Exact message layouts are written in this item's own spec,
  within the rules of the parent's message table.
- Acceptance: the parent's criteria 22 to 32.
- The share kit is new browser code that takes pictures: a person reviews every change to it against design section 2. Blocked also by the font-set item (`B`, the browser's system) and plugin-architecture part A (the kind of share); those two decide `B`'s fields together.

## References

- the parent's spec (`../spec/spec.md` from this item's folder): the design, the criteria, "Parts", and the review rounds of 2026-12-20.
- The parent's QA plan (its comment of 2026-12-20).

## Added 2026-12-21

The owner asked (2026-12-21) for the browser share to send pictures as fast as the reader keeps up, instead of a fixed two a
second: the reader says "ready for more" as soon as a picture starts arriving, with at most one or two pictures on the way.
That is the item `2026-12-21-the-browser-share-sends-pictures-as-fast-as-the-reader-keeps-up-instead-of-a-fixed-two-a-second`
(under the server epic). It contradicts the parent spec's decision 2 ("Two pictures a second, not four") and its "Pictures"
paragraph (the share kit's worker keeps the 500 ms pace), and may meet its limit of 10 pictures a second from a client. This
part's spec takes the scheme that item settles, instead of the fixed pace. The parent spec is left as written until then.

## Added 2026-12-22, from the item on the browser's system

- The session service sends `B` with what the share page says about the browser **before a share's first `P`**. A `B` that comes later takes effect at the next `P`, not at an `R`.
- LeafPeek is updated before the server: an older `host-process` ends with code 2 at a kind it does not know.
