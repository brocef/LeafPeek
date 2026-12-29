---
verdict: accepted
judges: 1
---

# Review round 1 (29 December 2026)

Reviewed by an agent and by Codex at f0c5f92b9. Neither found a picture whose answer differs.

- **The agent's own comparison:** old and new beside each other for 4 minutes on made-up pictures, 138,528 areas, no difference in list, order or stored pointer. Of 16 planted faults 14 were caught.
- **Mended:** the test of `places_within` missed one wrong limit at the lower side. It now has a shape with pixels in the last row of the largest square, and fails with that fault. A comment of `places_holding` named a use that it no longer has.
- **The other fault not caught is none:** areas of exactly 32 pixels may be counted either way, with the same answer.
- **The failing browser test** had nothing to do with this change. It expected 8 panels, and there are 11. It now takes them from their list.
- **Windows:** 6,018 stored pictures read by main and by this branch, 1,680 of them with a player's shop, no difference. A shop's panel takes 1.2 ms in place of 2.6, by the clock.

**The full run on Windows** at e7b3f14d7, with the other changes of the day: 1,288 passed, 0 failed, 18 left out; Clippy clean; all 39 answer books pass.
