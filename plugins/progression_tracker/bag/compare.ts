// How a look at a part of the tab is compared with the looks before it.
//
// The names are gone through in their order. It matters only where one message with a shortened name could be of two things that rose at once.
import type { Bag } from "./index.js";
import { A_FEW, adds, inOrder, isThing, LATE, least, MESSAGE, type Part, type Place, type Placed, same } from "./places.js";
import { type Look, noneAt, Compared, Sight, type Stretch } from "./stretch.js";
import { type Gone, gone, mostOf, stillLies } from "./told.js";

const bits = new DataView(new ArrayBuffer(8));
/** The next larger number that there is. For times, which are not below 0. */
function nextUp(number: number): number {
  bits.setFloat64(0, number);
  bits.setBigUint64(0, bits.getBigUint64(0) + 1n);
  return bits.getFloat64(0);
}

/** A look that is being compared. */
interface Now {
  part: Part;
  time: number;
  /** The names by which messages may tell of the item. */
  names: readonly string[];
}

const all = (names: readonly string[], count: (name: string) => number): number => names.reduce((sum, name) => sum + count(name), 0);

/** @param alone the items of which this look says nothing */
export function compare(bag: Bag, time: number, part: Part, places: readonly Placed[], alone: ReadonlySet<string>): void {
  bag.changes += 1;
  const now = new Map<string, number>(), read = new Map<string, number>();
  for (const { what, at } of places) {
    if (!isThing(what)) continue;
    adds(now, what.name, what.count);
    read.set(what.name, Math.min(read.get(what.name) ?? at, at));
  }
  const empty = least(places.filter(({ what }) => what === "empty").map(({ at }) => at)) ?? time;
  const unnamed = places.filter(({ what }) => what === "unnamed").length;
  bag.unnamed = unnamed;
  const { stretch } = bag, known = stretch.sights.get(part), sight = known ?? new Sight(time, bag.visit);
  if (sight.visit !== bag.visit || time > sight.began + LATE) sight.settled = true;
  if (!sight.settled) {
    sight.fell.clear();
    if (part === "whole") sight.before = [...stretch.sights].filter(([one]) => one !== part).map(([, other]) => new Compared(other.looks));
  }
  const isIts = (left: Bag["left"][number]): boolean => left.part === part && (places[left.place]?.at ?? -Infinity) >= left.gone.at;
  const left = bag.left.filter(isIts);
  bag.left = bag.left.filter((one) => !isIts(one));
  const hadUnnamed = sight.places.some(({ what }) => what === "unnamed");
  const changed = changedIn(sight, places);
  // What lies where it did not lie before and need not be a gain: it had no name, or was carried there from another part. A thing without a name can also have been put in the place of another, where nothing drops
  const arrived = new Map<string, number>(), named = new Set<string>();
  for (const [old, its] of changed) {
    if (!isThing(its)) continue;
    if (old === "unnamed" || part !== "whole" || (hadUnnamed && old !== "empty")) adds(arrived, its.name, its.count);
    if (old === "unnamed") named.add(its.name);
  }
  const countNow = (name: string): number => now.get(name) ?? 0;
  // A thing without a name that left its place can be any that came. A piece of equipment was taken off when the tab was in sight all the time and nobody told of it, and swapped when another one went
  const unsure = (changed.some(([old]) => old === "unnamed") && changed.some(([old, its]) => its === "empty" || (isThing(old) && its !== "unnamed")))
    || (bag.tab === "equip" && (sight.opening === bag.openings || [...sight.looks.newest].some(([name, { count }]) => countNow(name) < count)));
  const every = inOrder([...now.keys(), ...sight.looks.newest.keys(), ...(sight.settled ? [] : [...stretch.gone.keys(), ...left.map(({ name }) => name)])]);
  for (const name of every) {
    if (alone.has(name)) continue;
    const old = sight.looks.newest.get(name), asOf = old ? Math.max(bag.asOf, old.at) : bag.asOf;
    let look: Look = { at: Math.min(read.get(name) ?? empty, asOf), count: countNow(name), unnamed };
    // Its reading at the other end of the tab is as old as the first look. What is told from now on came after that look
    if (old && sight.settled && look.at <= sight.looks.firstOf(name).at) look = { ...look, at: nextUp(sight.looks.firstOf(name).at) };
    const names = bag.toldAs(name), here: Now = { part, time, names };
    const itsLeft = left.filter((one) => one.name === name).map((one) => one.gone);
    const before = old ?? (sight.places.length > 0 ? noneAt(sight.start) : undefined);
    if (!before) {
      goneBefore(bag, stretch, name, itsLeft, time);
      first(stretch, sight, name, look, here);
      sight.looks.newest.set(name, look);
      continue;
    }
    const risen = look.count - before.count;
    if (risen < 0 && unnamed > before.unnamed && sight.settled) continue; // it may only have lost its name
    const notTold = risen - all(names, (told) => stretch.told(told, before.at, look.at));
    const again = risen - notTold - all(names, (told) => stretch.toldNew(told, before.at, look.at));
    const fallen = old ? sight.looks.firstOf(name).count - before.count : 0;
    // Of the rise, without the drops that were told and what is back in this part: what lay on the ground at the first look and is back; and what else is no gain, as it was there before or was carried here
    const more = notTold + again - Math.max(0, Math.min(again, fallen));
    const lying = sight.lying.get(name) ?? 0, back = Math.max(0, Math.min(more, lying));
    sight.lying.set(name, lying - back);
    const came = old || !hadUnnamed ? arrived.get(name) ?? 0 : look.count;
    let noGain = Math.max(0, Math.min(came, more - back));
    let [untold, backUntold] = [Math.min(notTold, more - back - noGain), Math.max(0, back - again)];
    thrownDown(bag, stretch, name, itsLeft, -untold, time);
    // In a part some can have been put onto others from another part: when they were seen to leave, or when far more came than was told
    const carried = part !== "whole" && ((bag.less.get(name) ?? -Infinity) > before.at || untold > A_FEW + 2 * (risen - untold));
    if (sight.settled && untold > 0 && (unsure || named.has(name) || carried)) {
      noteRise(bag, name, time, look.at, untold + backUntold, part);
      noGain += untold;
      [untold, backUntold] = [0, 0];
      sight.fell.add(name);
    }
    untold += backUntold;
    // While the first look settles, a large rise is a stack that came out from under the hand, and waits for no message
    if (untold > 0 && (sight.settled || !bag.collected || untold <= A_FEW)) {
      for (const told of names) untold -= stretch.bringForward(told, look.at, time, untold);
      noteRise(bag, name, time, look.at, untold, null);
    }
    if (sight.settled) goOn(bag, stretch, sight, name, old, look, noGain + back, here);
    else {
      sight.changed ||= risen !== 0;
      first(stretch, sight, name, look, here);
    }
    sight.looks.newest.set(name, look);
  }
  const seen = bag.seen.size;
  for (const name of sight.looks.newest.keys()) bag.seen.add(name);
  if (bag.seen.size > seen) bag.fitting.clear();
  if (!sight.settled) [sight.start, sight.firstAt] = [empty, time];
  const lost = new Map<number, string>();
  for (const [i, { what: old }] of sight.places.entries()) {
    const name = isThing(old) ? old.name : sight.lost.get(i);
    if (places[i]?.what === "unnamed" && name !== undefined) lost.set(i, name);
  }
  [sight.lost, sight.places, sight.at, sight.opening, sight.besideTheHand] = [lost, places, time, bag.openings, false];
  for (const name of sight.unsure) if (!alone.has(name)) sight.unsure.delete(name);
  if (!known) stretch.sights.set(part, sight);
}

