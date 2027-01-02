// Which price is one for a shop's place, and not for the item. After rust/market/src/spot_price.rs.
//
// Players sell the place of their shop by one cheap thing at a very high price: once it is bought, the shop closes, and the buyer can open one there. The price for one says it, beside what an NPC shop pays for the item. In
// the records of 30 December 2026 the spots stood at 5,000 times that and more, and every other price at less than 900 times. Nothing else is asked: how many there are is not known of a sold row, other shops can be
// wrong too, and players who sell the item itself write round prices as well (docs/design.md, "Spot prices").
import type { ItemRecord, ItemsTable } from "@leafpeek/plugin-kit";
import { isWholeStack } from "./stacks.js";

/** What such a row says in place of a percent. It is a guess. */
export const SPOT = "spot?";

/** Below this no price is one for a spot. It protects things for which an NPC pays next to nothing. */
const LEAST = 100_000;
/** So many times what an NPC pays. */
const TIMES = 1000;
/** An NPC pays 1 meso for every scroll and for many things of quests, whatever they are worth. */
const SAYS_NOTHING = 1;

const isCheap = ({ category, ids }: ItemRecord): boolean => (category === "Etc" || category === "Use") && !ids.some(isWholeStack);

/** From which price for one an item's price is one for a spot. Made once for all records of a name, since it looks the name up. */
export class SpotPrices {
  /** Of equipment that needs a hover: its price depends on the piece, so none is ever one for a spot. */
  static readonly NONE = new SpotPrices(null);

  /** @param from null for an item of which it cannot be told: equipment and scrolls, throwing stars, what has no NPC price, and a name that the table lacks */
  private constructor(readonly from: number | null) {}

  static of(name: string, items: Pick<ItemsTable, "allNamed" | "npcPrice">): SpotPrices {
    const paid = items.npcPrice(name);
    return paid !== null && paid > SAYS_NOTHING && items.allNamed(name).every(isCheap) ? new SpotPrices(Math.max(paid * TIMES, LEAST)) : SpotPrices.NONE;
  }

  /** Whether this price for one is for a spot. An endless one, which only a damaged record has, says nothing. */
  has(each: number): boolean { return this.from !== null && each >= this.from && Number.isFinite(each); }
}
