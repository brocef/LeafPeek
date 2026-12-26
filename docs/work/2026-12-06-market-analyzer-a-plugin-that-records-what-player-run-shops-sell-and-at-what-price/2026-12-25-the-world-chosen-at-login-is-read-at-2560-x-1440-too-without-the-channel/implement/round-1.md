# Implement, round 1

Branch `world-larger`, on top of `worlds`. Not merged.

| Part | Where |
|---|---|
| The game's picture is made 1366 x 768 | `before_play.at_normal` |
| Sign, world, box and scroll are read there, never labels or a ring | `world_channel.read` |
| The engine follows the world at that size; no faster pace there | `loop.py` (`_place`) |
| Pictures that show nothing known end the channel, then the world | `whereabouts.py` (`fills`, `UNKNOWN_WORLD`) |

## Scores, limit 0.90

The lowest of the right answer against the highest of a wrong one, in 69 of the owner's pictures (18 with the channels, 51 with the characters). "Browser": the same pictures through the tests' imitation of Chrome.

| | area | linear | area, browser | linear, browser |
|---|---|---|---|---|
| Sign | 0.983 / 0.703 | 0.990 / 0.702 | 0.981 / 0.703 | 0.987 / 0.702 |
| Windia against Zenith there | 0.991 / 0.637 | 0.996 / 0.629 | 0.991 / 0.637 | 0.996 / 0.629 |
| Scroll | 0.938 / 0.234 | 0.943 / 0.228 | 0.938 / 0.233 | 0.943 / 0.227 |
| Box | 0.982 / 0.347 | 0.989 / 0.346 | 0.982 / 0.347 | 0.989 / 0.347 |

Linear is used: a little better, and 1.5 ms against 9.2.

`character-switch-there-and-back`, with made-up pictures of the login before it, keeps the world over both changes of character: with every picture, every second and every fourth, from every start.

## What a fresh reviewer found, in two rounds

- **A wrong world stayed** when the game took another size inside such a picture. Mended by the limits above; the spec's section "After the first review" says what is left.
- A channel known from 1366 x 768 stayed in the same way, and the characters' screen needed a shorter limit. Both mended.
- No test noticed when the engine took every size for a known one. There is one now.

## Not known

Zenith was never recorded at this size, nor any login from a real browser there, nor how the game draws these screens at another size in full screen.
