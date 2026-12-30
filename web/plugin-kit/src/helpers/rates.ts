// The rules are those of rust/helpers/src/rates.rs, and rust/books/helpers.jsonl holds both to the same answers.
import { sum } from "./common.js";
import { Stretches } from "./stretches.js";
import { ofLeafPeek } from "../clocks.js";
import { aNumber, options } from "../words.js";

/**
 * How fast something grows, such as EXP per hour, over the last minutes that count. Time that is left out neither fills those minutes nor empties them: during a pause the rate
 * stands still, and after it the rate goes on from where it stood. To begin anew, make a new one.
 *
 * Times are those of a state or an event (`time`), never `clock.seconds()`, which is another clock.
 */
export class RateTracker {
  /** So many seconds have to count before there is a rate. Over less it says little. */
  static readonly shortest = 30;

  readonly #window: number;
  readonly #leftOut: Stretches;
  readonly #shared: boolean;
  #start: number | null = null;
  #amounts: [time: number, amount: number][] = [];

  /**
   * `minutes`: how far back the rate looks, 10 without it. `leftOut`: the time that does not count, where several rates share it or you need it yourself. The rate then never forgets
   * any of it. Without it the rate has its own, and forgets what it no longer needs.
   */
  constructor(given: { minutes?: number; leftOut?: Stretches } = {}) {
    options(given, ["minutes", "leftOut"], "new RateTracker", "{ minutes: 10 }");
    const { minutes = 10, leftOut } = given;
    if (aNumber(minutes, "the minutes of a RateTracker") <= 0) throw new RangeError("the minutes of a RateTracker have to be more than 0");
    if (leftOut !== undefined && !(leftOut instanceof Stretches)) throw new TypeError("the leftOut of a RateTracker has to be a Stretches: new leafpeek.helpers.Stretches()");
    this.#window = minutes * 60;
    this.#leftOut = leftOut ?? new Stretches();
    this.#shared = leftOut !== undefined;
  }

  /** Takes in an amount. The first one only starts the clock, since nobody knows how long it took to gain. */
  add(time: number, amount: number): void {
    ofLeafPeek(time, "the time, which RateTracker.add takes first,");
    aNumber(amount, "the amount, which RateTracker.add takes second,");
    const last = this.#amounts.at(-1)?.[0] ?? this.#start;
    if (last !== null && time < last) throw new RangeError("RateTracker.add got a time before the last one. It takes the time first and then the amount: add(event.time, event.data.amount)");
    if (this.#start === null) {
      this.#start = time;
      return;
    }
    // Seen from the gain before, and twice the window, since a stretch can be told late: after the gain that ends it, or by up to a window
    const oldest = this.#backFrom(this.#amounts.at(-1)?.[0] ?? this.#start, 2 * this.#window);
    this.#amounts.push([time, amount]);
    const kept = this.#amounts.findIndex(([at]) => at > oldest);
    this.#amounts.splice(0, kept < 0 ? this.#amounts.length : kept);
    if (!this.#shared) this.#leftOut.forget(oldest);
  }

  /** Leaves out a stretch of time that is over. It can be told late, after amounts in it: they still count. */
  skip(start: number, end: number): void {
    this.#leftOut.add(start, end);
  }

  /** The rate at this time, or null while fewer than `RateTracker.shortest` seconds count. */
  perHour(time: number): number | null {
    ofLeafPeek(time, "the time that RateTracker.perHour takes");
    if (this.#start === null) return null;
    const since = Math.max(this.#start, this.#backFrom(time, this.#window));
    const seconds = time - since - this.#leftOut.seconds(since, time);
    if (seconds < RateTracker.shortest) return null;
    return (sum(this.#amounts.filter(([at]) => since < at && at <= time).map(([, amount]) => amount)) * 3600) / seconds;
  }

  /** The time from which on, up to `time`, so many seconds count. */
  #backFrom(time: number, seconds: number): number {
    let since = time - seconds;
    for (const [start, end] of this.#leftOut.all().reverse()) {
      if (end <= since) break;
      since -= Math.max(0, Math.min(end, time) - start);
    }
    return since;
  }
}
