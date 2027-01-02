// What surely sold between two sights of a player's shop, by the places of its rows (`soldBetween`). Nothing here knows the database, and nothing draws. After rust/market/src/slot_sales.rs.
//
// A list changes in three ways: a row is sold from, a row is taken out and those below it move up, and a row is put up at the end. Every way in which the first list can have become the second is tried, and of an item only
// the least counts that any of them sells. So a sale is never counted that something seen can explain otherwise. A row that did not read, a page that was not in sight and an end that was not seen can be anything.
//
// What a sight cannot tell: a shop set up anew with the same rows in the same order and fewer in stock looks sold from.
import { Keyed, compareTexts } from "./ordered.js";

/** The rows of a full page. */
export const PAGE = 6;
/** A themed shop has 18 places, a plain one 12. */
const MOST_PAGES = 3;
/**
 * A stored slot with a higher number is damaged: it counts as one that was not in sight, and so do more pages than these fill as a number that is not known. Lists as long as the numbers say are made here and in later.ts,
 * so one damaged number could take all the memory there is. No shop comes near it.
 */
const MOST_SLOTS = 60;
/** The same for how many alike rows one record can have. A damaged record that says more has none. */
const MOST_ROWS = 1000;
/** Ways with so many rows more taken out than the fewest needed count too: taking out one is ordinary. With 2, fewer true sales were found. */
const MORE_OUT = 1;

/** Whether a slot, by its stored number, can be one of a shop. */
export const canBeSlot = (number: number): boolean => 1 <= number && number <= MOST_SLOTS;

/** How many pages a shop had by what is stored, where a shop can have as many. */
export const storedPages = (pages: number | null): number | null => (pages !== null && 0 <= pages && pages <= MOST_SLOTS / PAGE ? pages : null);

/** Whether a record can have so many alike rows. */
export const canBeRows = (times: number): boolean => 0 <= times && times <= MOST_ROWS;

/** An item, its price and its bundle: rows alike in these are not told apart. */
export interface Kind {
  readonly name: string;
  readonly price: number;
  readonly bundle: number;
}

export const sameKind = (one: Kind, other: Kind): boolean => one.price === other.price && one.bundle === other.bundle && one.name === other.name;

/** A kind as a text, for `Keyed` and `Counted`. The numbers stand first, so a name can hold any sign. */
export const kindText = ({ name, price, bundle }: Kind): string => `${price} ${bundle} ${name}`;

/** By name, then price, then bundle. */
export const compareKinds = (one: Kind, other: Kind): number => compareTexts(one.name, other.name) || one.price - other.price || one.bundle - other.bundle;

/** What a place of the list showed. */
export interface Place {
  readonly kind: Kind;
  /** null: not known. */
  readonly count: number | null;
  readonly sold: boolean;
  /** A stack of throwing stars, which sells whole: another count is another stack, and one of it is one item. */
  readonly whole: boolean;
}

/** What a visit knows of the list. */
export interface Sight {
  /**
   * Its places by number, from 1, null where one was in sight and did not read. Those of a last page whose number is not certain are numbered as if the shop had two pages, and `pages` is null then.
   */
  readonly places: ReadonlyMap<number, Place | null>;
  readonly pages: number | null;
}

/** How many of each kind, in the order of the kinds. */
export type ByKind = readonly (readonly [kind: Kind, sold: number])[];

/** What was sold where all of it went, in bundles: a stack that sells whole is one, and so is one of which nobody knows the count. */
const allOf = ({ count, whole }: Place): number => (count !== null && count !== 0 && !whole ? count : 1);

/** How many pages the shop had, where that is known. A damaged record can say 0, which says nothing. */
const knownPages = ({ pages }: Sight): number | null => (pages !== null && pages > 0 ? pages : null);

/** The kinds in sight, each once and in their order. */
function kindsIn({ places }: Sight): Kind[] {
  const found = new Keyed<Kind, null>(kindText);
  for (const place of places.values()) if (place) found.set(place.kind, null);
  return found.keys().sort(compareKinds);
}

const samePlace = (one: Place | null, other: Place | null): boolean =>
  one === null || other === null ? one === other : sameKind(one.kind, other.kind) && one.count === other.count && one.sold === other.sold && one.whole === other.whole;

const sameSight = (one: Sight, other: Sight): boolean =>
  one.pages === other.pages && one.places.size === other.places.size && [...one.places].every(([number, place]) => {
    const its = other.places.get(number);
    return its !== undefined && samePlace(place, its);
  });

/** The rows of a shop from the first to the last, null for one that nobody knows. */
type List = readonly (Place | null)[];

/** Every list that this can be a sight of. `most`: the pages it can have, where the sight does not say. */
function listsOf(sight: Sight, most: number): List[] {
  const known = knownPages(sight);
  const place = (number: number): Place | null => sight.places.get(number) ?? null;
  const places = (after: number, count: number): List => Array.from({ length: count }, (_, at) => place(after + at + 1));
  const seenAs = PAGE * ((known ?? 2) - 1); // where the last page's numbers begin in the sight
  const last = [...sight.places].filter(([number]) => number > seenAs).map(([number, its]) => [number - seenAs, its !== null] as const);
  const read = Math.max(1, ...last.filter(([, isRead]) => isRead).map(([at]) => at));
  // What does not read after the last row that did can be a row or an empty place that something covers
  const [fewest, longest] = last.length > 0 ? [read, Math.max(...last.map(([at]) => at))] : [1, PAGE];
  const found: List[] = [];
  for (let pages = known ?? 2; pages <= (known ?? most); pages += 1) {
    const before = known === null ? [...places(0, PAGE), ...Array<null>(PAGE * (pages - 2)).fill(null)] : places(0, PAGE * (pages - 1));
    for (let rows = fewest; rows <= longest; rows += 1) found.push([...before, ...places(seenAs, rows)]);
  }
  return found;
}

