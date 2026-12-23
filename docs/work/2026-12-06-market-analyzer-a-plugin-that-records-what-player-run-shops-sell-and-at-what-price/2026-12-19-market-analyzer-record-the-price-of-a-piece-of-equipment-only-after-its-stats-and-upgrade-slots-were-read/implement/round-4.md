# Round 4: both parts joined, and the review of the web page

Branch `rule-page`. `rule-build` (36f6c268) was merged in bcb061c1. One conflict, in `docs/design.md`: the page's text and the game's new text on time both stay.

## The review's points
Texts and their tests are in 2bb9d469, the time and the last words of point 4 in dec74558.

1. **The own shop** says `no listed one checked` where only sold ones were checked, and `no sold one checked` the other way round.
2. **A checked piece that sells while its shop is open** has no note in its line for sale in "Newest listings". Its sold line has its group.
3. **"Lowest now"** has its own age from one day on, for equipment, in the list and in the details.
4. **The chart's two values** are called "Sold, 30 days" and "Listed, 30 days", for equipment only.
5. **"No unchecked row in the last 30 days."** stands where nothing was left unchecked, also where there was no row at all.
6. **One line below the list** says of how many days its prices are. It names "Lowest now" too, which has the same 30 days. An empty list has no such line.
7. **"Main stats" went** from the sentence below the open shop: "the same stats that count for the price. “Shown” in its details names those stats."
8. **Five rules without a test** have one each. These and nine rules of the new texts were broken once each, and a test failed each time.

## The page and the game after the merge
They say the same of each row, in another player's shop and in the own one: before a sale that one picture misreads, during it, and after it is taken back. The piece then counts as listed and not as sold. A new test does this, and
fails without 9c8731eb. As round 2 says, another player's shop keeps a sold row in the listings from that one picture: "Not checked" and "Newest listings" show it.

## Time
- **What changed:** `Page.checked` keeps an item until a seller who ever had it is written. `Store.written_of` remembers the names this run wrote, so that a corrected row still counts, and asks the tables for earlier runs.
- **Three tables are asked, not only the listings:** a part of the own shop's visit lists only rows that two pictures read alike, while its checks and slots can have more.
- **How long something is kept:** an item's records for 60 seconds at most, and a section drawn from them for 60 more. So a price that leaves the 30 days can stand for up to two minutes.

| The page after a real write, middle of 30 | Before | After |
|---|---|---|
| 1,100 visits, all items | 44 ms | 20 ms |
| 1,100 visits, equipment only | 58 ms | 18 ms |
| made-up year, all items | 1,040 ms | 769 ms |
| made-up year, equipment only | 1,309 ms | 903 ms |

Once a minute the page still takes as long as before. The rest is the item
`2026-12-23-market-analyzer-the-overlay-waits-while-the-web-page-is-built-longer-with-every-record`.

**The page comes out the same.** The old and the new code drew all parts after the same made-up writes, half of them a visit written again with other rows: 400 writes on 1,100 visits with the clock still, 400 with 10 seconds between them, and
100 on the made-up year. Every part was the same. A smaller comparison is a test. 13 rules of what is kept were broken once: one failed no test at first, and has one now.

## Pictures
The six pictures of the page were drawn anew. They showed one fault: with a colon in the chart's names, two equal values read "Sold, 30 days: and Listed, 30 days: 14.5K". The colon went.

## Full run
`tools/test.py` on dec74558 with these documents, on the Mac only: 12,201 passed and 156 skipped, then 141 timing tests passed and 2 skipped; exit code 0. `npm test`: 565 and 6 passed, exit code 0. Not run on Windows.