/** What a picture had before the first look, and what did not only go to another place. */
function goneBefore(bag: Bag, stretch: Stretch, name: string, left: readonly Gone[], now: number): void {
  for (const one of left) if (mostOf(one.count) > (bag.came.get(name) ?? 0)) stretch.went(name, one, now);
}

/**
 * `missing` is by how many the tab has fewer than it had and was told. What left a stack here, or in another part of the tab, was thrown down if that is as many, give or take a tenth. When the stack was only moved or read
 * wrong, only what was used meanwhile is missing.
 */
function thrownDown(bag: Bag, stretch: Stretch, name: string, left: readonly Gone[], missing: number, now: number): void {
  const down = (one: Gone): boolean => {
    if (missing < mostOf(one.count)) return false;
    stretch.went(name, one, now);
    missing -= one.count;
    return true;
  };
  for (const one of left) down(one);
  bag.left = bag.left.filter((one) => one.name !== name || !down(one.gone));
}

/** Sets what the item is compared with from now on, and notes what went. */
function goOn(bag: Bag, stretch: Stretch, sight: Sight, name: string, old: Look | undefined, look: Look, noGain: number, now: Now): void {
  if (!old) sight.looks.first.set(name, noneAt(sight.start));
  if (noGain !== 0) {
    sight.looks.addToFirst(name, noGain);
    sight.fell.add(name);
  }
  if (!old) return;
  if (look.count < old.count) {
    sight.fell.add(name);
    if (now.part !== "whole") stretch.sights.get("whole")?.fell.add(name); // what is seen to go from a part goes from the whole tab
  }
  if (!bag.collected) return; // what is missing was used
  // Some of it may be known already, from the places that it left or from another part
  let missing = old.count - look.count - (stretch.noted.get(name) ?? []).filter(({ at }) => at > sight.at).reduce((sum, { count }) => sum + count, 0);
  if (now.part === "whole") missing += all(now.names, (told) => stretch.told(told, sight.at, look.at));
  if (missing <= 0) return;
  const [times, count] = bag.tab === "equip" ? [missing, 1] : [1, missing];
  for (let time = 0; time < times; time += 1) {
    if (look.count < old.count) stretch.went(name, gone(look.at, count), now.time);
    else stretch.messages.get(name)?.payBack(gone(sight.at, count), now.time); // more was told than came: it was thrown down before, and only picked up again
  }
}

