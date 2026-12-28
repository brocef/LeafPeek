# What is collected in the game is described by what it shows, so that one recording can answer several collection tasks

Each collection task stands alone today: its result belongs to its own folder, and the next task asks for the same scene again although a recording shows it already. Collected data should be sorted and described in one agreed way, by what is seen in it. A task then says what it needs to see, and any recording or picture that shows it counts, whoever or whatever it was made for.

## Origin

The owner, on 2026-12-28: "One more thing I want to do is formalize how we categorize and organize in-game collected data so that overlapping development tasks can share results.

For example:
- Dev Task A: "Capture a recording of you adding any item to your player shop"
- Dev Task B: "Capture a picture of items in your player shop"
- Dev Task C: "Capture a picture of the price settings menu while adding equipment to your player shop"

We should be able to consider all three tasks completable if the developer records themself adding an equipment item to their own player shop for task A, as it satisfies the needs for tasks B and C."

## What is known

- A recording has one category (such as `shop`), free notes and labels. A task has a kind (recording or capture), a computer, an amount and free instructions. Nothing links what a task needs with what a recording shows (docs/recordings.md).
- It happened the same day: the recording for `to-sell-bundle` also answered the older task `own-shop-two-bundles`, and the Windows computer's cuts of an older recording answered most of `to-sell-equipment`. Both were found by hand.
- LeafPeek reads much of what a picture shows by itself: shop open and whose, inventory tab, description, map, window size.
- The Mac and the Windows computer keep their data apart, and whole frames never go into the public repository.

## To be settled in the spec

- **The words:** a fixed list of things that a picture can show (own shop, window To sell, equipment, bundle ticked, ...), kept small, who adds to it, and how it joins with today's categories and labels.
- **Which moment:** a recording shows a thing at a time in it, so a task for a picture can be answered by one frame of a recording.
- **Who says what is shown:** LeafPeek itself where it reads it, an agent or the owner where it cannot; and that a wrong match does not close a task.
- **Before a task is asked for:** old recordings are searched first, on both computers.
- **In the panel:** one recording that answers several tasks marks them all, and says so. What the owner has to confirm, if anything.
- **What is kept:** a recording that several items rest on is not deleted when one of them is finished.
- **The recordings there are:** how the about 90 on the Mac and those on Windows get their words.

## References

- docs/recordings.md, `tasks/`, `guides/`
- `2026-12-10-development-plugin-a-list-of-in-game-data-collection-tasks-with-buttons-that-record-or-capture-the-results`

Blocked by the switch: the Development plugin gets no new features in Python.
