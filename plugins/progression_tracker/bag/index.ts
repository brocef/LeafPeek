// Counts what came into one tab of the inventory and what went: the game's messages, corrected by what the player shows of the tab.
//
// It knows no clock, no panel and no file. Times are the pictures' own, on the clock of the events.
//
// - `places.ts`: what a place holds, and the numbers by which looks are judged.
// - `told.ts`: the messages of one name, and what was seen to go.
// - `stretch.ts`: the looks and messages between two times at which comparing began anew.
// - `look.ts`: how the pictures become a look, and how the halves of a larger tab are joined.
// - `compare.ts`: how a look is compared with those before it.
// - `counts.ts`: what the looks and the messages say together.
import { begins, checked, correction, count, fromTheStart, toldOf } from "./counts.js";
import { look } from "./look.js";
import { adds, type Counts, inOrder, LATE, MESSAGE, type Part, type Place, type Placed, SLOTS, sum } from "./places.js";
import { Stretch } from "./stretch.js";
import { asMany, type Gone } from "./told.js";

export type { Part, Place, Thing } from "./places.js";

/** The bag rose by `count` more than was told: the messages of these gains may still come. */
interface Rise {
  /** To which it belongs. */
  readonly stretch: Stretch;
  readonly name: string;
  readonly seen: number;
  /** The time of the item's look, which can be older than `seen`. */
  at: number;
  count: number;
  /** The parts of the tab that took it for no gain, until its message comes. */
  readonly unsure: Part[];
}

/** Several of a thing that left a stack from one picture to the next. */
interface Left {
  readonly part: Part;
  readonly place: number;
  readonly name: string;
  gone: Gone;
}

const nothing = (): null[] => Array<null>(SLOTS).fill(null);

/** One tab. The other files here work on its fields, and everybody else uses its functions alone, besides `start`, `ending`, `changes` and `unnamed`. */
export class Bag {
  /** After End, when the player only shows the tab once more. */
  ending = false;
  /** Goes up whenever a count or a mark may be another one. */
  changes = 0;
  /** How many things of the newest look have no name here. */
  unnamed = 0;

  /** Whether its things are only collected; else they are also used up. */
  readonly collected: boolean;
  /** All that was told. */
  readonly messages = new Map<string, number>();
  /** The names among them that the game shortened and that could be several things. */
  readonly short = new Set<string>();
  /** The names of which a message told more than one. */
  readonly several = new Set<string>();
  /** Of a kept session: what its bag had more than the messages, and what was used. */
  readonly kept = new Map<string, Counts>();
  /** All but the last. */
  readonly over: Stretch[] = [];
  /** The last one, in which comparing goes on. */
  stretch = new Stretch();
  /** What was found for all stretches but the last two, until one of them changes. */
  readonly longOver = new Map<string, Counts>();
  rises: Rise[] = [];
  firstMessage = Infinity;
  /** Which part is in sight, or null. */
  part: Part | null = null;
  /** When it came into sight. */
  opened = 0;
  /** The last picture. */
  before: readonly (Place | null)[] | null = null;
  places: (Placed | null)[] = nothing();
  /** What each place had, also if it was read only once or is forgotten since. */
  last: (Place | null)[] = nothing();
  /** What each place had when it was last read in any picture, and when that was. */
  now: (Placed | null)[] = nothing();
  /**
   * Of which thing several left a stack from one picture to the next, until a look shows whether the tab lacks them: thrown down, handed in, moved or read wrong. In the use tab only when they are more than anybody uses in
   * that time. In the order in which each place first had one.
   */
  left: Left[] = [];
  /** The names of all looks. */
  readonly seen = new Set<string>();
  /** Which things of all looks a shortened name could be, until there is another name. */
  readonly fitting = new Map<string, readonly string[]>();
  /** How many more of a thing the places have than when this part came into sight, without those that left. */
  readonly came = new Map<string, number>();
  /** When some of a thing were last seen to leave a place: moved, put onto others, or gone. */
  readonly less = new Map<string, number>();
  /** When something was last seen to leave its place. */
  moved = -Infinity;
  /** Up to when the newest look knows the tab. */
  asOf = Infinity;
  /** How often the tab came into sight, in whichever part. */
  openings = 0;
  visit = 0;
  /** Whether anything in the tab had no name at any time, longer than for a moment. */
  nameless = false;
  /** How many rows further down the end of a larger tab lies than its top, once that is known. */
  rows: number | null = null;

  /** @param start when the session began, or last went on */
  constructor(readonly tab: string, public start: number) {
    this.collected = tab !== "use";
  }

  // What comes in

  /** Counts from before, of a session that was kept. No look of that time is known, so there is no mark from here on. */
  keep(name: string, gained: number, used: number, messages: number): void {
    this.changes += 1;
    this.kept.set(name, sum(this.kept.get(name) ?? [0, 0], [gained - messages, used]));
    this.#tell(name, messages);
    this.firstMessage = -Infinity;
  }

