# The overlay does not flicker while a player's shop is open

In LeafPeek 0.4.0 the labels beside a player's shop, the Market Analyzer's panel and the marks of the Debugger go away and come back within less than a second, often. What is shown should stay while nothing contradicts it, and a wrong price must still never stand at an item.

## What was seen

- The owner, on Windows, at 2560 x 1440 and 10 pictures a second, in the Free Market: "Game has felt very smooth, but the overlay flickers often". On a Mac at 1366 x 768 they saw none of it in 12 minutes.
- Measured on the Windows computer for 25 seconds, by asking `/view` 25 times a second: the Market Analyzer's shapes changed 28 times, the length of its panel 32 times, the Debugger's shapes 37 times, and the areas 16 times.
- Once the Market Analyzer's shapes went 16, 0, 16 within 0.2 seconds while the Debugger still drew about 28. Other gaps lasted 0.04 and 0.08 seconds.
- The area `player_shop` itself was gone several times for 0.4 to 0.6 seconds, and the panel followed within 0.1 seconds.
- Not known: what the owner did meanwhile (scrolling and opening other shops would explain a part), and whether the overlay's window flickers on top of that. That evening they looked at a shop whose seller's glowing weapon hangs over the window's top.

## What is wanted

1. A measure of blinks: everything of one kind gone and back within 1 second while the shop is open in the pictures all the time, for each plugin, at 4 and 5 looks a second and at 10 pictures a second.
2. The cause or causes, with numbers.
3. A mend by which a short failure to read does not blink. A label may stay for a short time only while nothing contradicts it, and goes at once when something else is read at its place, the list has moved or the window is gone. Wrong labels must not become more. Longer times alone are no mend.
4. Numbers before and after, and a regression test for each cause.

## Origin

A bug in the released 0.4.0, reported by the owner on 2026-12-28. It goes before everything else.

## References

- 2026-12-28-the-setting-for-pictures-a-second-goes-higher-and-1-reads-as-fast-as-possible: brought pictures between looks and labels that follow their rows; its `resources/pace-rules.md` lists the rules that need a guard against flicker
- `rust/host/src/following.rs`: the rules by which a label moves and hides
- `rust/dev/tests/pictures_between.rs`: the proof that pictures between looks change nothing that is recorded

No blockers.
