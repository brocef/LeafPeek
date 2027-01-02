// What is sold as a whole stack: throwing stars. After rust/market/src/stacks.rs.
//
// A row can say "700 for 644,444", but nobody can buy one star of it, so its price is the price of the stack, however many stars it holds. Everything that works out a price for one, or counts what is in stock or was
// sold, asks here.

/** The game's numbers for them, and for what is thrown like them: knives, snowballs, tops and icicles. */
const [FIRST, LAST] = [2_070_000, 2_079_999];

/** Whether an item is only sold as a whole stack. Not known of a row whose item has no number: it counts as any other. */
export const isWholeStack = (item: number | null): boolean => item !== null && FIRST <= item && item <= LAST;

/** How many a row's price is divided by, for the price of one: its bundle, or 1 where the whole stack is the one. */
export const pricedAs = (item: number | null, perBundle: number): number => (isWholeStack(item) ? 1 : perBundle);
