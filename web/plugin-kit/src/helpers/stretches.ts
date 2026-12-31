// The rules are those of rust/helpers/src/stretches.rs, and rust/books/helpers.jsonl holds both to the same answers.
import { ofLeafPeek } from "../clocks.js";
import { aText } from "../words.js";
import { sum } from "./common.js";

/** A stretch of time, in seconds. */
export type Stretch = [start: number, end: number];

const aReason = (reason: string, method: string): string => aText(reason, `the reason, which Stretches.${method} takes first, such as "pause",`);

/**
 * Time that does not count, such as a pause or the time while the game was minimised. Each second is left out once, whatever it is left out for: stretches that touch or overlap
 * become one.
 *
 * Times are those of a state or an event (`time`), never `clock.seconds()`, which is another clock.
 */
export class Stretches {
  /** In order of time, and none touches another. */
  #closed: Stretch[] = [];
  /** Those that go on, by their reason, with their beginnings. */
  readonly #open = new Map<string, number>();

  /** Since when no time counts, or null while it does. */
  get since(): number | null {
    return this.#open.size > 0 ? Math.min(...this.#open.values()) : null;
  }

  /** Since when the stretch with this reason goes on, or null. */
  begun(reason: string): number | null {
    return this.#open.get(aReason(reason, "begun")) ?? null;
  }

  goesOn(reason: string): boolean {
    return this.#open.has(aReason(reason, "goesOn"));
  }

  /** Leaves out a stretch that is over. It can be told late. */
  add(start: number, end: number): void {
    ofLeafPeek(start, "the start, which Stretches.add takes first,");
    ofLeafPeek(end, "the end, which Stretches.add takes second,");
    if (end <= start) return;
    const touches = ([its, last]: Stretch): boolean => its <= end && last >= start;
    const touching = this.#closed.filter(touches);
    const joined: Stretch = [Math.min(start, ...touching.map(([its]) => its)), Math.max(end, ...touching.map(([, last]) => last))];
    this.#closed = [...this.#closed.filter((one) => !touches(one)), joined].sort(([one], [other]) => one - other);
  }

  /** From here on no time counts, until `end` with the same reason. A second beginning changes nothing. */
  begin(reason: string, time: number): void {
    aReason(reason, "begin");
    ofLeafPeek(time, "the time, which Stretches.begin takes second,");
    if (!this.#open.has(reason)) this.#open.set(reason, time);
  }

  /** The stretch with this reason is over. Time counts again once no other reason is open. */
  end(reason: string, time: number): void {
    const start = this.#open.get(aReason(reason, "end"));
    ofLeafPeek(time, "the time, which Stretches.end takes second,");
    if (start === undefined) return;
    this.#open.delete(reason);
    this.add(start, time);
  }

  /** The stretch with this reason was none: its time counts after all. */
  cancel(reason: string): void {
    this.#open.delete(aReason(reason, "cancel"));
  }

  /** Drops the stretches that were over by then, so that a long evening does not collect them. */
  forget(before: number): void {
    ofLeafPeek(before, "the time that Stretches.forget takes");
    this.#closed = this.#closed.filter(([, end]) => end > before);
  }

  /** All of them in order of time. One that goes on ends at `Infinity`. */
  all(): Stretch[] {
    const { since } = this;
    const copied = this.#closed.map(([start, end]): Stretch => [start, end]);
    if (since === null) return copied;
    const later = copied.filter(([, end]) => end >= since);
    return [...copied.filter(([, end]) => end < since), [Math.min(since, ...later.map(([start]) => start)), Infinity]];
  }

  /** How many seconds between these two times are left out. */
  seconds(start: number, end: number): number {
    ofLeafPeek(start, "the start, which Stretches.seconds takes first,");
    ofLeafPeek(end, "the end, which Stretches.seconds takes second,");
    return sum(this.all().map(([first, last]) => Math.max(0, Math.min(last, end) - Math.max(first, start))));
  }
}
