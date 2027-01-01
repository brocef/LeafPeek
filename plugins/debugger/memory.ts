// What the Debugger remembers of the lists that it drew, so that a place which the mouse covers now can be drawn as it was read before.
import type { HeldList, Helpers, ListPlace, PlayerShopRow, RememberedRow, ShopItem, ShownPlace, Slot, State } from "@leafpeek/plugin-kit";
import { field } from "./words.js";

/** What stands at a place of the inventory or of an NPC's shop. */
export type Entry = Slot | ShopItem;
export type Kept = ShownPlace<Entry, Entry["place"]>;
type ListName = "inventory" | "shop.stock" | "shop.own";

/** A list as it reads now. */
export interface Picture {
  /** What says where the list is: first its tab, then what says as well that the list is another one or has changed. null for what does not read. */
  key: unknown[];
  places: ListPlace<Entry, Entry["place"]>[];
  /** Which places are certainly in plain view. */
  inView: boolean[];
  readAt: number;
  /** By how many places the list can scroll; without it by any number. */
  shifts?: number[];
}

const isEmpty = (entry: Entry): boolean => "empty" in entry && entry.empty === true;
const alike = (one: unknown, other: unknown): boolean => one === other || (typeof one === "object" && JSON.stringify(one) === JSON.stringify(other));
/** All of an entry but where it stands. */
const fieldsOf = (entry: Entry): [string, unknown][] => Object.entries(entry).filter(([name]) => name !== "place");

/** Whether two entries are the same where both are known: a count that the pointer hides is no difference. */
function same(one: Entry, other: Entry): boolean {
  const [fields, then] = [fieldsOf(one), new Map(fieldsOf(other))];
  return fields.length === then.size && fields.every(([name, value]) => then.has(name) && (value === null || then.get(name) === null || alike(value, then.get(name))));
}

/** The entry with what it lacks now taken from the one remembered, or null where nothing is added. */
function complete(now: Entry, then: Entry): Entry | null {
  const before = new Map(fieldsOf(then));
  const more = fieldsOf(now).filter(([name, value]) => value === null && (before.get(name) ?? null) !== null).map(([name]) => [name, before.get(name)]);
  return more.length > 0 ? { ...now, ...Object.fromEntries(more) } : null;
}

export class Remembered {
  readonly #helpers: Helpers;
  readonly #isItem: (name: string) => boolean;
  #lists = new Map<ListName, HeldList<Entry, Entry["place"]>>();
  /** It knows that the bar of a player's shop turns whole pages, and by itself when the shop is closed. */
  shop: InstanceType<Helpers["RememberedShop"]>;
  /** Numbers the rows of a player's shop by their true place in it. */
  slots: InstanceType<Helpers["ShopSlots"]>;

  /** `isItem`: whether an item has this name. A row of a player's shop is forgotten once the mouse shows that another item stands there. */
  constructor(helpers: Helpers, isItem: (name: string) => boolean) {
    this.#helpers = helpers;
    this.#isItem = isItem;
    this.shop = new helpers.RememberedShop({ isItem });
    this.slots = new helpers.ShopSlots();
  }

  /** Another one that knows the same, to draw a picture with that nothing may be remembered of. */
  copy(): Remembered {
    const other = new Remembered(this.#helpers, this.#isItem);
    other.#lists = new Map(this.#lists); // a list is put in the place of the one before, and never changed
    other.shop = this.shop.copy();
    other.slots = this.slots.copy();
    return other;
  }

  /** Takes every state, also those without a shop. */
  follow(state: State): void {
    this.shop.follow(state);
    this.slots.follow(state);
  }

  /**
   * The places of a list as they can be shown. The rule is that of the kit's `covered.remember`, with four of the Debugger's own, since these lists have no title and change under the cover:
   *
   * - while the tab does not read, or no item does, nothing old is drawn: the memory waits, unless the picture speaks against it;
   * - what else is in the key counts from when each was last read: one that is covered now and then reads otherwise is a change;
   * - empty places that agree do not say that the list stood still;
   * - a place in plain view that does not read never shows what was there, which is forgotten.
   */
  keep(name: ListName, { key, places, inView, readAt, shifts }: Picture): Kept[] {
    const { covered } = this.#helpers;
    let memory = this.#lists.get(name) ?? null;
    this.#lists.delete(name);
    if (memory) {
      const then = memory.key;
      const isAnother = key.some((now, at) => now !== null && (then[at] ?? null) !== null && !alike(now, then[at]));
      if (isAnother || memory.places.length !== places.length || !covered.pairs(memory.places, places).every(([now, before]) => same(now, before))) memory = null;
    }
    const noTab = key[0] === null;
    if (memory) key = key.map((now, at) => now ?? memory?.key[at] ?? null);
    const isHidden = (at: number): boolean => inView[at] === true && places[at]?.entry === null;
    let kept: Kept[];
    if (noTab || (memory && !places.some(({ entry }) => entry !== null && !isEmpty(entry)))) {
      kept = places.map(({ entry, place }) => ({ entry, place, readAt, remembered: false }));
      if (!memory) return kept;
      memory = { ...memory, key };
    } else {
      if (memory && covered.pairs(memory.places, places).every(([now]) => isEmpty(now))) memory = null;
      const taken = covered.remember(memory, key, places, readAt, { same, complete, shifts: shifts ?? null });
      memory = taken.memory;
      kept = taken.places.map((one, at) => (isHidden(at) ? { ...one, entry: null, readAt, remembered: false } : one));
    }
    this.#lists.set(name, { key: memory.key, places: memory.places.map((one, at) => (isHidden(at) ? { ...one, entry: null } : one)) });
    return kept;
  }

  /** Called for a value whenever it is not drawn, so that no other shop or inventory takes what was in this one. */
  forget(value: string): void {
    for (const name of [...this.#lists.keys()]) if (name.split(".")[0] === value) this.#lists.delete(name);
  }
}

/** A row of a player's shop as it is read, where nothing of it is remembered. */
export const asRead = (entry: PlayerShopRow | null): RememberedRow => ({ entry, readAt: null, coveredSince: null, left: false, byBar: false, remembered: false });

/** Whether an entry of the inventory was read: it is empty, or has a name. */
export const slotReads = (slot: Entry): boolean => Boolean(field(slot as Slot, "empty")) || Boolean(field(slot, "name"));
