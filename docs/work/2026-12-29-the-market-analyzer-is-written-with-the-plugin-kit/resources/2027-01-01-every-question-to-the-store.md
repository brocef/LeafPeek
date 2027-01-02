# Every question to the store, and what it loses

1 January 2027. **How the list was made:** the ten tables were taken from `rust/market/src/store/opening.rs`. Then every statement in `store.rs` and `store/*.rs` that reads or changes one of them was read, with the function around it and all callers in `rust/market/src` and `rust/leafpeek/src`. No other file speaks to the database, but for proofs and tests. A question without a limit in time is one that can reach behind 40 days.

## By table

| Table of today | In the new form | After its visit is summed up |
|---|---|---|
| `visits` | `visit`, `seller`, `world`, `seller_world` | the worlds and the number of visits stay |
| `listings` | `offer`, `item` | item, first and last sight, your own last price and the numbers stay |
| `sales` | `sale` | the number stays |
| `checks` | `looked`, `stats`, `totals` | goes |
| `slots`, `places` | `slot`, `place` | goes |
| `counted` | `counted` | goes, and so does what whole visits keep of an opening that lies so far back |
| `stocked` | `stocked` | stays; it hangs on no visit |
| `unnamed`, `unnamed_rows` | `unnamed`, `unnamed_offer` | the last sight of each item stays |

## Questions without a limit in time

| Function | Who asks | What it needs of old visits |
|---|---|---|
| `counts` | the page and the panel | how many visits and rows: `total` |
| `listing_count`, `newest_listings` | "Newest listings" and its pages | nothing: whole visits alone, or the last pages would be empty |
| `stack_was` | the old price of throwing stars | the visit before; exception 2 |
| `last_seen` | the page | nothing: the newest visit is always whole |
| `items` (`with_names`, `add_names_in_looks`) | the list of items | number, category and last sight: `item.seen` |
| `identity`, `identity_in_looks` | an item's number and category, also in `leafpeek price` | its first record: `item.first`. For a name that only shops without a seller had, the lowest `item.id`, since items are written in the order in which they are met |
| `own_listings`, `own_had` | your last price, "only for your spot" | `own_price` |
| `worlds` | whether the page names worlds | `world.last` is not null |
| `newest_world` | which world is meant, also in `leafpeek price` | the highest `world.last` |
| `worlds_of`, `servers`, `of_world` | for which world a visit counts | `seller_world`; exceptions 4 and 5 |
| `previous`, `compared_with`, `last_before`, `last_finished`, `before_it`, `record` | what sold since the last visit | the visit before; exception 2 |
| `earlier`, `saw` | equipment that asks for no second hover | the shop's visits with no more than 7 days between two; exception 7 |
| `sold`, `shops_that_sold`, `sold_in`, `sold_slots`, `visits_of` | prices of equipment that sold | when a piece was first seen sold; exception 3 |
| `evening`, `others_opening`, `since`, `stored`, `shared_later` | the sales of your own shop since it opened | all records since the opening; exception 6 |
| `had`, `written_of` | whether something has to be read anew | nothing: what it leads to is made from whole visits |
| `stocked` at opening | whether the next visit is an opening | `stocked` |

**Exception 6 in detail.** `shared_later` takes all that sold since the opening, less what the records of that opening have stored. Were the first of these summed up, their sales would be stored a second time. So the day's work deletes `counted` by the opening and not by the visit.

## Questions with a limit

`listings_of`, `listings_since`, `in_places`, `checked_listings`, `sales` and `unnamed_of` are asked for 7 to 30 days; "Newest listings" asks `checked_listings` from the oldest row it shows. `rows_in_looks` and the second question of `items` look back 7 days. `without_others` looks at the time of the open visit. `place` changes visits of this run alone, and a day with such a visit waits.
