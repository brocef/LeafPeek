# Implement round 1

Branch `card-memory`, worktree `.claude/worktrees/card-memory`, from origin/main 8d23b6d1, shared with
2026-12-18-overlay-layout-a-card-that-was-hidden-or-dragged-comes-back-without-its-old-column-and-sizes. The code is in
`leafpeek/host/overlay_layout.py`, in `Layout.place`, where a held height is cut at the column's end. The tests are in
`tests/test_overlay_layout.py`.

## The fault

Reproduced, fixed. The test: a card over the chat box with "N more" opened, its lines going 24 and 14 by turns, was drawn 530
and 421 tall by turns, and the card after it moved with it. Open, it reaches down to the band; closed, its held height was cut
at the column's end above the chat box.

Now a card whose "N more" the player opened, drawn closed, is cut at the end without the chat box allowance: the band. It
stays 530 tall, and shrinks to 310 3 s after its lines stay at 14. A card without "N more" opened is cut at the column's end as
before (a guard, passing before and after).

Of the two tests, the first fails on 8d23b6d1. With the change taken out, it fails.

## What the spec and plan got wrong

The spec said: skip the cut for `box.more_open`. Done that way, the first sweep found a new flip below the chat box (B389).
Such a card was no longer cut at all when drawn closed. The cut that applies when a card meets something below it then left it
8 u above an area when closed, but at its own open height when open: 250 and 242 by turns. A second try cut it where its open
drawing would stop below it (the first thing under it). That made 233 and 230 by turns right of the chat box, in 209 B scenes.
What stays: such a card is still cut when drawn closed, at the later of the column's end and the band. Right of the chat box
that is the column's end, as before. The spec's design section says so now. The plan is unchanged.

## The sweep

Shared with the other item; its round has the table (A, B, C and D, before / after, 1000 seeds each). For this item, kinds B
and C, where no card goes missing: height changes 39912 / 19171 and 42830 / 34650; y back within three pictures 160 / 101 and
390 / 366. Moves to another x unchanged.

## What got worse, and why

One scene, C432, has more moves up or down: 42 / 45. c3 has "N more" opened, over the chat box, with lines going 10 and 20.
On 8d23b6d1 it is drawn 237 and 370 tall by turns. That is this item's fault, and c4, below it, is dimmed and not dimmed by
turns. On the branch, c3 stays 370 tall and c4 stays dimmed. The three extra moves are one picture (t = 0.8 s), where c4 to c6
step down 33 u once before c4 is dimmed. The sweep does not count dimming flips, so only that cost shows in its numbers.

## Documentation

- `docs/design.md` 12.8: the item's dated line.
- `docs/release-notes/upcoming/2026-12-18-overlay-layout-a-card-with-n-more-open-over-the-chat-box-keeps-its-height-while-its-lines-change.md`.
