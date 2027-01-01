// What the looks and the messages say together.
import type { Bag } from "./index.js";
import { ASK, type Counts, FRESH, least, sum } from "./places.js";
import type { Compared, Sight, Stretch } from "./stretch.js";

/** Whether this can be the thing that a message names only in part ("Overall Armor DE..."), as the game does where the line is too long. The game's letters have the straight apostrophe alone. */
export const begins = (name: string, short: string): boolean => short.endsWith("...") && name.replaceAll("\u2019", "'").startsWith(short.slice(0, -3));

/** The new ones that were told between the first look at an item and the newest one. */
function toldBetween(stretch: Stretch, looks: Compared, name: string): number {
  const newest = looks.newest.get(name);
  return newest ? stretch.toldNew(name, looks.firstOf(name).at, newest.at) : 0;
}

/** How the bag changed in one part of the tab, and how many more were gained than was told, for an item whose rise in the bag is not all that was gained. Null for an item that this part never had. */
function atLeast(stretch: Stretch, looks: Compared, name: string): { difference: number; more: number } | null {
  const difference = looks.difference(name);
  return difference === null ? null : { difference, more: Math.max(0, difference - toldBetween(stretch, looks, name)) };
}

/** By how many a part of the use tab has fewer. What was picked up again since its newest look is back. */
function fallen(stretch: Stretch, name: string, looks: Compared, difference: number): number {
  const newest = looks.newest.get(name);
  return 0 - difference - (newest ? stretch.back(name, newest.at) : 0);
}

const stretches = (bag: Bag): Stretch[] => [...bag.over, bag.stretch];

export function count(bag: Bag, name: string): Counts {
  const could = bag.short.has(name) ? fits(bag, name) : [];
  if (could.length === 1) return [0, 0];
  let [gained, used] = own(bag, name, could);
  for (const short of onlyFor(bag, name)) {
    [gained, used] = sum([gained, used], own(bag, short, [name]));
    for (const stretch of stretches(bag)) {
      const [, left] = untold(bag, stretch, short, [name]), whole = stretch.sights.get("whole");
      if (!whole) continue;
      if (!bag.collected) used += left;
      else if (!whole.fell.has(name)) gained -= left; // the bag rose by less than was told
    }
  }
  return [gained, used];
}

/** The shortened names that fit this thing and no other in the bag. */
function onlyFor(bag: Bag, name: string): string[] {
  return [...bag.short].filter((short) => {
    if (!begins(name, short)) return false;
    const could = fits(bag, short);
    return could.length === 1 && could[0] === name;
  });
}

export const toldOf = (bag: Bag, name: string): number => [name, ...onlyFor(bag, name)].reduce((all, one) => all + (bag.messages.get(one) ?? 0), 0);

/** What was told by this very name, set right by the bag. `could`: for a shortened name, the things that it could be. */
function own(bag: Bag, name: string, could: readonly string[]): Counts {
  const [more, used] = bag.kept.get(name) ?? [0, 0], gained = (bag.messages.get(name) ?? 0) + more;
  if (could.length > 0) return [gained - stretches(bag).reduce((all, stretch) => all + untold(bag, stretch, name, could)[0], 0), used];
  const before = bag.over.at(-1), nothing: Counts = [0, 0];
  const [all, gone] = [longOver(bag, name), before ? correction(bag, before, name) : nothing, correction(bag, bag.stretch, name)].reduce(sum, [gained, used]);
  return [all, Math.max(0, gone)];
}

/** The things of all looks that a shortened name could be. */
function fits(bag: Bag, short: string): readonly string[] {
  let found = bag.fitting.get(short);
  if (!found) bag.fitting.set(short, found = [...bag.seen].filter((name) => begins(name, short)));
  return found;
}

/** Of the messages with a shortened name between the looks: how many the bag shows as a rise of the things that they could be, and so are counted there; and how many are left. */
function untold(bag: Bag, stretch: Stretch, short: string, could: readonly string[]): readonly [shown: number, left: number] {
  const looks = [...stretch.sights.values()].flatMap((sight) => could.flatMap((name) => {
    const newest = sight.looks.newest.get(name);
    return newest ? [{ first: sight.looks.firstOf(name).at, newest: newest.at }] : [];
  }));
  if (looks.length === 0) return [0, 0];
  const told = stretch.told(short, least(looks.map(({ first }) => first))!, Math.max(...looks.map(({ newest }) => newest)));
  const shown = Math.min(told, could.reduce((all, name) => all + Math.max(0, correction(bag, stretch, name)[0]), 0));
  return [shown, told - shown];
}

