# Books for something with memory: evenings

How a plugin's answer book can look, with the Market Analyzer as the example. Tried on 27 December, not only thought out.

## The form

An evening is a list of steps. Each has its time, what came in, and what Python gave:

| In | Out |
|---|---|
| `open`: the database as it was, as SQL text | the drawing for the overlay, all of it, before a display hides any |
| `state`: the values, areas and times, and the settings | the web panel and the card on the Overview, as they are sent |
| `event`: such as `whereabouts_changed` | the plugin's data (`report`) |
| `click`, `input`, `page`: by their id, as a page sends them | the lines of the database that are new or gone since the step before |
| `close` | the kind of error, where one is raised |

- **The clock is part of the step.** The Analyzer takes its clock from outside already. Nothing in it uses chance or another clock.
- **The database is compared by its contents,** in a fixed order, and not as a file.
- **The database's changes stand at every step,** not at the end alone. So a difference is found where it begins.

## The trial

I recorded every call that the 36 test files of the Market Analyzer make to an `Analyzer`, and gave the same steps to a new one. The recorder is 120 lines and changes no test.

| | |
|---|---|
| Tests run | 3,862 |
| of them with an Analyzer | 3,049 |
| Evenings recorded | 34,816, with 562,046 steps |
| Evenings that gave the same at every step | 31,494 (90 %) |
| Time, on 8 workers | under 6 minutes |
| Tests that failed with the recorder | 1, which counts the questions to the database |

The others, by their reason:

- **Two programs write into one database** (about 2,160 of them): `test_market_two_writers.py`. The spec has these tests written again by hand. That stays right.
- **The test itself writes into the database between two steps** (926). Mended by a step "the database is now this".
- **A locked or closed database** (28), and a write that fails: by hand, as the spec says.
- **About 200 I did not look into.** Most are in `test_market_sales_by_place.py`, where the steps of two Analyzers may mix too. Each needs its reason before the book is made.

**Size.** At most three evenings of each test, 1,325 with 30,606 steps, are 156 MB as plain text and **3.6 MB packed**, since one step is much like the one before. All 34,816 are not needed: most come from tests that try hundreds of made-up shops.

## What this means for the estimate

- **The sequences exist.** What has to be written is the recorder with its runner, the same runner in Rust, and evenings for what the tests ask in another way.
- **813 tests use no Analyzer.** They ask its parts directly: `test_market_own_rows.py`, `test_market_slot_sales.py`, `test_market_later.py`, `test_market_stocking_list.py`, and 153 of the 250 in `test_market_page.py`. Their functions (`compare`, `change`, `follow`, the prices, the page) take plain values and get single cases, as in `functions.jsonl`. The same recorder can write them, around those functions.
- **Rust can be built from the inside out:** `visits`, `slot_sales`, `sold` and `prices` with single cases first, then `store`, and the evenings at the end.
- **The other plugins** have the same outer form (`draw`, `web_panel`, `overview`, `data`, events and clicks). So one recorder at `leafpeek.plugin.Plugin` serves all four. I tried it only on the Analyzer.

## What an evening does not show

- **Wrong answers that Python gives.** The tests also say what is right; a recorded evening keeps only what Python said. So the known rare made-up sales are in the book as right. They need a mark, "Python is wrong here", with what truly sold, as the spec wants.
- **What the test looked at.** An evening compares everything, also what no test meant. A wanted change then alters many evenings at once. So the program must be able to say which steps differ and how, not only that they do.
- **Sums of prices and shares** are fractions. Rust must add in the same order. Medians and percents are rounded for the display, so a difference in a last digit shows only rarely; the raw values belong into single cases.
- **How sharp it is.** Faults have to be planted here as well. Rust should read an evening fast enough for thousands of them, but that is not measured.
- **Time and load:** how long a drawing takes with 100,000 listings, and two threads.

## Proposal

1. The recorder is made in `tools/`, at `Plugin` and at chosen functions, and writes one packed file for each plugin.
2. Of each test, the first three evenings go in, and more where a planted fault is not noticed without them.
3. Real evenings, played from recordings, stay in the data folder, since they hold sellers' names.
4. Tests that stay without a case are listed by name with their reason, as the spec asks for every test function.
