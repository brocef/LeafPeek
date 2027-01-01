// How the pictures become a look at a part of the tab, and how the halves of a larger tab are joined.
import { compare } from "./compare.js";
import type { Bag } from "./index.js";
import {
  A_FEW, A_SECOND, A_SHOT, adds, END, equal, fewer, IN_A_ROW, IN_COMMON, inOrder, isThing, JOIN, LATE, least, MOST_COVERED, MOST_ROWS, type Part, type Place, type Placed, same, SLOTS, TOP,
} from "./places.js";
import { noneAt } from "./stretch.js";
import { gone } from "./told.js";

type Change = readonly [old: Place, now: Place];

/** One new picture with the tab in it. */
export function look(bag: Bag, time: number, part: Part, places: readonly (Place | null)[]): void {
  if (bag.part !== part) {
    if (bag.part === null) bag.openings += 1;
    bag.closed();
    [bag.part, bag.opened] = [part, time];
    bag.visit += 1;
  }
  const changes = take(bag, time, part, places);
  bag.before = [...places];
  if (changes.length > 0) forgetCovered(bag, time, changes);
  // A place that this picture shows changed waits for a second one, so a look says how the tab was before that
  const waiting = bag.places.flatMap((placed, i) => {
    const now = bag.now[i];
    return placed && now && now.at === time && now.what !== "unnamed" && !equal(now.what, placed.what) ? [placed.at] : [];
  });
  bag.asOf = least(waiting) ?? time;
  const all = bag.places.filter((placed) => placed !== null);
  if (all.length === SLOTS) {
    compare(bag, time, part, all, new Set());
    join(bag, time, part);
  } else if (bag.ending && time - bag.opened >= LATE) lookBesideTheHand(bag, time, part);
}

/** Takes in each place on which this picture and the last agree. Returns what changed. */
function take(bag: Bag, time: number, part: Part, places: readonly (Place | null)[]): Change[] {
  const changes: Change[] = [], lacking: number[] = [], { before } = bag;
  for (const [i, place] of places.entries()) {
    if (place === null) continue;
    const now = bag.now[i];
    if (now && place !== "unnamed" && !equal(now.what, place)) changedPlace(bag, time, part, i, now, place);
    bag.now[i] = { what: place, at: time };
    const [held, last, earlier] = [bag.places[i], bag.last[i], before?.[i]];
    if (!earlier || !equal(earlier, place)) {
      bag.last[i] = last ?? place;
      continue;
    }
    if (place === "unnamed" && held && isThing(held.what) && time - held.at <= LATE) continue; // it lost its name for a moment: the thing stays, with its old time
    if (last && !equal(last, place)) {
      changes.push([last, place]);
      lacking.push(i);
    }
    [bag.places[i], bag.last[i]] = [{ what: place, at: time }, place];
    bag.nameless ||= place === "unnamed";
  }
  for (const i of lacking) {
    const left = bag.left.find((one) => one.part === part && one.place === i);
    if (left && (bag.came.get(left.name) ?? 0) === left.gone.came) left.gone = { ...left.gone, at: time }; // not picked up by now, as this picture lacks them too
  }
  return changes;
}

/** A place has something else than when it was last read: notes what left it and what came. */
function changedPlace(bag: Bag, time: number, part: Part, i: number, { what, at }: Placed, place: Place): void {
  const went = fewer(what, place), most = bag.collected ? 0 : A_SECOND * Math.max(A_SHOT, time - at);
  if (isThing(what) && went > most) {
    const { name } = what, left = { part, place: i, name, gone: { ...gone(time, went), stack: !bag.collected, came: bag.came.get(name) ?? 0 } };
    const its = bag.left.findIndex((one) => one.part === part && one.place === i);
    if (its >= 0) bag.left[its] = left;
    else bag.left.push(left);
    bag.less.set(name, time);
    bag.moved = time;
  } else if (what !== "empty" && !namedAgain(bag, i, what, place)) bag.moved = time;
  if (isThing(place)) adds(bag.came, place.name, Math.max(0, fewer(place, what)));
}

/** Whether the thing in this place only got a name, or the one again that it had here. */
function namedAgain(bag: Bag, i: number, now: Place, place: Place): boolean {
  if (same(now, place)) return true;
  const held = bag.places[i];
  return now === "unnamed" && isThing(place) && (!held || held.what === "unnamed" || same(held.what, place));
}

/** What is remembered of a covered place ends when a stack may have been moved, and for an item whose count changed. */
function forgetCovered(bag: Bag, time: number, changes: readonly Change[]): void {
  const moved = changes.some(([old, now]) => !(same(old, now) && fewer(old, now) <= 0));
  const touched = new Set(changes.flat().filter(isThing).map(({ name }) => name));
  for (const [i, held] of bag.places.entries()) if (held && held.at !== time && (moved || (isThing(held.what) && touched.has(held.what.name)))) bag.places[i] = null;
}

