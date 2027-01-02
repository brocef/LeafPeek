# The programs of the trial

What the numbers in `2027-01-01-what-was-tried.md` were made with. They are not kept up. They need the made-up stores, which are not in the repository, except for `hand.py`, which runs by itself: `python3 hand.py`.

- `made.rs`: fills the made-up year, `fill(db, 20_261_231, 100)`, into a store that the Market Analyzer has just made, with all its tables. It comes from the local branch `trial-market-store`, and was built with `leafpeek-market` and the crate `reader`.
- `plus.py`: makes the second store from the year.
- `spots.tsv`: from which price an offer is for the shop's spot. Written by `compare.rs spots NAMES`; items that are not in it have none.
- `change.py`: an old store into the new form, and the days that are due.
- `one.py`: one day of the comparison. It cuts the old store at that moment, changes it, sums it up and lets `compare.rs` ask both. The names to ask for are all that the year's listings have.
- `hand.py`: sums reckoned by hand, and stores made by chance.
- `views.sql`, `compare.rs`: today's Rust code reads the new form (`leafpeek-market` with the feature `proof`).
- `change-over.mjs`: the change as a plugin does it, with one database open at a time.
