Seen on Windows on 2026-12-22: `tests/test_hide.py::test_the_time_stays_in_proportion_to_the_text[~]` failed once in a full run (0.020 s for 20,000 letters, 0.071 s for 40,000; the limit is 3.5 times), and passed in six runs afterwards. The code it tests had not changed.

**Why:** the test measures all short texts first and then the long ones. The same text takes up to twice as long from one moment to the next on that computer, so the short time can come from a fast moment and the long ones from a slow one. Forty measurements of each length show that the time does grow in proportion.

**Wanted:** each short text measured right before its long one, and the two of a pair compared, so that both come from the same moment. The test must still fail for a pattern whose time grows with the square of the length.
