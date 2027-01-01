// What is known between two times at which comparing began anew.
import { adds, type Part, type Placed } from "./places.js";
import { type Gone, partOf, stillLies, Told } from "./told.js";

/** One item in one look at a part. */
export interface Look {
  /** When the oldest of its places was read; for one that is not in the tab, when the oldest empty place was read. */
  readonly at: number;
  readonly count: number;
  /** How many things had no name in that look. */
  readonly unnamed: number;
}
const NO_LOOK: Look = { at: 0, count: 0, unnamed: 0 };
/** As when none of it was there at this time. */
export const noneAt = (at: number): Look => ({ ...NO_LOOK, at });

/** What each item is compared with, and how it was in the newest look. */
export class Compared {
  readonly first: Map<string, Look>;
  readonly newest: Map<string, Look>;

  constructor(from?: Compared) {
    [this.first, this.newest] = [new Map(from?.first), new Map(from?.newest)];
  }

  firstOf(name: string): Look {
    return this.first.get(name) ?? NO_LOOK;
  }

  /** Changes by how many the first look had of an item. Nothing for one that has no first look. */
  addToFirst(name: string, count: number): void {
    const look = this.first.get(name);
    if (look) this.first.set(name, { ...look, count: look.count + count });
  }

  /** How the bag changed between the first look and the newest one. Null for an item that it never had. */
  difference(name: string): number | null {
    const newest = this.newest.get(name);
    if (!newest) return null;
    const first = this.firstOf(name);
    return first.count !== 0 || newest.count !== 0 ? newest.count - first.count : null;
  }
}

/** What one part of the tab showed since comparing began in it. */
export class Sight {
  /** What lay on the ground at the first look and is not back yet. */
  readonly lying = new Map<string, number>();
  /** When the oldest empty place of the first look was read: from then on a thing that was not there is new. */
  start = 0;
  /** The first look, once it has settled. */
  firstAt = 0;
  /** The newest look. */
  at = 0;
  /** Which time that the tab came into sight, for the newest look. */
  opening = 0;
  /** It took what lies under a resting hand as it was. */
  besideTheHand = false;
  /** Items of which more may lie under that hand. */
  readonly unsure = new Set<string>();
  /** For a tab that is whole only since its top and end were laid together: its parts as they were by then. */
  before: readonly Compared[] = [];
  /** The first look is no longer replaced by newer ones. */
  settled = false;
  /** Something came or went while it settled. */
  changed = false;
  places: readonly Placed[] = [];
  readonly looks = new Compared();
  /** The places whose thing has no name now, with the name that it had there. */
  lost: ReadonlyMap<number, string> = new Map();
  /** Items of which some were seen to go, or whose rise is not wholly a gain. */
  readonly fell = new Set<string>();

  /** @param visit which time that a part came into sight, for the first look */
  constructor(readonly began: number, readonly visit: number) {}
}

/** The looks and the messages between two times at which comparing began anew. */
export class Stretch {
  /** In the order in which the parts were first seen. */
  readonly sights = new Map<Part, Sight>();
  readonly messages = new Map<string, Told>();
  /** What went in the last looks, with the time of the look. */
  readonly noted = new Map<string, Gone[]>();
  /** What was picked up again of that which had gone in the stretches before. */
  readonly returned = new Map<string, number>();

  /** @param gone what still lies on the ground */
  constructor(readonly gone = new Map<string, readonly Gone[]>()) {}

  add(name: string, time: number, count: number, again: number): void {
    let messages = this.messages.get(name);
    if (!messages) this.messages.set(name, messages = new Told());
    messages.add(time, count, again);
  }

  told(name: string, after: number, until: number): number {
    return this.#between(name, after, until)[0];
  }

  /** Without those that had only been picked up again. */
  toldNew(name: string, after: number, until: number): number {
    const [told, back] = this.#between(name, after, until);
    return told - back;
  }

  /** How many of those told after this time had been seen to go before, and so are no gain. */
  back(name: string, after: number): number {
    return this.#between(name, after, Infinity)[1];
  }

  #between(name: string, after: number, until: number): readonly [number, number] {
    return this.messages.get(name)?.between(after, until) ?? [0, 0];
  }

  bringForward(name: string, to: number, until: number, most: number): number {
    return this.messages.get(name)?.bringForward(to, until, most) ?? 0;
  }

  /** Some were seen to go. Their message can have come before that was certain. */
  went(name: string, gone: Gone, now: number): void {
    this.noted.set(name, [...(this.noted.get(name) ?? []).filter((one) => stillLies(one, now)), { ...gone, at: now }]);
    const left = this.messages.get(name)?.payBack(gone, now) ?? gone.count;
    if (left !== 0) this.gone.set(name, [...(this.gone.get(name) ?? []).filter((one) => stillLies(one, now)), { ...gone, count: left }]);
  }

  /** How many of a message's things had been seen to go before. */
  payBack(name: string, time: number, count: number): number {
    let found = 0;
    const waiting: Gone[] = [];
    for (const gone of this.gone.get(name) ?? []) {
      const lies = stillLies(gone, time), back = gone.at < time && lies ? partOf(gone, count - found) : 0;
      found += back;
      if (gone.earlier) adds(this.returned, name, back);
      if (lies && back < gone.count && !(back !== 0 && gone.stack)) waiting.push({ ...gone, count: gone.count - back });
    }
    if (waiting.length > 0) this.gone.set(name, waiting);
    else this.gone.delete(name);
    return found;
  }
}
