On 2026-12-28 `a_second_leafpeek_on_the_same_folder_ends_and_what_only_reads_does_not` (`rust/leafpeek/tests/run.rs`) failed once, while other heavy work ran on the Mac:

    panicked at leafpeek/tests/run.rs:675:42:
    called `Result::unwrap()` on an `Err` value: Disconnected

So a `leafpeek run` that the test had started ended before it printed its first line, and the test does not say why: it never shows what that run wrote as errors. Line 675 is in `begin`, which is called twice: for the first run, and for the last one, after the first has ended.

The same file then passed three times in a row, and so did all tests of the four packages. The cause was not looked for. It can be the test or a real fault: a new start that is refused although the one before it has ended would hit a player who restarts LeafPeek.

Wanted: `begin` shows the errors of a run that ends early, so that the next failure explains itself, and then the cause is found and mended.