/**
 * After End a hand that rests over the tab must not keep it from being seen. What it covers is taken as it lay in the look before, unless something may have been moved since. The things under it are left alone, as nobody
 * sees all of them. An empty place under it can hold more of anything by now, so beside one a look only raises counts.
 */
function lookBesideTheHand(bag: Bag, time: number, part: Part): void {
  const sight = bag.stretch.sights.get(part);
  if (!sight) return;
  const covered = sight.places.filter((_, i) => !bag.places[i]).map(({ what }) => what);
  if (covered.length > MOST_COVERED) return;
  const under = new Set(covered.filter(isThing).map(({ name }) => name)), emptyUnder = covered.includes("empty"), unnamedUnder = covered.includes("unnamed");
  const onlyEmpty = emptyUnder && !unnamedUnder && under.size === 0;
  for (const [i, { what: old }] of sight.places.entries()) {
    const now = bag.places[i]?.what;
    if (now === undefined || equal(now, old) || same(old, now)) continue;
    const hidden = now === "empty" ? emptyUnder : now === "unnamed" ? !onlyEmpty : under.has(now.name);
    if (old !== "empty" || unnamedUnder || hidden) return;
  }
  const places = sight.places.map((was, i) => bag.places[i] ?? was);
  const alone = under, more = new Set<string>();
  if (emptyUnder) {
    const now = new Map<string, number>();
    for (const { what } of places) if (isThing(what)) adds(now, what.name, what.count);
    for (const name of inOrder([...now.keys(), ...sight.looks.newest.keys()])) {
      const before = sight.looks.newest.get(name) ?? noneAt(sight.start), risen = (now.get(name) ?? 0) - before.count;
      const told = bag.toldAs(name).reduce((all, one) => all + bag.stretch.told(one, before.at, time), 0);
      (risen > told ? more : alone).add(name);
    }
  }
  compare(bag, time, part, places, alone);
  sight.besideTheHand = true;
  for (const name of more) if (!alone.has(name)) sight.unsure.add(name);
}

/** The top and the end of a tab, seen soon after each other, make one look at the whole tab when they fit in just one way. */
function join(bag: Bag, time: number, part: Part): void {
  if (part !== TOP && part !== END) return;
  const [top, end] = [bag.stretch.sights.get(TOP), bag.stretch.sights.get(END)];
  if (!top || !end || top.besideTheHand || end.besideTheHand) return;
  const older = Math.min(top.at, end.at);
  if (older < time - JOIN || older <= bag.moved) return; // what was moved since can lie in both
  const possible = bag.rows === null ? Array.from({ length: MOST_ROWS }, (_, row) => row + 1) : [bag.rows];
  const fits = possible.flatMap((rows) => {
    const landed = overlap(bag, top.places, end.places, rows);
    return landed === null ? [] : [{ rows, landed }];
  });
  const [only] = fits;
  if (fits.length !== 1 || !only || only.landed !== 0) return;
  const cut = only.rows * IN_A_ROW;
  const both = top.places.slice(cut).map((one, i) => better(one, end.places[i]!));
  bag.rows = only.rows;
  compare(bag, time, "whole", [...top.places.slice(0, cut), ...both, ...end.places.slice(SLOTS - cut)], new Set());
}

/**
 * How many things landed in places of both between their readings, or null when they do not fit. They fit when no place differs in its item, no stack changed by more than comes or goes in that time, and enough different
 * names are in common. A thing without a name may be any.
 */
function overlap(bag: Bag, top: readonly Placed[], end: readonly Placed[], rows: number): number | null {
  const names = new Set<string>();
  let landed = 0;
  for (const [i, one] of top.slice(rows * IN_A_ROW).entries()) {
    const other = end[i]!, [old, now] = other.at < one.at ? [other, one] : [one, other];
    if (isThing(old.what) && isThing(now.what)) {
      if (old.what.name !== now.what.name) return null;
      const risen = now.what.count - old.what.count;
      if (risen < (bag.collected ? 0 : -A_FEW) || risen > A_FEW + bag.stretch.told(now.what.name, old.at, now.at)) return null;
      names.add(now.what.name);
    } else if (old.what === "empty") landed += now.what === "empty" ? 0 : 1;
    else if (now.what === "empty") return null;
  }
  return names.size >= IN_COMMON ? landed : null;
}

/** The newer reading of a place in both halves, but never one without the name that the other has. */
function better(one: Placed, other: Placed): Placed {
  if ((one.what === "unnamed") !== (other.what === "unnamed")) return one.what === "unnamed" ? other : one;
  return other.at > one.at ? other : one;
}
