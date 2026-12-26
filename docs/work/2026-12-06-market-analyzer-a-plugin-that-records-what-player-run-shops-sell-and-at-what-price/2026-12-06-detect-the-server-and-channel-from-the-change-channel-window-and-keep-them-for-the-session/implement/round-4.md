# Implement round 4, after `round-4-part-b.md`: part B mended after two reviews and a trial on Windows (25 December 2026)

Answers `review/round-4.md`, finding by finding. Branch `channel-in-game`, with origin/main (e6a0fa6e) merged first. The code is 65bcb003.

## Done

1. **A lighter button** counts as one that may be dark (`leafpeek/builtin/change_channel.py`).
2. **1.75 seconds without a new picture** before play end the channel and the ring (`NOTHING_NEW` in `leafpeek/engine/whereabouts.py`).
3. **`since`** is the picture's own time when the window contradicts what was known.
4. **A fade that has just begun:** the name of the look before it counts, within 0.5 seconds and never further.
5. **A covered status bar from the login on:** the channel ends 2.5 seconds after the last screen before play.
6. **A white cover on the bottom rows** is a known limit in the spec's section 15.
7. **Tests** for the eight rules that were named.
8. **The spec, design, compatibility page, `docs/plugins.md` and release note** say what is new, also about portals inside one map.
9. **A browser's picture:** the title is searched for only where every 16th column has the colours of the window's two bars. 14 lines.

**One thing more,** which the first point made needed: the log named the channel again each time the mouse left a button. It now does so once for each opening.

## The limit of 1.75 seconds

Made-up evenings with many stalls, where each black picture is sent again as the last one: the same 60,000 for each row, 9.4 million pictures of play.

| Limit | Wrong pictures | Channel known |
|---|---|---|
| none (before) | 5,592 | 19.4% |
| 2.5 seconds | 270 | 18.6% |
| 2.0 | 67 | 18.3% |
| **1.75** | **67** | **18.1%** |
| 1.25 | 57 | 17.5% |

- **The two real logins,** with all black pictures alike: at 4 pictures a second and at 2 both keep their channel with 1.75. With 1.5 one of them loses it at 2 a second.
- **What is left:** in the evening looked at, the last picture was sent again, which counts as another sight of the ring, and the choice came right after it. Even 1.25 seconds do not end that.

## Before and after

| | Before | After |
|---|---|---|
| 120,000 evenings with stalls: wrong, of 18.6 million | 10,474 | 66 |
| the channel known in them | 19.3% | 18.0% |
| 60,000 evenings without stalls: wrong, of 9.9 million | 0 | 0 |
| the channel known in them | 19.0% | 18.4% |
| 20,000 at 2560 × 1440: wrong, of 3.3 million | 0 | 0 |

120,000 evenings without stalls, after: none wrong in 19.8 million.

## Again

- **The recording,** whole, thinned and with pictures dropped: no wrong channel, and the same changes at 12, 48, 52 and 72. Of its 27 pictures of the window 16 give the channel, before all 27. In the other 11 the mouse is over a button. Each opening is still read.
- **All 7,763 stored pictures against main:** 83 differ, only in `map` and `minimap_edge`: 82 of the recording, and one other. No other recording gives a window.
- **Time on the Mac,** median: the game's own pictures as before (4.4 and 5.0 ms). Pictures as Chrome on Windows sends them 4.0 instead of 4.5 ms, and 4.1 instead of 4.7. The first test takes 0.2 ms, the search 1.1, and it is spared in 367 of 400 stored pictures.

## Tests

- **The new tests of 1 to 5 failed before the code was changed.** Those of point 7 passed at once, so each rule was broken in turn, and a test failed each time. One line for the ring changed nothing when broken, and is taken out.
- **The near tests** with 4 workers: 5,797 passed, 45 skipped (recordings not on this Mac, and Windows). `tests/test_reader_in_browser.py` ran. `check-rules`: no forbidden names. `tcw validate`: no errors.
- **Not run:** the full suite, the timing tests, anything on Windows, and `npm test`, since `web/` did not change.

## What the spec got wrong

- **A lighter button is not surely another one** (section 11).
- **"The black screen ends nothing"** held for any length. It is 2.5 seconds now (section 12).
- **Nothing was known of portals inside one map** (section 12). They lose the channel.

## Not verified

- **File 47 of `auto-new-level-digit-20261213-201726`,** the fade in a Free Market room: the recording is on the Windows PC. Only a made-up case shows the cure.
- **The time spared on Windows.**
- **How the game draws the dark button under the mouse.** If exactly as a plain one, a clicked channel is still read.
- What `round-4-part-b.md` lists as not verified.
