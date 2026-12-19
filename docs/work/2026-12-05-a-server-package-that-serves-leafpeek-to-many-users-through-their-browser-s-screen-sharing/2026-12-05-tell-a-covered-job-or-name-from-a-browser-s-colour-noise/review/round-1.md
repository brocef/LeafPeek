---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-19 (autonomous run)"
---
# Review round 1

## How it was checked

- **Who reviewed.** The orchestrator, and a second, independent reviewer who read the code, broke the checks on purpose and searched recorded frames for covers that could pass. Neither wrote it.
- **What was looked for.** Whether a name can be read wrongly that was refused before, whether names read today are lost, and whether LeafPeek's own capture takes the same path as before.
- **Tests.** One full suite on the Mac on f1c61e2e, which holds the three items of this run and main: 5812 passed, 117 skipped. `check-rules` exit 0, `tcw validate` 0 errors.

## Findings

The independent reviewer had five, all corrected before this round:

1. On Windows' bar, which mixes two colours, the first version refused names in plain view. Repaired in 3118d614.
2. No test covered the tint check at the odd column starts at normal size. A test was added.
3. Counts in the spec were older than that repair. They were measured again.
4. The release note promised too much.
5. A comment gave a wrong number.

None was rejected.

## Acceptance criteria

All met. The trial on the Windows PC read name and job in 240 of 240 real browser pictures, as before; the largest brightness difference was 1.42, the limit is 2.0.

## Autonomous decisions

- **Name and job are read on shares that start on an odd column.** Codex advised to keep refusing them, since some names that are refused today could then be read wrongly (257 of 794,540 made-up covers, chosen
  to be hard). The orchestrator chose to read them: without it, name and job stay unread for the whole share, and what is left needs a cover of nearly the bar's own colour.
- **The independent reviewer judged that point alone** and said to keep it: odd starts get the same small risk that even starts have today.
- **Accepted: names can stay unread in a noisy picture,** on Windows' bar already with little noise (the table under Risks in the spec). The real pictures from both computers show no such noise.
- **The tint limit stays at 3.** The builder proposed 3.1 if the Windows trial came near 3. It reached 1.05, and 3.1 would give 791 wrong names in place of 747.
- **The implement round still lists the Windows trial as open.** It was done afterwards, on 93e9eeba; since then only comments changed in the reading code.
- **Not shown:** Chrome on Windows with the interface at normal size, and other browsers.
