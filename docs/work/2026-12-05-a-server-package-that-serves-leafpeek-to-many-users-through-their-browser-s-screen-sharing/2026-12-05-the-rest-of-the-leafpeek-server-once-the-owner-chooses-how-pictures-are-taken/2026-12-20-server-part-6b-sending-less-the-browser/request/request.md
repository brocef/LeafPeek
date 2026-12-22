# Server part 6b: sending less, the browser half: the share kit halves, finds the start, skips unchanged areas, within 5 megabits a second

## What and why

Part 6b of the LeafPeek server (parent item, "Parts"). The share kit halves pictures by the engine's rule, finds the block start for every picture, and sends only what changed since its last picture, as `H`, following what `W` asks; the session service passes every `H` on in order. The owner's live measurement: at most 5 megabits a second in every whole minute while trading in a shop.

## Product changes

Sharing the game fits a home connection's upload.

## Out of scope

Changing the message `H` or `W`: part 6a's spec settles both.

## Constraints

- Design: part 6a's spec for the messages and for what the kit and the session service do (its sections 2 and 7 to 12), which goes before the parent's "Sending less"; for the rest the parent's spec (`../spec/spec.md` from this item's folder). Its "Decisions taken without the owner" stand. Exact message layouts are written in this item's own spec,
  within the rules of the parent's message table.
- Acceptance: the parent's criteria 39 to 42.
- A miss of criterion 41 stops this part: its report gives the numbers to the owner, who decides what comes next. The goal is not bent. The share kit's changes are reviewed by a person against design section 2.

## References

- the parent's spec (`../spec/spec.md` from this item's folder): the design, the criteria, "Parts", and the review rounds of 2026-12-20.
- The parent's QA plan (its comment of 2026-12-20).

## What to build, from part 6a's spec (2026-12-22)

Part 6a's spec is `../2026-12-20-server-part-6a-sending-less-the-python/spec/spec.md` from this item's folder. Its section 12 lists all of this exactly; where the two differ, it counts.

**The kit, for each new picture from Chrome**
- **Halves it** by the engine's rule when `W`'s `scale` is 2: `_scale`'s test first, then the start with the least spread around `W`'s `bar`, which is never `null` then. The exact rows, columns, tie and rounding are in section 12.
- **Compares it** with the picture it holds, which is what it last sent. A pixel counts as changed when blue, green or red differs.
- **Sends one `H`**: a whole or a part, by section 7's rule. Its head names the picture it builds on by a checksum (CRC-32 over blue, green, red of the held picture, row by row, without alpha), or `null` for a first whole.
- **Adds the check strip** when it is due (section 8), from column `(width − 1,584) ÷ 2`, rounded down, also for an odd width.
- **Sends a `P`** for a new share, another size, a wish for `P`, and as long as no `W` with a `scale` speaks of its size.

**Wishes and new processes**
- Each new wish number is met once, from the last picture when Chrome gives no new one. The process repeats a wish every 10 seconds until it is met.
- A `W` whose number is not above the last one's comes from a new process, which knows nothing: the kit forgets all it holds and begins with a `P`.

**The session service**
- Drops, replaces and reorders no `H` that it took from the page. At most 4 wait, and then it stops reading that page's pictures. A `P` may replace all that wait.
- Need not tell the page when it refuses or loses a picture. The process finds out by the next checksum, or by a wish that is not met, and says so in `W`.
- Passes every `W` on in order, and gives the newest to a page that joins.

This replaces the parent's areas, their rates and its waiting slot for each area.

**To measure here:** the time the checksum, the comparison and the halving take in Chrome's worker. In Node on the owner's Mac the checksum took 5 ms for a halved 2560 × 1440 picture and 19 ms for a whole one.
