// What a tab of the inventory holds, and the numbers by which its looks are judged.
//
// JavaScript tells whole numbers apart up to 2^53 and orders names by halves of letters, where Rust has 64 bits and whole letters. The game reaches neither: 2^53 things are more than a player can gain in a lifetime, and
// its names have no letter beyond the basic plane (U+FFFF), before which both orders are the same.

/** The places in sight at once. */
export const SLOTS = 30;
/** Seconds in which a first look settles, and in which a thing keeps its name that is not read. */
export const LATE = 2;
/** A gain's message can be first read this many seconds after the bag showed the gain. */
export const MESSAGE = 4;
/** Seconds from Start in which the bag must be shown for a count to be checked. */
export const ASK = 60;
/** Seconds: what was seen to go lies on the ground for so long, and a message of it then tells of the same ones, picked up again. */
export const BACK = 180;
/** More of one stack than this nobody uses in a second. In the use tab only what leaves a stack faster was thrown down, or moved. */
export const A_SECOND = 10;
/** Seconds: what goes at once, as with one shot, may be as much as in this time. */
export const A_SHOT = 0.5;
/** Places that may be covered after End in a tab that still counts as seen: a hand and the description under it. */
export const MOST_COVERED = 10;
/** The most seconds between the readings of a larger tab's top and end that make a whole tab together. */
export const JOIN = 10;
/** Seconds: what was last read longer before the newest look than this, as under a hand that rests, is not checked. */
export const FRESH = 10;
/** How the end of a larger tab is laid under its top. An end more than five rows further down has nothing in common with it. */
export const IN_A_ROW = 5;
export const MOST_ROWS = 5;
/** By how many more a stack can have grown between the readings of both halves; more were put onto it. */
export const A_FEW = 5;
/** Different names that both halves must have. */
export const IN_COMMON = 3;

/** Which part of a tab is in sight, as the reader's `inventory_part` tells it: one that needs no scrolling is seen whole, and else the row of the scroll bar at which its handle begins. */
export type Part = "whole" | number;
export const TOP: Part = 15;
export const END: Part = 166;

export interface Thing {
  readonly name: string;
  readonly count: number;
}

/** What a place holds: nothing, something in plain view that has no name here, or a thing. One that was not read is a null in its place. */
export type Place = "empty" | "unnamed" | Thing;

/** What lies in a place, and when that was last read. */
export interface Placed {
  readonly what: Place;
  readonly at: number;
}

export const isThing = (place: Place): place is Thing => typeof place === "object";

/** Whether both are things of one name. */
export const same = (old: Place, now: Place): boolean => isThing(old) && isThing(now) && old.name === now.name;

/** Whether both places hold just the same. */
export const equal = (one: Place, other: Place): boolean => one === other || (isThing(one) && isThing(other) && one.name === other.name && one.count === other.count);

/** How many of a thing left its place. */
export function fewer(old: Place, now: Place): number {
  if (!isThing(old)) return 0;
  return isThing(now) && old.name === now.name ? old.count - now.count : old.count;
}

/**
 * Each of these names once, in the order of their letters' codes, which is the same on every computer. Where a message with a shortened name could be of two things that rose at once, the first of them gets it, so the
 * order in which the names were met must not count.
 */
export const inOrder = (names: Iterable<string>): string[] => [...new Set(names)].sort();

export const adds = (counts: Map<string, number>, name: string, count: number): void => { counts.set(name, (counts.get(name) ?? 0) + count); };

/** The smallest of these, or nothing when there is none. */
export const least = (numbers: readonly number[]): number | undefined => (numbers.length === 0 ? undefined : numbers.reduce((one, other) => Math.min(one, other)));

/** How many were gained, and how many were used or are gone. */
export type Counts = readonly [gained: number, used: number];
export const sum = (one: Counts, other: Counts): Counts => [one[0] + other[0], one[1] + other[1]];
