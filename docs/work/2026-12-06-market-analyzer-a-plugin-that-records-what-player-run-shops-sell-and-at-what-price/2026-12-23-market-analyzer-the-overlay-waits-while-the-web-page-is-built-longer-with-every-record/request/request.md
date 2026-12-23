The Market Analyzer builds its web page in the same step that draws the overlay. Each time a shop's visit is written, the page is built anew, and the overlay waits for it. This grows with the records.

**Measured** on 23 December 2026 on the Mac, on made-up records of the most listed equipment, 36,500 visits (100 a day for a year):

| Page | Time after a write |
|---|---|
| nothing opened | 500 ms |
| an item searched | 513 ms |
| two more rows opened | 566 ms, and about 260 ms with half the records |

About 440 to 490 ms of it is older than the stats and the sold table. With the owner's records of now (about 1,100 visits) nothing of it should be felt.

**Asked for:** the overlay does not wait for the page, however many records there are; and the page does not read all records again for one new visit.

Things to look at first: whether anybody has the page open at all; what is read from all visits and what only from the last 7 days; and whether the page can be built in the background and shown when it is ready.
