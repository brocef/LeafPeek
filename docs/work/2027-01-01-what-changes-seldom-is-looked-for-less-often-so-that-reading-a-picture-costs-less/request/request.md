# What changes seldom is looked for less often, so that reading a picture costs less

The owner on 1 January 2027: "A lot of the values in the game don't update as quickly as others. For example, the name and profession update almost never, and only when the user switches accounts. Whereas the in-game EXP and item drop messages obviously require a lot more attentiveness. We should optimize runtime performance by not rescanning for every value on every new frame, and instead schedule them depending on how frequently we anticipate they will need updates."

## What is there already

- A slow step remembers its answer and is not worked out again while its pixels are exactly the same (`rust/reader/src/kept.rs`; docs/design.md, "Every reader runs on every pass, and slow steps keep their answers"). The job and the name are among these steps, and so are a shop's rows and the inventory's slots.
- Besides that, no reader is ever skipped.

## First measurement

`leafpeek-dev time` on 1 January 2027, on the owner's Mac (load 7 to 8, other work going on), native and not in a browser, three rounds. Milliseconds for each picture, with remembered answers:

| | Hunting (240 pictures) | Usual play (240) | A player's shop (120) |
|---|---|---|---|
| All | 2.07 | 3.46 | 2.64 |
| Looking whether and where each panel is open ("search") | 2.01 | 1.73 | 1.88 |
| The status bar's values, name and job among them | 0.05 | 0.05 | 0.05 |
| The shop's | 0.00 | 0.95 | 0.71 |
| The interface's size | 0.00 | 0.72 | 0.00 |

So to read the name and the job less often saves next to nothing. What costs is to look in every picture whether one of the panels has opened. **That is what a schedule should be made for.** The tool names only the steps above. What the minimap, the gain messages and the inventory take is still to be looked at.

## To find out

- The same times where players have them: in Chrome and Edge, in WebAssembly, by step, also on a slow computer. And what the picture itself costs there, from the shared window to its pixels, which may be more than reading it.
- Which searches can wait for some pictures (windows that open seldom, such as "Change Channel" or a character's information), and how late a shop, a description or the inventory may be noticed. Gain messages and EXP stay at every picture.
- Whether a search can be left out without a clock, when the places where a panel's edge would stand have the same pixels as before. That keeps the rule that the same pictures always give the same answers. A schedule by time breaks it, and with it the answer books.
- What a change of account or character needs, so that an old name is never shown with new values.

## Origin

The owner in chat, 1 January 2027.

## References

- `docs/design.md`, 6.4 — the rules for readers, and what was measured before
- `2026-12-22-read-each-picture-faster-second-round-skip-what-did-not-change-and-make-npc-shops-cheap-enough-for-a-browser` — the last work on this
- `rust/engine/src/schedule.rs` — when looks are due today

## Added 2027-01-01

The owner, in chat: "Also we should use more heuristics like searching for images starting in more likely parts of the screen and work our way out. Also there are parts of the screen that certain things will never appear in."

- **Where to begin:** at the place where the panel was last, then where it usually opens, then outwards from there.
- **Where never to look:** for each panel the parts of the picture in which it cannot stand, from what the game allows and not only from where it was seen.
- **What this cannot save:** when a panel is closed, which is most of the time, an order of search saves nothing, since all possible places are looked at before the answer is "not there". Only leaving places out, or not searching at all where nothing changed, makes that quicker.
- **To take care of:** windows that the player can move may stand nearly anywhere, and partly outside the window. And where two places could fit, the order must not decide which one is taken.
