---
verdict: accepted
judges: 1
---

# Review round 1

**Who reviewed:** Codex, read-only, at f76b70de, on four questions (its own ending: NOT DONE). The orchestrator, who wrote none of the code, read the change, decided on the findings and wrote this round.

## Checks run

- Full run at f76b70de: 8504 passed, 154 skipped; the timing tests 23 passed, 2 skipped; exit 0. Main has since gained one work item, no code.
- `leafpeek/platform/` and the dependencies: no difference to main.

## Codex's findings

1. **A shop of one row, sold from while the mouse is on the seller's name, loses its labels until the name is read again,** and with them the row memory and the hover. True, and accepted: the spec names it under Risks. It needs three rare things at once, and nothing is stored wrongly. Taking the title alone would bring back the bug for shops with the same title, which the owner's records do show.
2. **No test for that case, for the row memory's return, or for the moment a part of the own shop begins.** Accepted as they are. The first is a stated limit; the memory and the hover are built again by the next pictures.
3. The types and contents of `visit.rows` and `visit.last`: no defect.

## Criteria

1 to 8 are met, each by a case in `tests/test_market_second_shop.py`; the worker saw every case fail against the old code or a wrong change.

**Not checked:** the running game.

**Capabilities:** none changed, and none needed to.
