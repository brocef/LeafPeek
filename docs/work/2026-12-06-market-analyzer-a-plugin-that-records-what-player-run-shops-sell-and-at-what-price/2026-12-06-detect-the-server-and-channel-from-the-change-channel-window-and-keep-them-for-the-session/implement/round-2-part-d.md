# Implement round 2, part D: about 8 pictures a second on the channel screen (25 December 2026)

Branch `channel-hurry`, from `world-channel` (part A). Parts B and C are not in it, so the item stays open.

## Done

- **`FrameInput.hurry(rate | None)`** does nothing by default. `LocalCapture` keeps it apart from the player's rate and waits by the faster of the two. `Clips` hands it on.
- **The engine** calls it when a picture's sign begins to say "Select a world/channel" and when it ends, not at each picture.
- **Nothing under `leafpeek/platform/` changed,** nor the setting or what any display shows of it.
- **Tests first:** `tests/test_channel_hurry.py`. With an empty `hurry`, 33 of its 44 tests failed. Then 10 rules were broken one at a time, and a test failed for each.

## Criterion 13

Met, with a capture and a clock that the test moves, alone and through `Clips`. Pictures come 0.125 seconds apart on the channel screen, and at the player's pace before and after. A setting changed meanwhile holds afterwards, in the file and in the view too. 10 a second stays 10.

## Where it leaves the plan

- **It also ends** while the window is minimized, after 3 seconds of failing pictures, and after an error. Else a capture that never succeeds would be tried twice as often without end.
- **It holds for the very next picture,** as its end does. `set_rate` holds one picture later, as before.
- **The search for a window that is gone** stays at every 2 seconds, whatever was asked.
- **Calls from other threads:** as with `set_rate`, one number is replaced whole, and read once for each picture. `stop` can come while the first picture of the channels is read, so the engine asks after each call whether it was stopped.
- **`leafpeek events` is not hurried:** its engine is given the pictures of another input.
- **More documents** than the plan names: design 5.5, the guide for displays, `docs/recordings.md`, and the capabilities `frames/local-capture` and `host/settings`.
- **Not changed:** the setting's own description says "The most pictures of the game read each second", which does not hold on this one screen.

## What counts pictures instead of time

| What | At 8 a second |
|---|---|
| `TWICE` in `whereabouts.py`, for the ring and for the world | Two pictures 0.125 seconds apart are enough. It guards against one misread picture, and they are still two looks at the game. Whether the player chose something else since is settled by the limits in seconds, and the last look is now nearer to the characters |
| The overlay's 2 seconds (`ELSE` in `before_play.py`) | Time, not pictures. No change, and the pace is the usual one by then |
| `PictureRate` (`reading.per_second`) | Counts what came in the last 5 seconds, so a display can say "8 a second". That is true, and is no setting |
| A held change (`UNDECIDED`, 3), learned items (`OFTEN`, `LOOKS`, `TWICE`), deaths (`PATIENCE`, `SHORT_LOOKS`) | They need values of the status bar, the inventory, a shop or a description. None is on this screen |
| Shops kept in mind (2 seconds and two pictures) | Both are needed, so the 2 seconds still hold |
| `Clips` | Keeps 10 seconds, so up to 81 pictures instead of 41. A recording made with `--record`, or for a collection task, holds up to twice as many for that time |

This was found by reading the code, but for the first and the last row, which the new tests cover.

## Measured

On this Mac, with other work running, at 1366 × 768:

- **Memory:** 255 MB instead of 129 for the kept seconds. It cannot be more: at a larger size the channels are not read, so nothing is hurried.
- **Reading one picture of the channels, the whole engine:** 2.8 ms in the middle, 8.3 at most, of 59 recorded pictures read 3 times.
- **Writing one into a recording:** 21.8 ms in the middle, 24.1 at most, so a recording keeps up.
- **Taking one** was not measured here. `docs/findings-m0.md` has 60 to 110 ms as a rule on a Mac, and up to 335. So 8 a second is a most, and a slow Mac gets fewer.

## How many logins give a channel

**Replayed with pictures left out,** each start of the count tried. The two sharp recordings (12-25 and 12-16) gave the same:

| Pictures used | About | Starts that gave the channel, for each recording |
|---|---|---|
| all | 4 a second | 1 of 1 |
| every second | 2 a second | 1 of 2 |
| every third | 1.3 a second | 1 of 3 |
| every fourth | 1 a second | 1 of 4 |

No start gave a wrong channel. The third recording (12-02) is blurred and gives none at any pace.

**Between the recorded pictures** nothing is known. So a trial script, not kept, put each change (ring, box, characters, sign) at a random moment between the two pictures around it, and took pictures at each pace, 20,000 times:

| Login | 2 a second | 4 a second | 8 a second |
|---|---|---|---|
| 12-25, one click, then the button | 50% | 100% | 100% |
| 12-16, a double click | 38% | 97% | 100% |
| 12-02, a quick double click, as if it were sharp | 41% | 74% | 95% |
| the same three, with the channel under the box | 0, 0, 0% | 17, 27, 0% | 4, 72, 2% |

**For channels 3 to 6 and 11 to 14 it can be worse:** they are known only when no picture catches the box, and more pictures catch it more often.

**What cannot be known** from recordings of 4 a second:

- how long the ring and the box really last, and in which order they come within a quarter of a second;
- whether something shows for a moment between two pictures;
- what share of logins are quick double clicks: these are three logins of one player;
- whether the capture really reaches 8 a second beside the game.

## Tests

- `tools/test.py`, once: 16,922 passed and 216 skipped, then the timing tests: 149 passed and 2 skipped. The skips need Windows, the running game, or recordings that are no longer there. `tests/test_reader_in_browser.py` ran, but for one test that is for Windows only.
- `check-rules leafpeek/`: no forbidden names. `tcw validate`: no errors.
- Nothing under `web/` changed, so `npm test` was not run.

## Not verified

- The running game, on a Mac or on Windows: that 8 a second is reached, and that taking pictures so often disturbs nothing.
- Windows: the tests were run on the Mac only.
