---
verdict: rejected
judges: 1
---

# Review round 1

A multi-review of implementation round 1, at fa0316b8: the TCW reviewer (every criterion; `npm test` 243 passed, also from a
fresh clone with `npm ci`; `npm run check:next` passes; the Python suite with no Node on PATH passed apart from
`tests/test_minimap.py::test_speed`, a timing test that missed its 5 ms by 0.2 ms on a loaded machine and passes alone; check-rules
and `tcw validate` clean), Codex (read-only, five bounded questions; `sandbox: read-only`, HEAD and the tree unchanged after) and
the local model (the reader in five slices). The orchestrator checked every finding against the code.

Criteria 1 to 6 and 8 to 18 are met. Criterion 7 is not.

## Accepted findings, to fix

1. **A sort the player chose crashes the page when the next view has fewer columns** (TCW reviewer). `Table.tsx:20-25` keeps
   `chosen` across views; `sortRows` then reads a cell that does not exist and `sortKey` throws, taking the whole React tree
   down. Reproduced in jsdom: a 3-column table sorted by "C", then the same table with 2 columns. Ignore a chosen sort whose
   column is outside the new columns, as `Chart.tsx:21` does for its range. Test it.
2. **Tones on a part or a table row are not drawn** (TCW reviewer; criterion 7, goal 4):
   - `Stat.tsx` never reads `part.tone`. The kit sets it (`leafpeek/ui_parts.py:147`), docs/plugins.md shows it, and the
     overlay uses it when the value gives none (`overlay_layout.py:633`). Draw the stat in its tone when the value's own tone is
     neutral.
   - A table row's tone class on `<tr>` (`Table.tsx:63`) is overridden by each cell value's `lp-tone-neutral` colour, so the row
     shows neither colour nor mark.
   - Progress and the chips group show their tone's colour but no mark, and each chip's own colour hides the group's.
   Each with a test that fails today.
3. **A paged table's Later can step past the end** (Codex). `Table.tsx:84-93` enables Later by the rows shown but steps by the
   most rows ever seen: after a 50-row page, `{offset: 0, total: 20, rows: 10}` sends offset 50. Later should never ask past
   `total`; keep Earlier stepping a whole page as the spec says. Test it.
4. **A chart's reference line beyond `clip` is drawn outside the plot** (TCW reviewer, minor). Clamp it, or leave it out, as the
   overlay does.

## Rejected

- **Codex: a colour with a trailing newline is accepted.** JavaScript's `$` without the `m` flag does not match before a final
  newline; `/^#[0-9a-f]{6}$/i.test("#abcdef\n")` is false, the same as Python's `fullmatch`.
- **Codex: `--library` defaults to the repository.** That is the command's purpose; `--css`, `--mark` and `--docs` default there
  too, and the tests pass all four.
- **Local model: `rows.length <= total` makes a paged table unpaged.** It is Python's own check (`ui_parts.py:752`): a table
  cannot send more rows than its total.
- **Local model, question 1 on `decimal.ts`:** its answer was lost; checked by the orchestrator. `decimalOf` throws on a number
  that is not finite (`JSON.parse("1e400")` is `Infinity`), but every number reaches the formats through `n()`, which drops
  anything beyond 2^53 - 1. No defect.

## The implementer's six choices

All six are accepted, as the TCW reviewer judged: a null `value` keeps typed text; descending keeps figures first and empty
cells last; "0 of N"; `LookProvider`; `test/setup.ts`; the named `userEvent` import.

## Needs a separate change

- `Value` draws ages and clocks from `Date.now()` and the browser's time zone, so a page rendered on a server will not match the
  browser's first draw (React hydration). Noted on the server epic; child 3's local app renders only in the browser.
