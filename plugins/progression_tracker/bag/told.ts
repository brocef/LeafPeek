// The messages of one name, and what was seen to go.
import { BACK } from "./places.js";

/** A tenth of them, and no part of one. */
const tenth = (count: number): number => Math.floor(count / 10);

/** How many make a stack of this many: some of it can be used or gained in the same moment. */
export const mostOf = (count: number): number => count - tenth(count);

/** A stack is picked up at once. Give or take a tenth: some can be used or gained in the same moment. */
export const asMany = (told: number, went: number): boolean => Math.abs(told - went) <= tenth(went);

/** How many of these times, which are in order, are not after this one. */
function until(times: readonly number[], time: number): number {
  let [from, to] = [0, times.length];
  while (from < to) {
    const middle = (from + to) >> 1;
    if (times[middle]! <= time) from = middle + 1;
    else to = middle;
  }
  return from;
}

/** Some were seen to go, and the messages of picking them up again may still come. */
export interface Gone {
  readonly at: number;
  readonly count: number;
  /** Before comparing began anew. */
  readonly earlier: boolean;
  /** In the use tab: only a message of as many tells of them, since bundles are also dropped. */
  readonly stack: boolean;
  /** How many more of the thing the places had when they left (`Bag.came`). */
  readonly came: number;
}

export const gone = (at: number, count: number): Gone => ({ at, count, earlier: false, stack: false, came: 0 });

/** How many of a message of this many were these. */
export function partOf({ stack, count: went }: Gone, count: number): number {
  if (stack) return asMany(count, went) ? count : 0;
  return count > 1 === went > 1 ? Math.min(count, went) : 0;
}

/** Whether they still lay on the ground at this time. */
export const stillLies = ({ at }: Gone, now: number): boolean => now <= at + BACK;

/** How many were told, and how many of them had been seen to go before, and so were picked up again. */
type Message = readonly [count: number, again: number];
const NONE: Message = [0, 0];

/** The messages of one name in the order of their times, with running sums, so that a long session takes no longer to ask than a short one. */
export class Told {
  readonly #times: number[] = [];
  readonly #messages: Message[] = [];
  /** The sums of the messages up to each one and with it. */
  readonly #sums: Message[] = [];

  add(time: number, count: number, again: number): void {
    const at = until(this.#times, time);
    this.#times.splice(at, 0, time);
    this.#messages.splice(at, 0, [count, again]);
    this.#sumFrom(at);
  }

  /** The sum of the first so many messages. */
  #sum(messages: number): Message {
    return this.#sums[messages - 1] ?? NONE;
  }

  #sumFrom(first: number): void {
    this.#sums.length = Math.min(this.#sums.length, first);
    let [told, back] = this.#sum(first);
    for (const [count, again] of this.#messages.slice(first)) this.#sums.push([told += count, back += again]);
  }

  /** How many were told after the one time and by the other, and how many of them had only been picked up again. */
  between(after: number, by: number): Message {
    const [first, end] = [until(this.#times, after), until(this.#times, by)];
    if (first >= end) return NONE;
    const [before, all] = [this.#sum(first), this.#sum(end)];
    return [all[0] - before[0], all[1] - before[1]];
  }

  /** Gives up to `most` of the gains told after `to` and by `by` the time `to`. Returns how many. */
  bringForward(to: number, by: number, most: number): number {
    let [at, moved] = [until(this.#times, to), 0];
    while (moved < most) {
      const [time, message] = [this.#times[at], this.#messages[at]];
      if (time === undefined || !message || time > by) break;
      const [count, again] = message, take = Math.min(count, most - moved), its = Math.min(again, take);
      if (take === count) {
        this.#times.splice(at, 1);
        this.#messages.splice(at, 1);
      } else this.#messages[at] = [count - take, again - its];
      this.add(to, take, its);
      at += 1; // that one lies before this place now. Where only a part of it was taken, this was the last
      moved += take;
    }
    return moved;
  }

  /** Finds the messages, by this time, that told of what went. Returns how many are still on the ground. */
  payBack(went: Gone, by: number): number {
    let left = went.count;
    const end = until(this.#times, Math.min(by, went.at + BACK));
    for (let at = until(this.#times, went.at); at < end; at += 1) {
      const [count, again] = this.#messages[at]!;
      const back = left === 0 ? 0 : partOf({ ...went, count: left }, count - again);
      if (back === 0) continue;
      this.#messages[at] = [count, again + back];
      this.#sumFrom(at);
      left = went.stack ? 0 : Math.max(0, left - back);
    }
    return left;
  }
}
