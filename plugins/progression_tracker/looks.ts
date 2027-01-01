// Gives what the game's pictures show of the inventory to the counting rule (bag/), each picture once. After rust/tracker/src/looks.rs (there until commit 04d1a1ab4).
import type { LeafPeek, State } from "@leafpeek/plugin-kit";
import { Bag, type Part, type Place } from "./bag/index.js";
import { END, SLOTS, TOP } from "./bag/places.js";

type Slot = NonNullable<State["values"]["inventory"]>["value"]["slots"][number];

/** The places of an NPC's shop and a player's, as in the state. */
const SHOPS = ["shop", "player_shop"];
/** Seconds after a shop was last seen in which it still counts as open. While the mouse covers the coin by which a shop is found, it looks closed, and what is sold or bought then would count as used or gained. */
const STILL_OPEN = 5;
/** Seconds after which a single thing that nobody can tell is covered or not is taken to be in plain view. */
const ALONE = 2;

/** The inventory's tabs in which drops are counted, as the inventory's value names them. */
export const TABS: readonly string[] = ["equip", "use", "etc"];

/** The counting rule for each of `TABS`, in their order. */
export type Bags = readonly Bag[];
export const newBags = (): Bags => TABS.map((tab) => new Bag(tab, 0));
export const bagOf = (bags: Bags, tab: string): Bag | undefined => bags.find((bag) => bag.tab === tab);

/** Of a tab's parts: all of it at once, its top and its end. They say how much of it was seen. */
export type Ends = readonly [whole: boolean, top: boolean, end: boolean];

/** Which of them were seen of this tab after a time, since comparing began. */
export function ends(bag: Bag, since: number): Ends {
  const looked = bag.looked(), was = (part: Part): boolean => looked.some(([one, at]) => one === part && at > since);
  return [was("whole"), was(TOP), was(END)];
}

/** What was seen of a tab since comparing began. */
export type Seen = "nothing" | "a part" | "not its end" | "all";
export function seen(bag: Bag): Seen {
  const [whole, top, end] = ends(bag, -Infinity);
  if (whole || (top && end)) return "all";
  if (top) return "not its end";
  return bag.looked().length > 0 ? "a part" : "nothing";
}

/** A single thing in a tab's part that may be covered, and since when. */
interface Unsure {
  readonly tab: string;
  readonly part: Part | null;
  readonly place: number;
  readonly since: number;
}

export class Looks {
  /** When the last picture that was given on was looked at. */
  #taken = -Infinity;
  #shopSeen = -Infinity;
  #unsure: Unsure | null = null;
  readonly #lookedAt: LeafPeek["helpers"]["lookedAt"];

  constructor(lookedAt: LeafPeek["helpers"]["lookedAt"]) {
    this.#lookedAt = lookedAt;
  }

  shopOpen(now: number): boolean {
    return now - this.#shopSeen <= STILL_OPEN;
  }

  /** Called before each drawing. `counts`: whether the session runs. While it does not, only a shop is noticed. */
  see(bags: Bags, state: State, counts: boolean): void {
    // A player's shop is known by its place alone. What stands in it the plugin never gets
    if (SHOPS.some((shop) => Object.hasOwn(state.areas, shop))) this.#shopSeen = state.time;
    if (!counts) return;
    if (this.shopOpen(state.time)) {
      for (const bag of bags) bag.forget(false);
      return;
    }
    const { inventory, inventory_part: part } = state.values, looked = this.#lookedAt(state, "inventory");
    if (!inventory?.visible || looked === null) {
      close(bags, null);
      return;
    }
    if (!part || looked <= this.#taken) return;
    this.#taken = looked;
    const { tab, slots } = inventory.value;
    if (tab === null) return; // the game is changing it, or it is covered
    close(bags, tab);
    const bag = bagOf(bags, tab);
    if (!bag) return;
    const here = part.visible && part.read_at >= inventory.read_at ? part.value : null;
    bag.look(looked, here, this.#places(tab, here, slots, looked));
  }

  #places(tab: string, part: Part | null, slots: readonly Slot[], now: number): (Place | null)[] {
    const places = slots.map((slot) => placeOf(tab, slot)), unread = places.flatMap((place, at) => (place === null ? [at] : []));
    // Some items reach over their slot's frame, and look like one that something covers. It would keep the tab from ever being whole
    const [place] = unread, slot = unread.length === 1 ? slots[place!] : undefined;
    if (place === undefined || !slot || slot.name || typeof slot.covered === "boolean") this.#unsure = null;
    else if (this.#unsure?.tab !== tab || this.#unsure.part !== part || this.#unsure.place !== place) this.#unsure = { tab, part, place, since: now };
    else if (now - this.#unsure.since >= ALONE) places[place] = "unnamed";
    return places.length === SLOTS ? places : Array<null>(SLOTS).fill(null);
  }
}

/** Every tab but this one is out of sight. */
function close(bags: Bags, but: string | null): void {
  for (const bag of bags) if (bag.tab !== but) bag.closed();
}

/** What a slot holds, or null when it was not read. */
function placeOf(tab: string, { empty, name, count, covered }: Slot): Place | null {
  if (empty) return "empty";
  if (name) {
    // A piece of equipment has no number. Elsewhere one that is not read is covered
    const its = tab === "equip" ? 1 : count;
    return its === null ? null : { name, count: its };
  }
  return covered === false ? "unnamed" : null;
}
