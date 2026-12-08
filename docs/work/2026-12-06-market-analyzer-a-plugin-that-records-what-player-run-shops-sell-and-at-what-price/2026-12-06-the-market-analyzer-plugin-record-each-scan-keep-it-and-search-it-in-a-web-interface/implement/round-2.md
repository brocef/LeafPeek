# Implement, round 2

Answers review round 1:

- **The crash double count:** the store takes every visit left unfinished as finished when it opens, so the next
  visit is compared with it. Test `test_a_visit_left_open_by_a_crash_does_not_make_its_sales_count_twice`, which fails
  without the change (checked by removing it).
- **Unseen stacks taken as sold:** a stock drop is counted only when at least as many of the item's stacks at that
  price were seen as in the previous visit. A stack that sold out shows as a sold row, which is still counted. Test
  `test_a_visit_that_did_not_see_every_stack_counts_no_drop`. The spec says so (amended).
- **Sold rows and drops** are combined by taking the larger, because a stack seen selling out is both; it undercounts
  when one stack drops and another, never seen before, is shown sold. Said in `compare`'s description and the spec.
- **Criterion 10:** checked through `leafpeek.host.web_page.serve`, the server that `run --page`, `browser-app` and
  `examples/web_page.py` all use, with a real host and plugins and made-up data; neither command itself was run.
  Screenshots are kept in the scratchpad (`market-analyzer-item-page.png`, `market-analyzer-listings.png`) and were
  sent to the owner, but not into the repository, which keeps no screenshots. QA runs `browser-app` itself.
- The page address is printed once; docs/plugins.md's sentence reworded; the spec's example seller is made up.

Left for the parts that read the server: shop identity by seller and server in `prices`, and what a flickering server
reading does to visits (comment on the server and channel part).

Checks: `.venv/bin/pytest` 1055 passed, 4 skipped; check-rules clean; tcw validate 0 errors.
