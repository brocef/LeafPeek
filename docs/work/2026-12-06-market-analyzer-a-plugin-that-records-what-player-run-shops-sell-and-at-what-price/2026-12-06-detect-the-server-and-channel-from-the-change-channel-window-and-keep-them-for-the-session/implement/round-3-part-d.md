# Implement round 3, part D again: what its reviews found, and channels 11 to 14 under the box (25 December 2026)

Branch `channel-hurry`. Part A is changed at the same time in the branch `world-channel`, whose round has the number 2. The findings are in `review/round-1-part-d.md`.

## Done

- **Texts:** the setting's description, the README, the note on `set_rate`, and the release note.
- **A test** for an error that a brief failure of the capture follows.
- **Channels 11 to 14** are read while the box "Connecting to server" shows. Only the ring's pixels beside the box are compared, by the same limits. A channel of whose ring the box leaves less than half is left out: 3 to 6.
- **A shorter time limit for these four:** the characters must come within 0.35 seconds of the last picture, not 1.25.
- **Tests first:** `tests/test_channels_under_box.py`. Afterwards six changes were made to the new rules one at a time, and tests failed for each.

## Measured

On the real pictures with the box: 67, 84 and 106 of 12-25, 4 of 12-16 and 536 of 12-02. No login into one of the four channels was recorded, so the real rings of channels 27, 28 and 35 were moved there, beneath the real box.

- **The box** covers 249 × 142 pixels from (559, 313), to the pixel the same in the four sharp pictures.
- **Free pixels of the ring's 602:** 426 at channel 11, 409 at 12 and 13, 413 at 14; 50 at 3, 46 at 6, none at 4 and 5.

| Sent | The ringed cell, 11 to 14, at least | Any other cell, at most |
|---|---|---|
| exact | 0.971 | 0.261 |
| as Chrome on a Mac, at 1× and 2× | 0.961 | 0.261 |
| as Chrome on Windows | 0.951 | 0.242 |

Each with and without the hand where it stood in the recordings. The other cells of the blurred picture are not counted, since its own ring is among them.

- **The hand elsewhere:** with its tip at 352 places in the four cells, 144 left too little of the ring, and no channel was read. This is no new limit: at six channels beside the box it was 168 of 528. No place gave another channel.
- **The label:** `_exists` holds. In Windia later labels are in sight. In a world that ended with one of these four, the hidden label would prove nothing and the channel would stay unknown. No such world is known.

## Can an order of clicks give a wrong channel that gave none before?

Made-up logins into all 40 channels, with one click or two, refusals, another world, and the box gone before the characters came. The shortest times are about those of the recordings: 0.3 seconds for the box, 0.25 between two choices. 100,000 logins for each row, the hand always at the ring's right side.

| Pictures | Channels | Known before | Known now | Wrong before | Wrong now |
|---|---|---|---|---|---|
| 4 a second | 11 to 14 | 9 of 21,969 | all | 0 | 0 |
| | 3 to 6 | 9 of 40,592 | 9 | 0 | 0 |
| | others | all 37,439 | all | 0 | 0 |
| 8 a second | 11 to 14 | 1,843 of 22,133 | all | 0 | 0 |
| | 3 to 6 | 3,381 of 40,696 | 3,381 | 0 | 0 |
| | others | all 37,171 | all | 0 | 0 |
| 4 a second, with failures up to 1.2 seconds | 11 to 14 | 18 of 22,001 | 17,873 | 0 | 0 |
| 8 a second, with failures up to 1.2 seconds | 11 to 14 | 1,227 of 22,080 | 15,857 | 0 | 0 |

- **With 1.25 seconds it was not safe.** While pictures failed, a refusal and another choice could fit in. One login in 100,000 at 8 a second, and six in 200,000 at 1 a second, gave a wrong channel that gave none before. With 0.35 seconds none did.
- **The price:** at 2 pictures a second these four stay unknown, as before. With 1.25 seconds about 90% would be known there.
- **One wrong channel was there before and still is:** at 8 a second with failures, one login in 100,000 into 3 to 6. It comes from the 1.25 seconds that the other 32 channels have.
- **With times that no recording shows** (a choice, the box and the characters within 0.1 seconds), all channels had wrong ones before: 159 of 100,000 at 4 a second, and 161 now. At 8 a second there were 4 before and now.
- **With part A's new rules** the numbers are the same: both branches' `whereabouts.py` were joined outside the repository, without a conflict. Part A's own 200,000 made-up evenings gave no more wrong channels either.

## For whoever joins the branches

`tests/whereabouts_sessions.py` of part A has a `COVERED` of its own with all eight channels. Only 3 to 6 are hidden now.

## Tests

- The 41 test files near the change: 2,695 passed and 3 skipped, which need Windows. `tests/test_reader_in_browser.py` ran, but for that one test.
- The timing tests of the reader, of the search for panels and of the pace: 10 passed.
- `check-rules leafpeek/`: no forbidden names. `tcw validate`: no errors. Nothing under `web/` changed, so `npm test` was not run.
- A first run failed because the setting's description may have 200 letters at most, and without it the setting is left out. So the description is shorter now, and no longer says that fewer pictures spare the computer; the README still does.

## Not verified

- A real login into channels 11 to 14, on any system: the owner has recorded none.
- That the box blocks clicks, and how a refusal looks and how quickly it can come: assumptions of the spec.
- The running game, Windows, and a real share from a browser. The full suite was not run, since the branches are joined first.
