// Remembering the parts of a list that the mouse covers. The rules are those of rust/helpers/src/covered.rs, and rust/books/helpers.jsonl holds both to the same answers.
import { aList, aNumber, kindOf, options } from "../words.js";
import { ANSWERS } from "../fields.js";
import { equal } from "./common.js";

/** One place of a list as it is read now. */
export interface ListPlace<Entry, Where = unknown> {
  /** What stands there, or null where it does not read. */
  entry: Entry | null;
  /** Where it is on the picture, or whatever you want to keep beside it. */
  place: Where;
}

/** One place of a list as it is remembered. */
export interface HeldPlace<Entry, Where = unknown> extends ListPlace<Entry, Where> {
  /** When it was last read whole. */
  readAt: number;
}

/** One place of a list as it can be shown now. */
export interface ShownPlace<Entry, Where = unknown> extends HeldPlace<Entry, Where> {
  /** Whether it is shown from the memory, in whole or in part: mark it so that the player sees it. */
  remembered: boolean;
}

/** What `covered.remember` gives you to keep for the next picture. */
export interface HeldList<Entry, Where = unknown> {
  key: unknown[];
  places: HeldPlace<Entry, Where>[];
}

/** How the entries of a list are compared. */
export interface CoveredRule<Entry> {
  /** Whether an entry that is read now and one that is remembered can be the same. Without it they have to be equal in every field. */
  same?: (now: Entry, before: Entry) => boolean;
  /** For entries that can read in part: the one read now with its unknown fields filled from the remembered one, or null when nothing was missing. */
  complete?: (now: Entry, before: Entry) => Entry | null;
  /** By how many places the list can scroll, such as [-6, 6] for one that turns whole pages. Without it by any number. */
  shifts?: readonly number[] | null;
  /** Whether a part of the key that is unknown now or before counts as a change. It is safer, and remembers less. */
  unknownDiffers?: boolean;
}

/** The entries read now and those remembered `shift` places further on, where both are known. */
function pairs<Entry>(memory: readonly ListPlace<Entry>[], picture: readonly ListPlace<Entry>[], shift = 0): [now: Entry, before: Entry][] {
  return picture.flatMap(({ entry }, at): [Entry, Entry][] => {
    const before = memory[at + shift]?.entry ?? null;
    return entry === null || before === null ? [] : [[entry, before]];
  });
}

function sameKey(then: readonly unknown[], now: readonly unknown[], unknownDiffers: boolean): boolean {
  if (then.length !== now.length) return false;
  return now.every((one, at) => {
    const before = then[at] ?? null;
    // Unread twice does not say that the list stands where it stood
    return (one ?? null) === null || before === null ? !unknownDiffers : equal(one, before);
  });
}

/**
 * Whether the list has surely not moved since the memory was made:
 *
 * - every part of the key that is known now and then is the same;
 * - the list has as many places as before;
 * - at least one place is read now and was before, and all such places hold the same entry;
 * - with the list moved by any other number of places, the entries would not fit.
 */
function unmoved<Entry>(memory: HeldList<Entry> | null, key: readonly unknown[], picture: readonly ListPlace<Entry>[], rule: CoveredRule<Entry> = {}): boolean {
  if (memory !== null && !(Array.isArray(memory?.key) && Array.isArray(memory.places))) throw new TypeError(`the memory, which covered takes first, has to be null or the "memory" that covered.remember gave before, and not ${memory && typeof memory === "object" ? "another object" : kindOf(memory)}`);
  aList(key, "the key, which covered takes second, such as [tab],");
  for (const place of aList(picture, "the list as it reads now, which covered takes third,") as readonly unknown[]) {
    if (typeof place !== "object" || place === null || !("entry" in place)) throw new TypeError(`each place of the list that covered takes has to be { entry, place }, and not ${place && typeof place === "object" ? "another object" : kindOf(place)}`);
  }
  options(rule, ["same", "complete", "shifts", "unknownDiffers"], "the rule, which covered takes last,", "{ unknownDiffers: true }");
  const { same = equal, shifts, unknownDiffers = false } = rule;
  if (!memory || !sameKey(memory.key, key, unknownDiffers) || memory.places.length !== picture.length) return false;
  const fits = (shift: number): boolean => {
    const compared = pairs(memory.places, picture, shift);
    return compared.length > 0 && compared.every(([now, before]) => same(now, before));
  };
  const others = shifts ?? Array.from({ length: Math.max(0, 2 * picture.length - 1) }, (_, at) => at + 1 - picture.length);
  return fits(0) && !others.some((shift) => shift !== 0 && fits(shift));
}

/**
 * Takes in the list as it reads now, and gives the memory to keep for the next picture and the places to show. While the list has surely not moved, a place that does not read takes
 * what was remembered there. Else each place is as it reads, and nothing old comes back later.
 *
 * `key`: what says which part of the list is in sight, such as the tab and the scroll bar's position, with null for what does not read. `readAt`: the `read_at` of the list's value,
 * never `clock.seconds()`, which is another clock.
 */
function remember<Entry, Where>(memory: HeldList<Entry, Where> | null, key: readonly unknown[], picture: readonly ListPlace<Entry, Where>[], readAt: number, rule: CoveredRule<Entry> = {}): {
  memory: HeldList<Entry, Where>;
  places: ShownPlace<Entry, Where>[];
} {
  aNumber(readAt, "the time, which covered.remember takes fourth, such as the read_at of the list's value,");
  const still = unmoved(memory, key, picture, rule) ? memory : null;
  const places = picture.map(({ entry, place }, at): ShownPlace<Entry, Where> => {
    const before = still?.places[at];
    if (before && before.entry !== null) {
      if (entry === null) return ANSWERS.place.alone({ ...before, remembered: true });
      const filled = rule.complete?.(entry, before.entry) ?? null;
      if (filled !== null) return ANSWERS.place.alone({ entry: filled, place, readAt: before.readAt, remembered: true });
    }
    return ANSWERS.place.alone({ entry, place, readAt, remembered: false });
  });
  return ANSWERS.list.alone({ memory: { key: key.map((one) => one ?? null), places: places.map(({ remembered: _, ...held }) => held) }, places });
}

/** For a list of which the mouse or a description covers a part, such as the slots of the inventory. For a player's shop take `RememberedShop`. */
export const covered = Object.freeze({ remember, unmoved, pairs });
