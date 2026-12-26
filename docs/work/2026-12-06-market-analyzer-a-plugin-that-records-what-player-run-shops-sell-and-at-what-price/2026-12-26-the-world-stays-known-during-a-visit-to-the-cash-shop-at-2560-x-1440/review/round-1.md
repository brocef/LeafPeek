---
verdict: accepted
judges: 3
---

# Review round 1

Two fresh reviewers on bdc5c314, one for the recogniser and one for the rules; both READY, nothing blocking. Neither wrote the code. Their findings are answered in implement round 3. The Windows session ran criterion 11.

| Criterion | Verdict | Evidence |
| --- | --- | --- |
| 1 to 3 | met | `tests/test_cash_shop.py`; the reviewer's own altered pictures: found at 1/100 brightness, with a hand on any one mark, with a dialog in the middle; made-up screens reach 0.141 |
| 4 | met | `tests/test_whereabouts.py`, and the visit itself on Windows |
| 5, 6 | met | tests; repeats of 4.9 seconds keep the world, 5.1 lose it |
| 7 | met | the channel is the same on both versions in every simulated picture |
| 8 | met | 7,763 pictures by the builder; not repeated by the reviewer |
| 9 | met for its evenings | the reviewer's harder ones, with a visit before each logout and long stalls: 23 wrong against 21 of 20,000. Accepted and named as a limit |
| 10 | met | 0.08 ms; not looked for with a status bar |
| 11 | met | 28 of 28 pictures of the shop, lowest score 1.000; 19 more recordings at 2560 x 1440, three logins among them, best other score 0.418; the world right throughout |

**Not tried:** a visit in a share from a browser; a window over both inventory headings, which would lose the world after 5 seconds.

**Cuts:** looked at one by one; no name, points or character.

**Capability:** `reading/world-and-channel` says what the code does.
