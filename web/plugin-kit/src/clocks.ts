// The two clocks: LeafPeek's own, by which states and events are timed and which begins near 0 when LeafPeek starts, and the computer's, in seconds since 1970. A time of the wrong one gives a wrong answer and no error by itself.
import type { ComputersClock } from "./computers-clock.js";
import { own } from "./fields.js";
import { FORMATS, type Formats } from "./format.js";
import { LIMITS } from "./limits.js";
import { aNumber, aText, aWhole, kindOf } from "./words.js";

/** Between the two: LeafPeek's clock reaches it after 31 years, and the computer's passed it in 2001. */
const BETWEEN = 1e9;

/** Said of a time after the year 9999 in seconds, which is one of today in milliseconds. */
const MILLISECONDS = "is in milliseconds, as Date.now() gives it. LeafPeek has every time in seconds";
const inMilliseconds = (time: number): boolean => time > LIMITS.latest_time;

/** A time of LeafPeek's clock, for a helper. The helpers know no computer's clock, so this goes by the size alone. */
export function ofLeafPeek(time: unknown, place: string): number {
  if (typeof time !== "number" || !Number.isFinite(time)) throw new TypeError(`${place} has to be a time in seconds, such as a state's or an event's "time", and not ${kindOf(time)}`);
  if (inMilliseconds(time)) throw new RangeError(`${place} ${MILLISECONDS}, and a helper takes a state's or an event's "time"`);
  if (time >= BETWEEN) throw new RangeError(`${place} is a time since 1970. A helper takes a state's or an event's "time", which is on another clock than clock.seconds()`);
  return time;
}

/**
 * What a running plugin knows of the clocks. It refuses a time of the wrong one only where the two are far apart. In LeafPeek they always are. In an answer book both can say the same, and then no time is wrong.
 */
export class Clocks {
  /** The computer's clock less LeafPeek's. */
  #ahead: number | undefined;

  constructor(private readonly computers: ComputersClock) {}

  /** Takes in the time of an event. */
  event(time: number): void {
    this.#ahead ??= this.computers.seconds() - time;
  }

  /** Takes in the time of a state. */
  state(time: number): void {
    const ahead = this.computers.seconds() - time;
    // The same moment has to stay the same from one drawing to the next, though a message takes now longer, now shorter. A second is no such thing: the computer slept, or its clock was set
    if (this.#ahead === undefined || Math.abs(ahead - this.#ahead) >= 1) this.#ahead = ahead;
  }

  secondsOf(time: number): number {
    aNumber(time, "the time that clock.secondsOf takes");
    if (inMilliseconds(time)) throw new RangeError(`the time that clock.secondsOf takes ${MILLISECONDS}. For the time now take clock.seconds()`);
    if (this.#ahead === undefined) throw new Error("clock.secondsOf is of a time that LeafPeek told, and nothing has come from it yet");
    if (time >= BETWEEN && this.computers.seconds() - this.#ahead < BETWEEN) throw new RangeError("clock.secondsOf takes a time of LeafPeek's own clock, such as a state's or an event's \"time\". This one is in seconds since 1970 already");
    return time + this.#ahead;
  }

  /** Refuses a time in seconds since 1970 where one of LeafPeek's own clock is needed. */
  refuseDate(time: number, place: string): void {
    aNumber(time, place);
    if (inMilliseconds(time)) throw new RangeError(`${place} ${MILLISECONDS}, and a helper takes the "read_at" of a value or the "time" of a state`);
    if (time >= BETWEEN && this.#ahead !== undefined && this.computers.seconds() - this.#ahead < BETWEEN) throw new RangeError(`${place} is one since 1970. A helper takes the "read_at" of a value or the "time" of a state, which are on another clock than clock.seconds()`);
  }

  /** Why this cannot be a time in seconds since 1970, or undefined. */
  noDate(time: number): string | undefined {
    if (inMilliseconds(time)) return `${MILLISECONDS}. Take clock.seconds(), or divide it by 1000`;
    if (time >= BETWEEN || this.computers.seconds() < BETWEEN) return undefined;
    return "is a time of LeafPeek's own clock, and has to be in seconds since 1970. Write clock.secondsOf(…) around it, as in clock.secondsOf(event.time)";
  }

  /** The formats for this plugin, which refuse what they would write wrongly. */
  formats(): Formats {
    const { number, price, exactPrice, priceRange, age, clock } = FORMATS;
    return own<Formats>("leafpeek.format", {
      number: (given, decimals = 0) => number(aNumber(given, "what format.number takes"), aWhole(decimals, "the decimals of format.number", 0)),
      price: (mesos, approx) => price(aNumber(mesos, "what format.price takes"), approx),
      exactPrice: (mesos) => exactPrice(aNumber(mesos, "what format.exactPrice takes")),
      priceRange: (low, high, approx) => {
        if (aNumber(low, "the first price of format.priceRange") > aNumber(high, "the second price of format.priceRange")) throw new RangeError("format.priceRange takes the lower price first");
        return priceRange(low, high, approx);
      },
      age: (seconds) => {
        if (Math.abs(aNumber(seconds, "what format.age takes")) >= BETWEEN && this.computers.seconds() >= BETWEEN) {
          throw new RangeError("format.age takes how many seconds ago it was, both times from one clock: state.time - event.time");
        }
        return age(seconds);
      },
      clock: (time, zone) => {
        const why = this.noDate(aNumber(time, "what format.clock takes"));
        if (why !== undefined) throw new RangeError(`what format.clock takes ${why}`);
        return clock(time, zone === undefined ? undefined : aText(zone, "the zone of format.clock"));
      },
    });
  }
}