  #tell(name: string, count: number): void {
    adds(this.messages, name, count);
    if (name.endsWith("...")) this.short.add(name);
  }

  /** A message. One of a gain that the bag showed already, a moment before, belongs to that look. */
  told(time: number, name: string, count: number): void {
    this.changes += 1;
    this.#tell(name, count);
    if (count > 1) this.several.add(name);
    this.firstMessage = Math.min(this.firstMessage, time);
    this.rises = this.rises.filter((rise) => rise.count !== 0 && time <= rise.seen + MESSAGE);
    if (this.collected && count > 1) {
      // No look has shown yet whether the tab lacks them, but now it is certain
      const isCertain = (left: Left): boolean => left.name === name && asMany(count, left.gone.count), certain = this.left.filter(isCertain);
      this.left = this.left.filter((left) => !isCertain(left));
      for (const left of certain) this.stretch.went(name, left.gone, time);
    }
    let again = this.stretch.payBack(name, time, count);
    for (const rise of this.rises) {
      if (count === 0) break;
      if (rise.name !== name && !begins(rise.name, name)) continue;
      const matched = Math.min(count, rise.count), { stretch } = rise;
      rise.count -= matched;
      stretch.add(name, Math.min(time, rise.at), matched, Math.min(again, matched));
      for (const part of rise.unsure) stretch.sights.get(part)?.looks.addToFirst(rise.name, -matched);
      if (time > rise.seen + LATE) stretch.sights.get("whole")?.unsure.add(rise.name); // it can be of another gain, which the bag did not show yet
      count -= matched;
      again -= Math.min(again, matched);
      if (stretch !== this.stretch && stretch !== this.over.at(-1)) this.longOver.clear();
    }
    if (count !== 0) this.stretch.add(name, time, count, again);
  }

  /** One new picture with the tab in it. `part` is null when it cannot be told; such a picture says nothing. Of `places` each that was not read is null. */
  look(time: number, part: Part | null, places: readonly (Place | null)[]): void {
    if (part === null) this.before = null;
    else look(this, time, part, places);
  }

  /** The tab, or this part of it, is out of sight. */
  closed(): void {
    [this.part, this.before] = [null, null];
    [this.places, this.last, this.now] = [nothing(), nothing(), nothing()];
    this.came.clear();
  }

  /** Comparing begins anew: what happens to the bag now is no gain and no loss. What was found stays. `another`: it may be another character's, whose tab can be of another size. */
  forget(another: boolean): void {
    this.closed();
    this.changes += 1;
    if (another) this.rows = null;
    if (this.stretch.sights.size > 0) {
      const before = this.over.at(-1);
      if (before) for (const [name, found] of this.longOver) this.longOver.set(name, sum(found, correction(this, before, name)));
      // What lies on the ground lies there still
      const gone = another ? [] : [...this.stretch.gone].map(([name, its]) => [name, its.map((one) => ({ ...one, earlier: true }))] as const);
      this.over.push(this.stretch);
      this.stretch = new Stretch(new Map(gone));
    }
    this.firstMessage = -Infinity; // no mark from here on
  }

  /** The names by which messages may tell of this thing. */
  toldAs(name: string): string[] {
    return [name, ...inOrder(this.short).filter((short) => begins(name, short))];
  }

  // What is known

  /** The names of all that was seen or told, in their order. */
  names(): string[] {
    return inOrder([...this.seen, ...this.messages.keys()]);
  }

  /** Whether any look was made, also before comparing began anew. */
  wasSeen(): boolean {
    return [...this.over, this.stretch].some(({ sights }) => sights.size > 0);
  }

  /**
   * How many were gained, and how many were used or are gone (0 for a tab whose things are only collected). What was told by a shortened name counts with the one thing in the bag that it fits; where it fits several, it has
   * a count of its own.
   */
  count(name: string): Counts {
    return count(this, name);
  }

  /** How many of this thing's count were told. */
  toldOf(name: string): number {
    return toldOf(this, name);
  }

  /** For each part of the tab that was seen since comparing began: when it was last seen. */
  looked(): (readonly [part: Part, at: number])[] {
    return [...this.stretch.sights].map(([part, { at }]) => [part, at]);
  }

  /** Whether the whole tab was seen soon after Start and before any message, and comparing did not begin anew since. */
  fromTheStart(): boolean {
    return fromTheStart(this);
  }

  /**
   * Whether the count is the difference between two looks at the whole tab, the first soon after Start and before any message. A thing without a name can be more of anything, so there is none once one was seen, also if it
   * has a name by now or lies elsewhere. Nor is there one after a message of several: what is collected drops one at a time, so they had been thrown down, or were given.
   */
  checked(name: string): boolean {
    return checked(this, name);
  }
}
