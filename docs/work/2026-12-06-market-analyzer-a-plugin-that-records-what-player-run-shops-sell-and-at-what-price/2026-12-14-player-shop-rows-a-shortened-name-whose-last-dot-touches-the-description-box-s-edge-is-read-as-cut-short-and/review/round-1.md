---
verdict: accepted
judges: 1
---

# Review round 1

**Who reviewed:** Codex (read-only sandbox, confirmed from its session header) and the adversarial code reviewer, both on
origin/b-lastdot (87ed4a5) against origin/main.

## Verdicts

- **Codex: ACCEPT.** No defect on any point. With the second reading changed in memory to accept any text, the refusal tests,
  the sweep with real description-box pieces and the dense seven-hand sweep all fail in both letter sets.
- **Adversarial code reviewer: ACCEPT.** It checked the font argument against the real letter sets: "." is the only glyph with
  a lone one-pixel column and two empty columns either side. It swept all 5,100 drawable names per set: every dot-and-gap
  pattern is a real "...", and reading the cover's column four ways gives 0 other items. It faked the last two dots with a
  cover's pixels at about 30,000 places per set: every reading is a true beginning of the name, or refused. A price cannot change,
  because "mesos" must be wholly visible. Three looser versions of the rule each fail a test.

## Notes, settled in this round

1. `descriptions._row_text` (descriptions.py:393) also calls `_row_line`. For the exact case this item fixes, it now pairs a
   description with "X..." where it had "". By the same argument the text is true, and `candidates()` handles "...". Recorded
   here; no change needed.
2. The spec's Risks section says the module docstring states the font fact; the fact is in the comment at
   player_shop.py:259-266, where a reader of the rule looks. No change.
3. The sweep's timing comment in tests/test_shop_covers.py said 15 seconds a font set. Changed at merge to about 25 seconds
   idle and about a minute under load (the reviewer measured 55-64 s at load average 12-24).

## Autonomous decisions

- Accepted on both reviews (Mac session).
