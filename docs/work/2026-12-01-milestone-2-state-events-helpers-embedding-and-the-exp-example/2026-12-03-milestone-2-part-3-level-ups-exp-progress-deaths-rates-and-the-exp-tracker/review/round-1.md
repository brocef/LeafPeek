---
verdict: rejected
judges: 1
---

# Review round 1: level-ups, EXP progress, deaths, rates and the EXP tracker

**Who reviewed:** a separate read-only agent, as a quick review. The session that wrote the change reproduced all four findings with failing tests and accepts them.
Criterion 4 does not hold (findings 1 and 2), and the rate of criterion 8 can be wrong (finding 3). No counterexample to the others was found by reading.

## Belongs to this change

1. **Blocks:** after a death that was out of sight, the next death can be missed.
2. **Blocks:** an EXP loss seen only after the revival is announced as a second death.
3. **Blocks:** after a stretch without pictures, the EXP tracker's rate is too high.
4. An EXP misread while HP is above 0 is announced as a death. The reviewer called this a design question; it is decided together with finding 1.
