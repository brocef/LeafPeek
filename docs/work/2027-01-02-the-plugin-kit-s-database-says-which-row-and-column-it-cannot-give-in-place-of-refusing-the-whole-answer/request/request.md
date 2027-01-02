# The plugin kit's database says which row and column it cannot give, in place of refusing the whole answer without a word on it

When one value in an answer cannot be given to a plugin, such as a number above 2 to the power of 53 or a text that is no UTF-8, the kit refuses the whole answer and does not say where the value stands. The plugin has to search for it itself. The Market Analyzer does so, and every other plugin with a database would have to as well.

## What should change

The error names the row's number in the answer and the column. Nothing is left out by itself: that would hide damage from a plugin that does not ask.

## Origin

Found on 2 January 2027 while step 6b of the Market Analyzer's move was built.

## References

- leafpeek.work/2026-12-29-the-plugin-kit-has-a-database: the database
- `rust/kit-store/src/answers.rs`: where the answer is refused
