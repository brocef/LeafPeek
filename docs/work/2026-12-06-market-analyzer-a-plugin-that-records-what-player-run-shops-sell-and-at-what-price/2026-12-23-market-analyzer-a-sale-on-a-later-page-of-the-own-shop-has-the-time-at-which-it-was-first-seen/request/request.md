In the player's own shop, a sale on a later page can be dated hours too early on the web page's "Sold in the last 7 days".

**Why:** only a sale on the first page begins a new part of the own shop's visit. One on a later page gets the time at which its part began: 10 hours early in a made-up shop that was open for 10 hours. A piece that was hovered gets the next part's beginning, if there is one.

**Asked for:** a sale has the time at which LeafPeek first saw it, on every page. Proposed by the builder: the table `slots` keeps when each slot was first seen sold. Older databases get the column when they are opened, as `checks` got its `slot`.

It matters little for the 7 days, and more for prices that weigh by age. It should be settled before the pricing rule uses these dates.

Found on 23 December 2026 while building the table (`spec/review-round-8-page.md` of the hover mark's item).
