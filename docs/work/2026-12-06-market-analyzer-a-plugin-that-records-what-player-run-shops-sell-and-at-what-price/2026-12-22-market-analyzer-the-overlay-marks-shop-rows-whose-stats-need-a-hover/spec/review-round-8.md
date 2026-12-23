# Review round 8 of the spec (23 December 2026)

The code review of the later visits, on 92c2e0d7. Its sequences were played first and showed each fault. The orchestrator decided on each finding; spec 5 and 6, criteria 14 and 17, the plan and the design are corrected.

| Finding | Decision | Change |
|---|---|---|
| 1. **Blocks.** A piece goes and one alike is put up while the shop is open: the new one has the old check, the day after too | What the visit's slots showed before speaks like a visit in between | `Checks.sights` keeps it, and `later.follow` asks it by the same code (`_says`). A check that only this speaks against is stored as ended |
| 2. **Blocks.** A check without a slot goes to an alike row on another page | Only where every page was seen, then and now | `later._whole`. Without stored slots: the shop now seen whole, and one such row listed then |
| 3. Page 1 is stored as it was when a removal shows only on page 2 | Left out until it is seen again | `Checks._doubt_before`, also when the last page becomes another one or there are fewer pages |
| 4. A visit that saw the shop empty says nothing | It closes every row | A picture can tell an empty shop from one not read: no rows, and the bar's grey arrow. The database cannot, so there a visit with neither slots nor listings counts as empty |
| 5. The own shop's finished part can say sold where its listing says for sale | It says what its listing says | `Checks.before` goes by the listing and by what sold in the part, no longer by the time the next part began |
| 6. A hover that agrees with a check taken over is not kept | Left as it is: a rare hover | A line in spec 5 |
| 7. Rules that no test noticed | A test each | `tests/test_market_seen_before.py` |

**Found on the way.** Once a newer hover's check had ended, the check of an older visit came back in that slot, though it is of the piece before that one. A check that is left out now closes its row.

## Measured
600 made-up shops a line (two seeds), five days each, played through the analyzer. Rows hovered before that ask again, and checks on a wrong piece among about 60,000:

| Shops | Ask again, before | after | Wrong, before | after |
|---|---|---|---|---|
| alike rows rare, changes between the visits | 1.16 % | 1.17 % | 15 | 15 |
| the same, alike rows common | 2.26 % | 2.28 % | 69 | 46 |
| the same, every row alike | 8.88 % | 8.88 % | 3,182 | 3,182 |
| alike rows rare, a change after 3 of 10 pages looked at too | 4.50 % | 5.19 % | 57 | 29 |
| the same, alike rows common | 7.08 % | 8.05 % | 262 | 135 |
| the same, every row alike | 14.92 % | 16.44 % | 4,331 | 3,275 |
| the own shop, alike rows common, such changes too | 7.07 % | 7.86 % | 296 | 171 |
| alike rows common, 1 in 5 days emptied and filled with alike pieces | 1.86 % | 1.70 % | 16,797 | 37 |

- **The round's model** gives the same table as in implement round 1, line by line: it has neither changes within a visit nor checks without a slot.
- **The time of a picture** with something new, 20 rows and 150 visits: 4.1 ms, also in a visit that changed ten times (95 of 100 pictures under 4.8 ms, before 4.7).
- Each of 48 new or changed rules was taken out by itself, and a test failed each time.
- `tools/test.py`: 11,683 passed and 156 skipped, then the timing tests, 141 passed and 2 skipped; exit code 0.

## Left open
- **In a shop set up anew** a check *with* a slot still goes to the one row alike to it when a page was not seen. Asking for whole lists there too would leave 8 wrong checks of 17 in the fourth line's shops (first seed), but in ordinary shops
  4.6 % of the rows would ask in place of 3.1 % (the model, alike rows rare). Not done.
- **A piece that moved to the page before** has a check without a slot, so in a shop of two pages it asks again in the next visit.
- **The last part of the own shop's visit,** which no next part follows, still says sold where its listing says for sale: else a sale in it could be lost.
- **Checks hovered in the same visit** go wrong in shops of alike rows that change meanwhile: part 1's code, a separate change.

## Codex's last check of both halves together (b9f56988, read only)

| Finding | Decision | Change |
|---|---|---|
| Blocks. A finished visit that began later than now, after the computer's clock was set back, gives its checks | Accepted, though rare | `Store.earlier` leaves it out |
| Should fix. When the database is locked while the earlier visits are asked for, the drawing stops, and every picture tries again | Accepted | The rows ask for a hover meanwhile, and it is asked again after `WRITE_EVERY` seconds. Checks of a shop with another title are dropped at once |
| Should fix. A check that ends after its piece was seen sold loses its stats in the sold table | Left as it is: an ended check can also mean that the stats were another piece's. The sale still counts, as `not checked` | None |

Tests: `tests/test_market_history_refused.py`. No further round is planned.
