# Request: a Development plugin with a list of in-game data collection tasks

Asked by the project owner, 2026-12-10, through the orchestrating agent. The owner's words, as filed, are kept at the end
("As asked"); the five sections below restate them without adding to them. This stage was written by a planning agent
that could not ask the owner directly; the points it had to infer are marked **(inferred)**.

## What and why

Agents often need the owner to collect something in the game: a recording while something happens on screen, or a
number of screenshots of something. Today these requests are scattered through work items and chat, and the results
land in the data folder with no link back to what they were for.

Make a **Development plugin** that is normally absent and is present only when LeafPeek is started with an environment
variable set. It shows a list of collection tasks, each with a title naming its kind and amount ("(Recording x1) Shop
scrolling", "(Capture x5) Market-value item"), a description of what to do in the game, and buttons such as
[Start Recording] or [Capture]. Pressing one collects what the task needs with LeafPeek's existing recording and capture
machinery, and keeps the results in one folder per task in the data folder, where an agent can find them. The panel
shows how much of each task is done.

Agents add tasks when they plan work that needs data. The first two are the ones open today:

1. (Recording x1) Shop scrolling: a shop's list scrolled with the mouse wheel and with the arrow buttons, for the item
   about keeping a covered row's deal label while the scroll bar's thumb has not moved.
2. (Capture x5) Market-value item: for the item about the market value of the inventory item under the mouse while the
   player sets up their own shop, which waits on the owner's captures; the exact need is taken from that item.

## Product changes

- For LeafPeek's developers (the owner and agents), not for players: with the environment variable set, `leafpeek run`
  shows a Development panel on the game listing the collection tasks, with buttons that record or capture, and how far
  each task has got.
- The results of each task are kept together in a folder of their own in the data folder, linked to the task and so to
  the work item that asked for them.
- Without the variable, nothing a player sees changes. **(inferred)**: whether a packaged release should leave the
  plugin out entirely is for spec to decide; the owner said "build-time", and LeafPeek has no build step.

## Out of scope

- Questions to the owner. Tasks are only for recordings and screenshots taken under stated circumstances or while
  stated things are on screen.
- Anything for players: the plugin is a development aid.
- **(inferred)** Replacing `leafpeek collect` and its collection guides; the request asks that the relation to them be
  considered, not that they be changed.

## Constraints

- Design section 2: pictures of the screen only; no input to the game, and nothing that reads the game's memory,
  files or network traffic.
- Whole frames stay in the data folder, never in the repository (design section 14.5).
- docs/recordings.md's steps for cutting, sorting and deleting recordings still apply to what tasks collect.
- Consider how this relates to `leafpeek collect` and its collection guides (`guides/`), rather than building a second
  system beside it.

## References

- docs/design.md sections 2 (rules), 10 (lossless frames only), 12.3 and 12.5 (plugins and the host), 14.2 and 14.5
  (recordings and what may enter the repository): the limits the design must keep.
- docs/plugins.md and docs/recordings.md: how plugins are written and how recordings are handled afterwards.
- `leafpeek collect` (leafpeek/tools/collect.py) and `guides/example.yaml`: the guided collection that already exists.
- leafpeek.work/2026-12-06-market-analyzer-a-plugin-that-records-what-player-run-shops-sell-and-at-what-price/2026-12-10-market-analyzer-keep-a-covered-row-s-deal-label-while-the-scroll-bar-s-thumb-has-not-moved:
  the item the first task's recording is for.
- leafpeek.work/2026-12-08-overlay-clean-up-a-settings-window-configuration-for-the-core-and-each-plugin-and-each-plugin-s-own-overlay/2026-12-08-market-analyzer-overlay-the-market-value-of-the-inventory-item-under-the-mouse-while-the-player-sets-up:
  the item the second task's captures are for (its "Needs data" section).

## As asked

> Agents often need the owner to collect something in the game: a recording while something happens on screen, or a
> number of screenshots of something. Today these requests are scattered through work items and chat, and the results
> land in the data folder with no link back to what they were for.
>
> Make a Development plugin that is normally absent. It is only found when LeafPeek is started with an environment
> variable set (the owner said "build-time"; LeafPeek has no build step, so decide whether "at start" is enough, or
> whether the plugin should also be left out of a packaged release).
>
> It shows a list of collection tasks. Each has:
> - a title naming the kind and amount, for example "(Recording x1) Shop scrolling" or "(Capture x5) Market-value item";
> - a description of what to do in the game, for example "Capture a recording of a shop scrolled with the mouse wheel and
>   the arrow buttons";
> - actions, buttons such as [Start Recording] or [Capture].
>
> Pressing an action collects what the task needs, using LeafPeek's existing recording and capture machinery, and saves
> the results in one folder per task in the data folder, so that an agent can find them. The panel shows how much of
> each task is done.
>
> Not for questions to the owner; only for recordings and screenshots taken under certain circumstances or while certain
> things are on screen.
>
> Agents add tasks as part of planning work that needs data. The first two tasks are the ones open today:
> 1. (Recording x1) Shop scrolling: a shop's list scrolled with the mouse wheel and with the arrow buttons. This is for
>    the item about keeping a covered row's label while the thumb has not moved.
> 2. (Capture x5) Market-value item: for the market-value item that waits on the owner's captures; take the exact need
>    from that item.
>
> Constraints:
> - Design section 2 applies: pictures of the screen only, and no input to the game.
> - Whole frames stay in the data folder, never in the repository.
> - docs/recordings.md's steps for cutting recordings still apply.
> - Consider how this relates to `leafpeek collect` and its collection guides (guides/), which already describe guided
>   collection, rather than building a second system beside it.