/** @param unsure the part of the tab that took the rise for no gain */
function noteRise(bag: Bag, name: string, seen: number, at: number, count: number, unsure: Part | null): void {
  const rise = bag.rises.find((one) => one.name === name && one.seen === seen);
  if (rise) {
    // The same gain, seen in the part and in the tab that was joined from it
    [rise.count, rise.at] = [Math.max(rise.count, count), Math.min(rise.at, at)];
    if (unsure !== null) rise.unsure.push(unsure);
    return;
  }
  bag.rises = bag.rises.filter((one) => one.count !== 0 && seen <= one.seen + MESSAGE);
  if (count !== 0) bag.rises.push({ stretch: bag.stretch, name, seen, at, count, unsure: unsure === null ? [] : [unsure] });
}

/** For each place that has another thing than in the last look: what lay there, and what lies there now. A thing that has the name again which it lost in that place is the same one. */
function changedIn(sight: Sight, places: readonly Placed[]): (readonly [old: Place, now: Place])[] {
  return sight.places.flatMap(({ what: old }, i) => {
    const now = places[i]!.what;
    if (old === now || same(old, now) || (old === "unnamed" && isThing(now) && sight.lost.get(i) === now.name)) return [];
    return [[old, now] as const];
  });
}

function first(stretch: Stretch, sight: Sight, name: string, look: Look, now: Now): void {
  sight.looks.first.set(name, look);
  const lying = (stretch.gone.get(name) ?? []).filter((one) => stillLies(one, now.time));
  if (lying.length > 0) {
    sight.lying.set(name, lying.reduce((sum, { count }) => sum + count, 0));
    sight.fell.add(name);
  }
  // A gain told between the readings of an item's places: nobody knows whether the first look has it
  if (now.names.some((told) => stretch.told(told, look.at, now.time) !== 0)) {
    sight.fell.add(name);
    sight.changed = true;
  }
}
