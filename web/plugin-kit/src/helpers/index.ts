// What `leafpeek.helpers` holds. docs/plugins.md, "The kit's helpers", has an example of each.
import { lookedAt } from "./common.js";
import { covered } from "./covered.js";
import { compareLetters, sameName } from "./names.js";
import { Presence } from "./presence.js";
import { RateTracker } from "./rates.js";
import { RememberedShop } from "./remembered-shop.js";
import { ShopSlots, slotOf } from "./shop-slots.js";
import { SHOP_WINDOW, hoveredPoints } from "./shop-window.js";
import { Stretches } from "./stretches.js";
import { whereaboutsInWords } from "./whereabouts.js";

/** Answers to questions that many plugins have. Those with a capital letter are made with `new`, once, and remember what you give them. */
export interface Helpers {
  /** How much an hour brings, of EXP or of anything else. */
  readonly RateTracker: typeof RateTracker;
  /** Time that does not count, such as a pause. */
  readonly Stretches: typeof Stretches;
  /** Whether the player is there. */
  readonly Presence: typeof Presence;
  /** The true place of each row in a player's shop, also on its second page. */
  readonly ShopSlots: typeof ShopSlots;
  /** The same for one row that you kept. */
  readonly slotOf: typeof slotOf;
  /** The rows of a player's shop with those that the mouse covers now. */
  readonly RememberedShop: typeof RememberedShop;
  /** The same for any other list, such as the inventory. */
  readonly covered: typeof covered;
  /** Where the rows lie in the window of a player's shop. */
  readonly shopWindow: typeof SHOP_WINDOW;
  /** Where the mouse can be while a description shows. */
  readonly hoveredPoints: typeof hoveredPoints;
  /** When a value was last read in a new look at the game. */
  readonly lookedAt: typeof lookedAt;
  /** The event `whereabouts_changed` in words. */
  readonly whereaboutsInWords: typeof whereaboutsInWords;
  /** Whether two names of players are the same. */
  readonly sameName: typeof sameName;
  /** Whether a seller's name can be the one of which only some letters were read. */
  readonly compareLetters: typeof compareLetters;
}

export const HELPERS: Helpers = Object.freeze({
  RateTracker,
  Stretches,
  Presence,
  ShopSlots,
  slotOf,
  RememberedShop,
  covered,
  shopWindow: SHOP_WINDOW,
  hoveredPoints,
  lookedAt,
  whereaboutsInWords,
  sameName,
  compareLetters,
});
