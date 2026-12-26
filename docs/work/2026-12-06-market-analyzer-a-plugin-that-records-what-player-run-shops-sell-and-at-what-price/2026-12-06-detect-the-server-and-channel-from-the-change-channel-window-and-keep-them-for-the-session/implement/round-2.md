# Implement round 2: part A, after the two reviews (25 December 2026)

Branch `world-channel`. The findings, and what was done with each, are in `review/round-1.md`. Parts B, C and D are not in it.

## Changed

- **`leafpeek/engine/whereabouts.py`:** a change of character keeps the world and drops the channel. From the characters until the game is seen, 1.25 seconds without a picture end the world. In play 5 seconds do, and several such times count together until the game is seen. A part of a picture
  counts only when it shows the status bar.
- **`leafpeek/builtin/world_channel.py`:** a longer name is another world. At a size without known places the reader gives nothing.
- **The Debugger** tells a known and a lost world in words.
- **The spec** (sections 4 and 9, criteria 6 and 6a), design 6.5 and 7.4, and the release note.

**More careful than asked:** the 1.25 seconds also hold while the screen is black after the characters. Black does not prove that the game follows, since nobody recorded "Back". A computer that gives no picture for longer while the game loads loses the world; in the three recorded logins no gap was longer than 0.62 seconds.

## The order of a real change of character

Looked at by the orchestrator in `character-switch-there-and-back` on the Windows PC: two changes, by one player. The game fades, five black pictures, "Select a character" for 2.0 and 2.5 seconds, black, the game. A test plays that order with those times. The recording itself was not on this computer, and it is at 2560 × 1440, where these screens are not read.

## Made-up evenings

`tests/whereabouts_sessions.py` makes a simple truth of the screen, with logins, changes of world and of character, refusals, a player in a hurry, 1 to 10 pictures a second, gaps, a minimized window, repeats, parts and other sizes. 1,500 evenings are a test. 400,000 were run once, the same ones with both versions:

| Evenings with | Before | After |
|---|---|---|
| a wrong world | 15 | **0** |
| a wrong channel in the log | 6 | 6 |
| a wrong channel kept inside the engine | 308 | 171 |
| Pictures of play after a change of character with the world known | 36,670 | 2,505,595 of 12,873,715 |

Half of the evenings begin in play, where no world is known. The wrong channels in the log come from a refusal and another double click between two pictures. The three kept ones that were looked at had a look at the characters that passed between two pictures. In the truth it can be 0.3 seconds long; the real ones were 2 seconds or more.

## Tests

- Written first: 45 failed against the code of round 1. Four of the new tests were wrong themselves and were corrected.
- 15 rules were broken one at a time, and a test failed for each.
- `tools/test.py`: 16,941 passed and 216 skipped, then the timing tests: 149 passed and 2 skipped. `check-rules`: no forbidden names. `tcw validate`: no errors. Nothing under `web/` changed.

## Not verified

- Windows, a real share from a browser, and the running game.
- "Back" and "Choose another world" on the characters' screen: no recording shows them pressed.
- A third world's name: the longer names are made up.
