# Read the status bar at 1×

Read the level, EXP (number and percentage), HP, MP, character name and job from a frame whose interface is drawn at 1×, through the
extension interface of design section 12.6, and show the readings from a recording and from the running game. This is the first
piece of milestone 1 that does something a player can see.

The project owner decided on 2026-12-03 to go on to reading the screen now. Not every resolution or UI scaling setting has to be
supported yet; more settings can be recorded and added later.

## Origin

First part of milestone 1. Split off so that it does not wait for the full frame collection (milestone 0 part 3).

## References

- `docs/design.md` — sections 6.2 to 6.6, 9, 10, 12.6 and 14.1
- `docs/findings-m0.md` — how the interface is laid out, and which fonts the game uses
- Sharp 1× recordings: `m0-smoke-2026-12-01`, `m0-p2-1366-sharp-2026-12-03`, `m0-p2-sizes-2026-12-03`, `m0-p2-dell-2-2026-12-03`, `m0-p2-settings-2026-12-03`. Together they show every digit of the HP, MP and EXP numbers, and the level digits 0, 1 and 4.
