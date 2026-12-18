---
verdict: accepted
judges: 1
decided-by: "Brian Cefali (standing rule, 2026-12-13)"
---
# QA round 1

Accepted under the owner's standing rule for items that are not features. The owner did not run anything. The Windows session ran criterion 10 and
scenarios 1 to 4 on the Windows PC on 2026-12-18, with main at dac8939e and no test run going. Memory is that of LeafPeek's own Python
(PagedMemorySize64) after 20 seconds.

- **Criterion 10:** passed. `tests/test_cli_openblas.py`: 23 passed.
- **Scenario 1, `browser-share`, variable not set:** passed, 40 MB.
- **Scenario 2, `browser-share`, OPENBLAS_NUM_THREADS=16:** passed, 522 MB. The player's own value is kept.
- **Scenario 3, `read`:** passed, 41 MB.
- **Scenario 4, `host-process`, variable not set:** passed, 524 MB, unchanged as intended.

**Not tested:**

- Scenarios 1 and 3 with the game open, as the plan asks: no picture arrived and no window was followed. The memory is taken when NumPy loads, so
  the game is not expected to change it.
- Scenario 5, on the Mac, by hand. The full suite has passed there many times since, most recently on 2026-12-18.
