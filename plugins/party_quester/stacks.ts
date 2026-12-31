// Which places of the inventory's Etc tab hold a party quest's items, how many lie there, and when that is no longer sure (docs/bundled-plugins.md, "Party Quester").
//
// Other items look exactly like these, so a place counts only once the mouse was on it and the game's description named it. From then on its picture says that it can still be that item, and its number is read on.
// **What cannot be told apart from a change of places ends this,** and the player is asked to point again: a wrong number is worse than none.
//
// Every look at the tab that says which part of it is in sight goes through `Etc.#look`. **A new number counts only from a look in which every place that can be the item reads and the mouse hides no slot;** until then
// the one from before stays. A place that did not read in some looks can have changed at any time in between. So a change is kept as the two looks between which it happened, the first number of a place too, and two
// changes can have happened at once when those times overlap.
import type { Inventory, ItemsTable, Slot, Values } from "@leafpeek/plugin-kit";

export const TAB = "etc";
/** How many slots a tab shows when all of it is in sight. */
const SLOTS = 30;

/** The names that an item can have, sorted. No name at all: an empty slot. The empty name alone: an item in plain view that LeafPeek does not know, and so none of the quest's whose picture it knows. */
type Kinds = readonly string[];

/** Which part of the tab is in sight: "whole", or the row where it begins. */
type Part = Values["inventory_part"];

/** What a state says of the inventory while its window is open. */
export interface Open {
  /** null while the game changes the tab, or where it is covered. */
  tab: Inventory["tab"];
  slots: readonly Slot[];
  readAt: number;
  /** When it was last read in a new picture. */
  lookedAt: number;
  /** Which part of the tab is in sight, where that was read in the same picture. */
  part: Part | null;
  /** Whether a description of an item is open. */
  described: boolean;
}

/** How many of an item the player holds. */
export interface Held {
  count: number;
  /** When it was read or typed; of several places, the one read longest ago. */
  readAt: number;
  typed: boolean;
  /** Another place looks the same and was not pointed at, so it can be more. */
  atLeast: boolean;
}

/** The two looks between which something happened. */
type Between = readonly [after: number, until: number];
const NEVER: Between = [-Infinity, -Infinity];
const together = (one: Between, other: Between): boolean => one[0] < other[1] && other[0] < one[1];

interface Place {
  kinds: Kinds;
  /** The last that read there, whether or not it counts. */
  number: number | null;
  /** The last look in which its item read. */
  seen: number;
  /** The last look in which its number read. */
  counted: number;
  /** Between which looks it last showed another item or number than before, or anything at all for the first time. */
  changed: Between;
  /** The same for another item alone. */
  moved: Between;
  /** The item's own name, once the mouse was on it. */
  name: string | null;
  /** The number that counts, from a look since the mouse named the item. */
  count: number | null;
  /** When that one was read. */
  readAt: number;
  /** It was named before the tab came into sight again, and not every place has read since. */
  fromBefore: boolean;
  /** It read in the last look before the window was closed: what changes while it is closed is no moving about. */
  settled: boolean;
}

/** One slot in a look. */
interface Seen {
  name: string | null;
  number: number | null;
  covered: boolean | null;
  /** null where something covers it. */
  kinds: Kinds | null;
}

/** By the number of the slot. */
type Places = Map<number, Place>;
/** The slots that read, with what their items can be and their numbers. */
type Shown = ReadonlyMap<number, Seen & { kinds: Kinds }>;

/** A look with the mouse on an item while the scroll bar did not read, so that nobody knows which part of the tab it is in. */
interface Pointed {
  names: ReadonlyMap<number, string>;
  slots: Shown;
  taken: number;
}

interface Item {
  name: string;
  /** The part of the tab in which its places count. */
  part: Part | null;
  /** Its place was known, and is no longer. */
  lost: boolean;
  /** When the whole tab was last seen without it. */
  noneAt: number | null;
  typed: Held | null;
}

const same = (one: Kinds, other: Kinds): boolean => one.length === other.length && one.every((name, at) => name === other[at]);
const shownOf = (slots: readonly Seen[]): Shown => new Map(slots.flatMap((slot, n) => (slot.kinds === null ? [] : [[n, { ...slot, kinds: slot.kinds }] as const])));
const canBe = (place: Place, name: string): boolean => place.kinds.includes(name) && place.name !== name;

