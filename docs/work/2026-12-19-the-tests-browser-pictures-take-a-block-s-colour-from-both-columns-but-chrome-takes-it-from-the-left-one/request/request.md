# The tests' browser pictures take a block's colour from both columns, but Chrome takes it from the left one

`tests/browser_like.py` gives each 2 x 2 block the average colour of its four pixels. Chrome on the Mac keeps the colour of the block's left column, its two rows averaged.

Measured on the job's and name's areas of two real shares at normal size: taking the left column is never more than 2 steps off, with about 90% of the pixels exact. Averaging both columns is
up to 4 off, with 57% to 59% exact.

It matters beside an edge between two colours. A share in which no job and no name was read looked like noise in the simulation, and was one column in Chrome's pictures.

## Asked for

Find out whether the tests of the inventory, shops, cooldowns and gain messages, and the limits that were measured with `browser_like`, still hold with `tests/chrome_like.py`, which sends what
Chrome sends. Then decide whether one helper can replace the other. Only areas of the status bar were compared with real pictures so far.

## Origin

The work on 2026-12-05-tell-a-covered-job-or-name-from-a-browser-s-colour-noise (implement round 1).
