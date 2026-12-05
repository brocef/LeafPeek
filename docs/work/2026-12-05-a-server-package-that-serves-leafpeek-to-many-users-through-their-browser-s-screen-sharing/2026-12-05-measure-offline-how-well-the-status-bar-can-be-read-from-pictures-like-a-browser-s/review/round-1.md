---
verdict: accepted
judges: 1
---
# Review round 1: measuring tolerant reading offline

Reviewed by a read-only `adversarial-code-reviewer` agent, which did not write the script, with synthetic pictures
of its own.

## Criteria

1. Met: 5 recordings and 308 pictures at the double-size interface; the table is printed.
2. Met: the report gives the table, says how far the simulation is from Chrome, and names what inventory, shop,
   descriptions and gain messages test exactly.
3. Met: no file in `leafpeek/` changed for this item.

## Findings and what was done

- Accepted: the NV12 maths and the patching of `status_bar` were checked correct. The phase was measured on the last
  48 rows and applied from row 0, which is wrong for odd heights; fixed and checked on 80 and 81 rows (all the
  recordings were 1440 rows, so the results stand).
- Accepted: the report overstated the brightness result ("every number fails at 170 or 190") and the repair ("in
  every case, whichever way"), gave guesses as causes, said "four ways" for three, and lacked the main caveat that
  the simulation is kinder than Chrome. All corrected.
- Not done: recording the chosen phase, and limiting the phase search to the middle columns. Neither changes these
  results; noted for anyone who builds tolerant readers.