/** Whether both can have changed at the same time, as when two items change places, and one of the changes came into sight in this look. */
const swapped = (one: Place, other: Place, now: number): boolean => (one.changed[1] === now || other.changed[1] === now) && together(one.changed, other.changed);

/** Nobody knows any more which place holds this item, nor which of those that look like it hold the others. */
function unname(name: string, places: Places): void {
  for (const place of places.values()) if (place.kinds.includes(name)) place.name = null;
}

/** What can be the item ends that there is none of it. */
function endOfNone(item: Item, slots: readonly Seen[]): void {
  if (slots.some(({ name, kinds }) => (name === null || name === item.name) && kinds?.includes(item.name))) item.noneAt = null;
}

/** Follows the Etc tab, state by state. */
export class Etc {
  readonly #table: ItemsTable;
  readonly #names: readonly string[];
  #now = 0;
  #items: Item[] = [];
  #parts = new Map<Part, Places>();
  /** The one in sight in the last look that said it. */
  #part: Part | null = null;
  /** Whether the tab was out of sight since. */
  #away = false;
  /** When the last look was taken, and its newest reading. */
  #taken = -Infinity;
  #readAt = -Infinity;
  #pointed: Pointed | null = null;
  /** The look in which the part in sight came into sight, or an earlier one that waits in `#pointed`. */
  #since = -Infinity;
  /** Its slots that have not read since. */
  #unread = new Set<number>();