/**
 * The least that was sold when the one became the other, in bundles, or null when it is another row. `either`: the second sight can also be the older one of the two at some places, which says of these that nothing was sold
 * after the first.
 */
function leastSold(old: Place | null, now: Place | null, either: boolean): number | null {
  if (!old || !now) return 0;
  const otherwise = either ? 0 : null;
  if (!sameKind(old.kind, now.kind)) return null;
  if (old.sold && !now.sold) return otherwise;
  if (now.sold) return old.sold ? 0 : allOf(old);
  if (old.count === null || now.count === null) return 0;
  if (old.whole) return old.count === now.count ? 0 : null;
  return now.count <= old.count ? old.count - now.count : otherwise;
}

/**
 * The most that can have been sold of a place of the first sight, where `leastSold` says that it can be the same row. A place that the first sight does not know counts nothing: no later sight finds a sale there against it.
 */
function mostOf(old: Place | null, now: Place | null): number {
  if (!old || old.sold) return 0;
  if (old.count === null || !now || now.sold || now.count === null) return allOf(old);
  return old.whole ? 0 : Math.max(old.count - now.count, 0);
}

type Range = readonly [least: number, most: number];

/** The least and the most that was sold of a kind when `now` is `then` without some of its rows, or null when it is not. */
function soldOf(then: List, now: List, kind: Kind | null, either: boolean): Range | null {
  const out = then.length - now.length;
  if (out < 0) return null;
  // After so many rows of `then`, by how many of them were taken out
  const best = Array<Range | null>(out + 1).fill(null);
  best[0] = [0, 0];
  for (const [i, old] of then.entries()) {
    const counts = old !== null && kind !== null && sameKind(old.kind, kind);
    for (let gone = Math.min(out, i + 1); gone >= 0; gone -= 1) {
      const takenOut = best[gone - 1] ?? null;
      const at = i - gone, before = best[gone] ?? null;
      let stays: Range | null = null;
      if (before && at >= 0 && at < now.length) {
        const its = now[at] ?? null, sold = leastSold(old, its, either);
        if (sold !== null) stays = counts ? [before[0] + sold, before[1] + mostOf(old, its)] : before;
      }
      best[gone] = takenOut && stays ? [Math.min(takenOut[0], stays[0]), Math.max(takenOut[1], stays[1])] : takenOut ?? stays;
    }
  }
  return best[out] ?? null;
}

type Way = readonly [old: List, now: List];

/** The pairs of lists of which the second can have come from the first. */
function waysOf(then: Sight, now: Sight, either: boolean): Way[] {
  const [one, other] = [knownPages(then), knownPages(now)];
  const pages = one === null && other === null ? MOST_PAGES : Math.max(one ?? 0, other ?? 0, 2);
  const news = listsOf(now, pages);
  const pairs = listsOf(then, pages).flatMap((old) => news.map((its): Way => [old, its]));
  const apart = ([old, its]: Way): number => Math.abs(old.length - its.length);
  pairs.sort((first, second) => apart(first) - apart(second));
  const found: Way[] = [];
  let fewest: number | null = null;
  for (const [old, its] of pairs) {
    const out = old.length - its.length;
    if (out < 0) continue;
    if (fewest !== null && out > fewest + MORE_OUT) break;
    if (soldOf(old, its, null, either)) {
      fewest ??= out;
      found.push([old, its]);
    }
  }
  if (found.length > 0) return found;
  // Else rows were put up. The list then grew at its end; where rows were taken out too, the shop was set up anew, and nothing says what sold
  return pairs.filter(([old, its]) => its.length > old.length).map(([old, its]): Way => [old, its.slice(0, old.length)]).filter(([old, its]) => soldOf(old, its, null, either) !== null);
}

/** For each kind the number that `of` makes of what its ways say, without those of which nothing was sold. Each way is one in which the one list can have become the other, so it says something of every kind. */
const byKind = (kinds: readonly Kind[], ways: readonly Way[], either: boolean, of: (ranges: readonly Range[]) => number): ByKind =>
  kinds.map((kind) => [kind, of(ways.map(([old, now]) => soldOf(old, now, kind, either)).filter((range) => range !== null))] as const).filter(([, sold]) => sold > 0);

/** What surely sold of each item, price and bundle from the last sight of a shop to this one, in bundles, or in stacks of what sells whole. */
export function soldBetween(then: Sight, now: Sight): ByKind {
  const its = new Keyed<Kind, null>(kindText, kindsIn(now).map((kind) => [kind, null]));
  const kinds = kindsIn(then).filter((kind) => its.has(kind));
  if (kinds.length === 0 || sameSight(then, now)) return [];
  const ways = waysOf(then, now, false);
  return ways.length === 0 ? [] : byKind(kinds, ways, false, (ranges) => Math.min(...ranges.map(([least]) => least)));
}

/**
 * The most that can have been sold of each kind after `then`, at the places that it knows, until `beside`: another LeafPeek's sight of the same shop, which can be the older one at some places. null when the one list cannot
 * have become the other, so that nobody can tell.
 */
export function mostSold(then: Sight, beside: Sight): ByKind | null {
  const kinds = kindsIn(then);
  if (kinds.length === 0 || sameSight(then, beside)) return [];
  const ways = waysOf(then, beside, true);
  return ways.length === 0 ? null : byKind(kinds, ways, true, (ranges) => Math.max(...ranges.map(([, most]) => most)));
}
