// Where a row stands in a player's shop, by the scroll bar. Its number there is the kit's to say (`helpers.slotOf`). The kit gives the two measures at run time (`helpers.shopWindow`), and what the rules here need has to
// be there before: a test holds them to the kit's.
import type { ShopPage, ShopSpot } from "@leafpeek/plugin-kit";

/** How many rows of the list are in sight at once. */
export const ROWS = 6;
/** Where the scroll bar's thumb stands at the end of the list. */
export const SCROLL_END = 186;

export type Spot = Readonly<ShopSpot>;

/** Whether both are the same place. Two that are not known are, too. */
export const sameSpot = (one: Spot | null, other: Spot | null): boolean => one === other || (one !== null && other !== null && one.page === other.page && one.row === other.row);

/** A place as a text, for `Keyed`. */
export const spotText = ({ page, row }: Spot): string => `${page} ${row}`;

const height = (page: ShopPage): number => (page === "top" ? -Infinity : page === "bottom" ? Infinity : page);

/** Whether the one page comes before the other in the list. */
export const isBefore = (one: ShopPage, other: ShopPage): boolean => height(one) < height(other);

/** The order of two pages, from the top of the list. */
export const comparePages = (one: ShopPage, other: ShopPage): number => (isBefore(one, other) ? -1 : isBefore(other, one) ? 1 : 0);