  /** `table`: the game's items. `names`: those of the quests. */
  constructor(table: ItemsTable, names: readonly string[]) {
    [this.#table, this.#names] = [table, names];
    this.forget();
  }

  /** Everything ends: what was pointed at, read and typed. */
  forget(): void {
    this.#items = this.#names.map((name) => ({ name, part: null, lost: false, noneAt: null, typed: null }));
    this.#parts = new Map();
    [this.#part, this.#away, this.#pointed] = [null, false, null];
    this.#taken = this.#readAt = this.#since = -Infinity;
    this.#unread = new Set();
  }

  /** The names of the items of the tab that look like this one, its own among them. */
  alike(name: string): Kinds {
    const found = this.#table.lookAlikes(name, TAB);
    return found.length > 0 ? found : [name];
  }

  // What the game shows

  /** Called with every state; null while the inventory is not in sight. */
  see(now: number, open: Open | null): void {
    this.#now = now;
    if (open?.tab === null) return; // the game is changing it, or it is covered
    if (open?.tab !== TAB) return this.#leave();
    if (open.lookedAt <= this.#taken) {
      // The same picture once more: what it showed still stands there
      for (const place of this.#inSight()) if (place.readAt === this.#readAt) place.readAt = open.readAt;
      for (const item of this.#items) if (item.noneAt === this.#readAt) item.noneAt = open.readAt;
      this.#readAt = open.readAt;
      return;
    }
    [this.#taken, this.#readAt] = [open.lookedAt, open.readAt];
    const slots = open.slots.map((slot): Seen => ({ name: slot.name || null, number: slot.count, covered: slot.covered, kinds: this.#kinds(slot) }));
    if (open.part === null) this.#withoutBar(slots);
    else this.#look(open.part, slots, open.described);
  }

  /** The places of the part in sight. */
  #inSight(): Iterable<Place> {
    return (this.#part === null ? undefined : this.#parts.get(this.#part))?.values() ?? [];
  }

  #leave(): void {
    if (!this.#away) for (const place of this.#inSight()) place.settled = place.seen === this.#taken;
    [this.#away, this.#pointed] = [true, null];
  }

  /** Only what the mouse is on is kept, until a look says which part of the tab it is in. */
  #withoutBar(slots: readonly Seen[]): void {
    this.#openedElsewhere(null);
    for (const item of this.#items) endOfNone(item, slots);
    const names = this.#underMouse(slots);
    if (names.size > 0) this.#pointed = { names, slots: shownOf(slots), taken: this.#taken };
    else if (this.#pointed && !this.#fits(this.#pointed, shownOf(slots))) this.#pointed = null;
  }

  #look(part: Part, slots: readonly Seen[], described: boolean): void {
    const [cameBack, now] = [this.#away || this.#part !== part, this.#taken];
    [this.#part, this.#away] = [part, false];
    this.#openedElsewhere(part);
    const places: Places = this.#parts.get(part) ?? new Map();
    this.#parts.set(part, places);
    if (cameBack) {
      this.#since = this.#pointed?.taken ?? now;
      this.#unread = new Set(slots.keys());
      for (const place of places.values()) place.fromBefore = place.name !== null;
    }
    // By each name of the quests: the slots that could be this item before this look
    const couldBe = new Map(this.#names.map((name) => [name, new Set([...places].filter(([, place]) => canBe(place, name)).map(([n]) => n))]));
    for (const [n, slot] of slots.entries()) this.#note(places, n, slot, now);
    const all = [...places.values()];
    // Two at once: the tab was sorted
    if (all.some((one) => one.moved[1] === now && all.some((other) => other !== one && together(one.moved, other.moved)))) for (const place of all) place.name = null;
    for (const [name, before] of couldBe) {
      if (all.some((place) => place.name === name && place.fromBefore) && [...places].some(([n, place]) => before.has(n) || canBe(place, name))) unname(name, places);
    }
    const read = shownOf(slots);
    for (const n of read.keys()) this.#unread.delete(n);
    if (this.#unread.size === 0) for (const place of all) place.fromBefore = false;
    this.#name(part, places, slots, read);
    // Whether the mouse hides a slot, with its hand or a description. One that does not read though nothing hides it is not waited for
    const hidden = slots.some((slot, n) => !read.has(n) && (described || slot.covered === true));
    for (const [name, before] of couldBe) {
      const can = [...places].filter(([n, place]) => before.has(n) || place.kinds.includes(name)).map(([, place]) => place);
      const held = can.filter((place) => place.name === name);
      if (held.some((one) => can.some((other) => other !== one && swapped(one, other, now)))) {
        unname(name, places);
        continue;
      }
      const sure = !hidden && can.every((place) => place.counted === now);
      for (const place of held) if (place.counted === now && (sure || place.number === place.count)) [place.count, place.readAt] = [place.number, this.#readAt];
    }
    for (const item of this.#items) {
      if (item.part === part && !all.some((place) => place.name === item.name)) [item.part, item.lost] = [null, true];
      endOfNone(item, slots);
      if (part === "whole" && this.#without(item.name, slots)) [item.noneAt, item.lost] = [this.#readAt, false];
    }
  }

  /** The window is open and this part is in sight, or an unknown one: the items of the others can be moved about from now on, unseen. */
  #openedElsewhere(part: Part | null): void {
    for (const [other, places] of this.#parts) if (other !== part) for (const place of places.values()) place.settled = false;
  }

  #note(places: Places, n: number, { kinds, number }: Seen, now: number): void {
    const place = places.get(n);
    if (kinds === null) {
      if (place) place.settled = false; // the window is open again, so it can be moved about unseen
      return;
    }
    if (!place) {
      places.set(n, { kinds, number, seen: now, counted: now, changed: [this.#since, now], moved: NEVER, name: null, count: null, readAt: -Infinity, fromBefore: false, settled: false });
      return;
    }
    if (!same(kinds, place.kinds)) {
      if (!place.settled) place.changed = place.moved = [place.seen, now];
      [place.kinds, place.name, place.number, place.counted] = [kinds, null, number, now];
    } else if (number !== null) {
      if (number !== place.number && !place.settled) place.changed = [place.counted, now];
      [place.number, place.counted] = [number, now];
    }
    [place.seen, place.settled] = [now, false];
  }

  /** What the mouse is on now, or was on when the scroll bar did not read, if nothing has changed since. */
  #name(part: Part, places: Places, slots: readonly Seen[], shown: Shown): void {
    const named = this.#underMouse(slots);
    const pointed = this.#pointed;
    if (pointed) {
      const fits = this.#fits(pointed, shown);
      const isSeen = [...pointed.names.keys()].every((n) => shown.has(n));
      if (!fits || isSeen) this.#pointed = null;
      if (fits && isSeen) for (const [n, name] of pointed.names) if (!named.has(n)) named.set(n, name);
    }
    for (const [n, name] of named) {
      const place = places.get(n);
      if (place) {
        if (place.name !== name) [place.name, place.count] = [name, null];
        place.fromBefore = false;
      }
      const item = this.#item(name);
      if (!item) continue;
      if (item.part !== part) for (const old of this.#itsPart(item)) if (old.name === name) old.name = null;
      [item.part, item.lost, item.noneAt] = [part, false, null];
    }
  }

  /** The slots that have the name of a quest's item, or of one that looks like it. Only the mouse on it gives such an item its name. */
  #underMouse(slots: readonly Seen[]): Map<number, string> {
    const found = new Map<number, string>();
    for (const [n, { name }] of slots.entries()) {
      if (name === null) continue;
      const alike = this.alike(name);
      if (this.#names.some((its) => alike.includes(its))) found.set(n, name);
    }
    return found;
  }

  /** The names that the item in this slot can have; null where something covers it. */
  #kinds(slot: Slot): Kinds | null {
    if (slot.empty) return [];
    if (slot.name) return this.alike(slot.name);
    if (slot.could_be.length > 0) return [...new Set(slot.could_be)].sort();
    return slot.covered === false ? [""] : null;
  }

  /** Whether each slot that reads in both looks shows the same item, and the same number where it can be one that was pointed at. */
  #fits(pointed: Pointed, shown: Shown): boolean {
    const its = new Set([...pointed.names.values()].flatMap((name) => this.alike(name)));
    return [...pointed.slots].every(([n, before]) => {
      const after = shown.get(n);
      if (!after) return true;
      return same(before.kinds, after.kinds) && (!after.kinds.some((name) => its.has(name)) || before.number === null || after.number === null || before.number === after.number);
    });
  }

  /** Whether each slot of the tab reads, and none can be this item. An item whose picture LeafPeek does not know cannot be ruled out. */
  #without(name: string, slots: readonly Seen[]): boolean {
    const isAnother = ({ name: its, kinds }: Seen): boolean => kinds !== null && !kinds.includes("") && (!kinds.includes(name) || (its !== null && its !== name));
    return slots.length >= SLOTS && this.#table.pictureKnown(name) && slots.every(isAnother);
  }

  // What the player says

  type(name: string, count: number): void {
    const item = this.#item(name);
    if (item) [item.typed, item.lost] = [{ count, readAt: this.#now, typed: true, atLeast: false }, false];
  }

  // What is known

  /** The newest of what was read and what was typed. A typed number that is older than one that was read is forgotten here, so that it never comes back. */
  number(name: string): Held | null {
    const item = this.#item(name);
    if (!item) return null;
    const read = this.#counted(name) ?? (item.noneAt === null ? null : { count: 0, readAt: item.noneAt, typed: false, atLeast: false });
    if (item.typed && (read === null || read.readAt <= item.typed.readAt)) return item.typed;
    item.typed = null;
    return read;
  }

  /** What was read in its places, or null while one of them has no number that counts. */
  #counted(name: string): Held | null {
    const places = this.#places(name);
    const counts = places.flatMap(({ count }) => count ?? []);
    if (places.length === 0 || counts.length < places.length) return null;
    return { count: counts.reduce((all, one) => all + one, 0), readAt: Math.min(...places.map(({ readAt }) => readAt)), typed: false, atLeast: this.#looksTheSame(name) };
  }

  /** Whether a place is known to hold it, also while its number does not read. */
  pointedAt(name: string): boolean {
    return this.#places(name).length > 0;
  }

  lost(name: string): boolean {
    return this.#item(name)?.lost === true;
  }

  /** Whether another place can be this item too, beside those that are known to be, and was not pointed at. */
  #looksTheSame(name: string): boolean {
    return this.#itsPart(this.#item(name)).some((place) => place.name === null && place.kinds.includes(name));
  }

  #item(name: string): Item | undefined {
    return this.#items.find((item) => item.name === name);
  }

  /** Every place of the part of the tab in which this item counts. */
  #itsPart(item: Item | undefined): Place[] {
    return item === undefined || item.part === null ? [] : [...(this.#parts.get(item.part)?.values() ?? [])];
  }

  #places(name: string): Place[] {
    return this.#itsPart(this.#item(name)).filter((place) => place.name === name);
  }
}
