# An open shop is still saved every few seconds when the computer's clock is set back

While a shop is open, the Market Analyzer writes what it has seen every few seconds, so that little is lost if the tab or the program is closed. How long ago the last writing was goes by the computer's clock (`now - visit.written < WRITE_EVERY`). If that clock is set back while a shop is open, the difference stays below the limit, and nothing is written until the clock has caught up or the shop is closed.

- **Tried in both versions, the one in Rust and the one in TypeScript:** a shop is open, and after 5 seconds the clock is set back by one hour. In the 1,795 seconds that the shop then stayed open it was not written once, only at its end.
- **What is lost:** if the tab is closed in between, everything since the last writing. If the shop is closed as usual, nothing.
- **How often:** seldom. A clock that is put right by seconds delays the writing by as many seconds. Summer time does not matter, since these times count from 1970.

What should change: the time since the last writing goes by LeafPeek's own clock, or a difference below 0 counts as time to write.

To be decided with it: whether the version in Rust is mended too. The new one takes its place at step 12 of the Market Analyzer's move; an answer that differs between the two before then has to be named in the comparison.

## Origin

Found on 2 January 2027 by the review of step 5 of `leafpeek.work/2026-12-29-the-market-analyzer-is-written-with-the-plugin-kit`. It did not hold up that step, since both versions do the same.

## References

- `rust/market/src/visits.rs` and `plugins/market_analyzer/visits.ts` (`see`, `WRITE_EVERY`) — where the time is compared.
- Criterion 10 of the move's specification (`spec/the-move.md`) — at most 15 seconds may be lost.
