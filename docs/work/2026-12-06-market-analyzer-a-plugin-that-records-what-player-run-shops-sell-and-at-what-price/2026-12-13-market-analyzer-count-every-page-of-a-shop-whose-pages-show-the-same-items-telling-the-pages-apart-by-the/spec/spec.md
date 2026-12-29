# Spec: count every page of a shop whose pages show the same items

**Written anew on 2026-12-28, for LeafPeek in Rust.** The earlier spec, its plan, the reviews and the trials are on the branch
`identical-pages`, which was built in Python and never merged. This one keeps what is still needed of it.

## Capability changes

- Changed: `plugins/market-analyzer`, its gap about equal rows on different pages.

## Problem

A picture shows one page of a shop, and a listing is stored with the most rows of its kind that one picture showed. So the shop
recorded on 2026-12-21 had 12 rows on the web page, where it has 24: its last two pages are the same.

Since 22 December each row's true place in the list is known (`ShopSlots`) and stored with the visit (the table `slots`). The sales already go by
the places. The figures "Seen listed" and "Seen sold" of an item did not.

## Design

- Both figures take, for each visit, price and bundle, the larger of two numbers: the rows of the listings, as before, and the places that showed such a row.
- The player's own shop is counted as before, as decided for the old branch too. Its visit is cut into parts that take over each other's places, and a part
  can have one row at two places after another was taken out. One evening of the answer book showed it.
- What is stored does not change, so 0.3 still opens the database, and visits that are stored already are counted right as well.
- Sales, prices and what a visit is compared by stay as they are.

## What of the old branch is not taken

- **Its rule that tells pages apart** by what differs between them. It was needed while nobody knew whether a list moves by whole pages. It does (the owner, 2026-12-22).
- **Its table `more_rows`.** The places say the same.
- **"listings kept" on the panel.** It counts records, and would need all places read at each start.

## Acceptance criteria

1. The recorded shop: A 2 sold, B 9 for sale and 2 sold, C 8 for sale and 3 sold, whether its pages are turned down, up, or both.
2. One item on every place of three pages: 18 rows. The old rule gave 6.
3. A page seen again adds nothing, nor does a picture whose thumb does not read.
4. No made-up shop has more rows of an item counted than it has, while the seller takes nothing out. When rows are taken out unseen, at most a page too many.
5. The stored listings, the sales and the prices are as before: the five answer books of the Market Analyzer agree, but for one evening whose new number is right.

## Not solved

Two full pages with the same wares, each ware once on a page (`ABCDEF`, `ABCDEF`), still count too few: `ShopSlots` takes the second for the first in a list of
another length, and begins anew. This is a known limit of `docs/design.md`, "The true place of a row in a player's shop". The hovers and the sales go by the same
numbers, so another rule there could make up sales, and needs an item of its own. No recorded shop shows the case.
