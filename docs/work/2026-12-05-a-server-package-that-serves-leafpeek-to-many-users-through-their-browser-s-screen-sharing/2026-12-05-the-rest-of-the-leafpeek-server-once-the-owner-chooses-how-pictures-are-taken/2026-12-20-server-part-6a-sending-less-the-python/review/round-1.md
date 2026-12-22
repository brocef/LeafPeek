---
verdict: rejected
judges: 1
---

# Review round 1

It judges steps 1 to 4 of the plan (code at d6f45f9d).

**Who reviewed:** an independent, read-only reviewer who ran its own cases; the orchestrator read the product code and found nothing beyond this.

**To put right**
1. **Gain messages are lost in parts over dark ground** (ran). `gain_messages.py:68` (`_right_edge`) takes black columns that were not sent for a full-screen black bar. Case: 1280 x 720, minimap closed, only the ground behind the messages dark (value 5), no message showing: the whole finds the panel and the next part loses it. In a part, try each possible right edge and keep the one that lies in the named place.
2. **A kept picture carries old areas** (ran). `loop.py:248` stores `state._areas`, with areas of panels that were not looked for. Give `_keep_picture` this picture's own.
3. **Stop damaged PNGs before the decoder** (ran). Check the checksums of `IHDR`, `IDAT` and `IEND`, that each row's filter byte is at most 4, and refuse sides above 1,000,000. In 115,117 random PNGs every one that made libpng write a line failed this check; it costs about 0.35 ms for a halved picture. A wrong `IEND` checksum is accepted today, against section 3.6.
4. **The learning test proves less than its name** (ran): it still passes when the learner takes `not_looked_for` for "no description open".
5. **The learner can miss a covering description** (the reason ran, the learning suspected). Learn only from wholes, or when descriptions were looked for everywhere.
6. **An old HP of 0 counts as new looks** (ran on the helper alone). `deaths.py:53` uses `visible`, so four pictures that do not name the status bar announce a death. Count only when `read_at` moved.
7. **Slow pixel data** (ran, on a loaded Mac). A stream padded with empty compressed blocks passes every check: 0.7 s halved, 2.8 s at normal size, 12 s at the largest. The reviewer left this for the session service; the orchestrator wants it here if one small rule does it: unpack in steps, and refuse when a step's output is far less than its input, which real pixel data never gives.

**Found right:** 45 results for whole pictures are identical before and after; nothing but `Refused` came out; dropped pictures lose no pixels; all starts and odd sides.

**Not checked:** the full suite, the timing tests, real shares, Windows, a real browser.
