// Where the rows of a player's shop lie in its window. The numbers are those of rust/helpers/src/shop_window.rs; rust/books/helpers.jsonl holds both to them.
import type { Place } from "../values.js";
import { aNumber, kindOf } from "../words.js";

/** The places in the window of a player's shop, in pixels of the game's interface from the window's upper left corner. */
export const SHOP_WINDOW = Object.freeze({
  /** How many rows of the list are in sight at once. */
  rows: 6,
  /** The first row. */
  firstRow: Object.freeze({ x: 5, y: 156, width: 199, height: 36 }),
  /** From the top of one row to the top of the next. */
  pitch: 40,
  /** The `scroll_position` of a list that is scrolled to its end. */
  scrollEnd: 186,
});

/**
 * The two points where the mouse can be while the description of an item shows, whose `place` this is: the second one where a line above the item's name tells the owner. They are
 * in the pixels of the description's own area.
 */
export function hoveredPoints(place: Readonly<Place>): [[x: number, y: number], [x: number, y: number]] {
  if (!Array.isArray(place) || place.length !== 4) throw new TypeError(`hoveredPoints takes the place of a description, which is a list of four numbers, and not ${Array.isArray(place) ? "another list" : kindOf(place)}`);
  const [x, y] = place.map((number) => aNumber(number, "each number of the place that hoveredPoints takes"));
  const [across, down] = [x + 3 - 9, y + 2 - 38];
  return [[across, down], [across, down - 24]];
}
