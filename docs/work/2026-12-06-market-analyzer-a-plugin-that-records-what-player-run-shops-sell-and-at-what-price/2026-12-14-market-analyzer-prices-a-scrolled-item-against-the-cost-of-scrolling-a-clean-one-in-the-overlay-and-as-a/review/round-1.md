---
verdict: accepted
judges: 1
---

# Review round 1

**Who reviewed:** the adversarial code reviewer (on origin/b-scrollprice, 1c277b8), then Codex (read-only sandbox, confirmed from
its session header) on origin/fix-scrollprice after the reviewer's notes were fixed.

**Adversarial code reviewer: ACCEPT**, nothing blocking. The committed tables are byte-identical to a fresh build from the kept
OSMS files of 2026-12-09 and share one generation ID; the solver matched an independent brute-force solver on about 200
reachable random cases; pairing follows criterion 8 (a)-(g); the read-only paths write nothing; 341 tests passed. Its notes,
fixed in 9d80702 (each with a test that failed first): `cost()` no longer crashes when no scroll adds a needed stat; a sold row of
the same name counts in the near-boundary refusal; `at_edge` measures the left margin inside the reader's area; `leafpeek price`
refuses a mismatched `--id` and out-of-order `--good`/`--bad`, and reports a locked or unreadable database plainly; the
60-second price limit counts in either direction. Follow-ups filed: the worn item's taller box pushing both boxes up (with a
collection task), and the clean price mixing items that share one name.

**Codex: REJECT** on one defect, no defect on the other four points (solver terms and restart, pairing, read-only paths, the
generation check): a target only an unpriced Chaos scroll can reach was reported as "can't be made from a clean one". Fixed in
0ec6821: it is now a missing price naming those scrolls, and "can't be made" is said only when even every scroll cannot reach
it; tested with LUK +4 in one slot (fails before the fix), through the verdict and `leafpeek price`. The documents now say the
solver stops at 1e-9 and the test's comparison method at 1e-12.

## Autonomous decisions

- An item marked (+0) whose stats lie beyond the assumed variation gives no verdict (Mac session; recorded in spec decision 4).
- Accepted after Codex's one defect was fixed with a test, rather than another review round: the fix is narrow, Codex found no
  other defect, and the owner checks this feature by hand at qa.