/** Whether the whole tab was seen soon after Start and before any message, and comparing did not begin anew since. */
export function fromTheStart(bag: Bag): boolean {
  const whole = bag.stretch.sights.get("whole");
  return whole !== undefined && whole.began <= bag.start + ASK && bag.firstMessage > whole.firstAt;
}

export function checked(bag: Bag, name: string): boolean {
  const { stretch } = bag, whole = stretch.sights.get("whole"), newest = whole?.looks.newest.get(name);
  if (!whole || !newest) return false;
  const first = whole.looks.firstOf(name);
  if (bag.tab !== "etc" || bag.nameless || bag.several.has(name) || !whole.settled || whole.changed || whole.fell.has(name) || whole.unsure.has(name)) return false;
  if (newest.at < whole.at - FRESH || ofParts(bag, stretch, name, whole.before)[0] !== 0) return false;
  if (!fromTheStart(bag) || first.at > whole.firstAt) return false;
  const names = bag.toldAs(name), saysMore = (sight: Sight): boolean => sight.fell.has(name) || (atLeast(stretch, sight.looks, name)?.more ?? 0) !== 0;
  if ([...stretch.sights.values()].some((sight) => sight.at > whole.at && saysMore(sight)) || names.some((told) => stretch.told(told, newest.at, Infinity) !== 0)) return false;
  // Fewer in the bag than were told: some went between two looks
  return newest.count - first.count >= names.reduce((all, told) => all + stretch.told(told, first.at, newest.at), 0);
}

/** What to add to the messages of this stretch, and how many were used or are gone. */
export function correction(bag: Bag, stretch: Stretch, name: string): Counts {
  const [more, used] = found(bag, stretch, name);
  return [more - stretch.back(name, -Infinity), used - (stretch.returned.get(name) ?? 0)];
}

/** The same for all stretches but the last two, together. There can be many shops in a session, so each is added once, when it is over; a message can still come for the one before the last. */
function longOver(bag: Bag, name: string): Counts {
  let counts = bag.longOver.get(name);
  if (!counts) bag.longOver.set(name, counts = bag.over.slice(0, -1).map((stretch) => correction(bag, stretch, name)).reduce(sum, [0, 0]));
  return counts;
}

/** How many more were gained than was told, without what was only picked up again; and how many were used or are gone. */
function found(bag: Bag, stretch: Stretch, name: string): Counts {
  const whole = stretch.sights.get("whole");
  if (!whole) return ofParts(bag, stretch, name, [...stretch.sights.values()].map(({ looks }) => looks));
  let [gained, used] = ofParts(bag, stretch, name, whole.before);
  const newest = whole.looks.newest.get(name), its = atLeast(stretch, whole.looks, name);
  if (its && newest) {
    const told = toldBetween(stretch, whole.looks, name), risen = bag.collected && !whole.fell.has(name) ? its.difference - told : its.more;
    gained += risen;
    if (!bag.collected) used += Math.max(0, told + risen - its.difference - stretch.back(name, newest.at));
  }
  // What a part has more is added where it was first seen after the whole tab; else the whole tab may have some of it already
  const since = newest?.at ?? whole.at, wholeGained = gained;
  for (const [part, sight] of stretch.sights) {
    const its = part !== "whole" && sight.at > whole.at ? atLeast(stretch, sight.looks, name) : null;
    if (!its) continue;
    if (its.more !== 0) gained = Math.max(gained, its.more + (sight.looks.firstOf(name).at >= since ? wholeGained : 0));
    if (!bag.collected) used = Math.max(used, fallen(stretch, name, sight.looks, its.difference));
  }
  return [gained, used];
}

/** The same from parts of a larger tab, of which the one that says the most counts. */
function ofParts(bag: Bag, stretch: Stretch, name: string, parts: readonly Compared[]): Counts {
  let [gained, used] = [0, 0];
  for (const looks of parts) {
    const its = atLeast(stretch, looks, name);
    if (!its) continue;
    gained = Math.max(gained, its.more);
    if (!bag.collected) used = Math.max(used, fallen(stretch, name, looks, its.difference));
  }
  return [gained, used];
}
