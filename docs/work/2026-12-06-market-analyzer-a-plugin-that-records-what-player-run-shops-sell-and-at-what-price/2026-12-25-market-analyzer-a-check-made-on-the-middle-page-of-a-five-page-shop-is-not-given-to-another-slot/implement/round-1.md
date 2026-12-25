# Implement, round 1

Branch `keep-checks`, worktree `.claude/worktrees/agent-a9f88dc9aa8808633`. Not merged. It answers no rejection.

## What was done

1. **Steps 1 and 2** (c3bb905c): the tests, the column `visits.pages`, and the rule in `later.origins` and `Checks.see`.
2. **Step 3**: 162 lines of made-up shops, before and after. Wrong checks rose in none. The spec's section 5 has the numbers.
3. **Step 4** (4807faa8): `docs/design.md` and the release note.

## Tests

`tools/test.py` on 4807faa8: 15,876 passed and 241 skipped in the parallel part; 141 passed and 4 skipped in the timing part; none failed. `check-rules leafpeek/` finds nothing.

Most new conditions were broken one at a time, and a test fails for each but one: the number of pages in what `seen_then` remembers of its last question. It was kept, since the answer depends on it.

LeafPeek of commit 741b14f4 and the new one took turns at one database, in both orders. Both opened it and wrote into it. After a visit of the older one, the new one asked past the first page and gave the first page's checks.

## Old tests that changed

- `test_a_list_that_grew_gives_no_check_to_the_rows_put_up_and_a_guessed_page_is_never_kept_as_certain`: its shop went from three pages to four, which asks now. It keeps three, and a new test has the four.
- Four tests that name every column of `visits`.

## What the request had wrong

- **The same place is never the same page number** for two numbers of pages, but for the first page. So "carried where the place gives the same page for both" comes to "where the numbers agree".
- The last page's numbers are too low as well, and not only the middle page's.

## Known limits

Those of the spec's Risks.

## Not tried

The game itself, Windows, pictures from a browser, the stored pictures of player shops, and this branch together with `bar-through-box`.

## Records changed

No capability and no term.
