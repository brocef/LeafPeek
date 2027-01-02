# Find out why the kit's test reader on Windows once could not write its answer

On 1 January 2027 one test of the plugin kit failed on Windows, once in seven whole runs. A test that fails without a known cause hides real faults, so the cause should be found, or the test made so that it cannot happen.

- **The test:** `web/plugin-kit/test/database-orders.test.ts`, "in any order LeafPeek's reader has every byte of what it took", with `LEAFPEEK_DATABASE_SEED=55`.
- **What it said:** "the reader has ended", and just before it the reader (`leafpeek-dev kit-reader`) printed "failed to write whole buffer". That is Rust's word for a write that succeeds and takes 0 bytes.
- **What is known:** the reader's files lie in memory, so it can only be its standard output, the pipe to the test. It did not come again with seed 55 alone, in six whole runs, or in some 7,700 orders with four runs side by side.
- **Since then** the reader says which write failed and with how many bytes, and the test says with what the reader ended.

## To be answered

- Why does a pipe that Node made take 0 bytes on Windows?
- Can the same happen where LeafPeek writes to a plugin's program (`rust/host/src/plugins/program.rs`, `write`)? There a failed write counts as the plugin's end. Those pipes are made by Rust and not by Node, so it need not.

## Origin

A bug, seen in the Windows run of `leafpeek.work/2026-12-29-the-plugin-kit-has-a-database`, second review round.

## References

- `rust/dev/src/kit_reader.rs`: the program that failed.
- `web/plugin-kit/test/database-places.ts`, `inTheReader`: what starts it and reads its answers.

No blockers.
