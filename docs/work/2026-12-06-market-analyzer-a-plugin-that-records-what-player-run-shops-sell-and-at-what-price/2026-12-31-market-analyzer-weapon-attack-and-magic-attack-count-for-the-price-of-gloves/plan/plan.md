# Plan: Weapon Attack and Magic Attack count for the price of gloves

Commands run in `rust/`.

## 1. The tests, then the list

- `rust/market/src/groups.rs`: a module `tests` for criteria 1 to 4. They run without the change first: those of 1 and 3 must fail.
- The line "Gloves" of `PRIMARY` gets both attacks, first in the line. The comment above the list names the date of the decision.
- **Done when** `cargo test -p leafpeek-market` passes.

## 2. Python's books

- `rust/dev/src/visits.rs` reads the list `otherwise.jsonl`, as `evenings.rs` and `market_store.rs` do. Two of its questions ask for the price group of gloves.
- `rust/dev/src/otherwise.jsonl`: each difference in `market`, `market-store` and `market-visits`, after a look at each, with this reason.
- `rust/dev/src/otherwise.rs`: the text at its top, which names only the spot prices, and its test, which asks for the books that have something in the list. A difference of hundreds of thousands of letters can stand in the list by its checksum, with a test of its own.
- **Done when** `cargo dev test --books` agrees but for `market-played`, and `git diff --stat rust/books` shows no Python book.

## 3. The played book

- `rust/dev/src/played/market/situations.rs`: an evening in which three shops sell Work Gloves with 10 Weapon Attack, with 10 Magic Attack and with neither, all with nothing left. Another shop offers all three, and the page shows each.
- `rust/books/market-played.jsonl.gz`: written anew with `cargo dev write-played market`, after a look at each difference.
- `rust/books/faults-played.md`: either attack taken out of the line, and whether the book notices.
- **Done when** the comparison passes, and fails with either attack taken out.

## 4. Documentation Sync

- `docs/design.md` [Design-Decision]: section 12.5, "Price groups of equipment", the list of primary stats with the date.
- `docs/bundled-plugins.md` [Bundled-Plugins]: the sentence that says which stats must be the same.
- `docs/release-notes/upcoming/2026-12-31-market-analyzer-weapon-attack-and-magic-attack-count-for-the-price-of-gloves.md` [User-Visible].
- `CONTRIBUTING.md` needs no change: its "Answer books" says already what is done here.
- `docs/screenshots/` needs none: the one pair of gloves in a picture, Dark Cleave, has `hover to check`.
- The capability and the term need none (`capabilities.yaml` says why).

## 5. The checks

`cargo fmt --all --check`, clippy, `check-rules`, the build of `leafpeek-web` for wasm32-unknown-unknown, `tcw validate`, and one full `cargo dev test` through the lock. No file under `web/` or `plugins/` changes. `npm run test:browser` runs too, as CLAUDE.md asks after a change of a plugin.

## Verification

How often 3 shops sell the same gloves is seen only in play (the QA plan).
