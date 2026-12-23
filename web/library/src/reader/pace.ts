// When the reader takes its next picture, and whether the computer keeps up. All times are milliseconds on one clock, which the caller reads.
import type { Slow } from "./messages.js";

const RECENT = 5; // looks behind the usual time
const REST = 1.5; // times the usual time from one picture to the next, so that the computer is not kept busy without a pause
const MINUTE = 60_000;
/** The milliseconds between two pictures from which a computer is slow, when it stays so for a minute: fewer than 1.5 a second, and than 0.5. */
const FEWER = 1000 / 1.5, TOO_SLOW = 1000 / 0.5;

export function median(list: readonly number[]): number {
  return list.length === 0 ? 0 : [...list].sort((a, b) => a - b)[Math.floor(list.length / 2)];
}

/** The pace of one share. */
export class Pace {
  /** The most pictures a second that the player wants. It may change at any time and holds at once. */
  perSecond = 2;
  private last = -Infinity; // when the last picture was due
  private recent: number[] = [];
  private fewerSince: number | null = null;
  private tooSlowSince: number | null = null;

  /** From one picture to the next. */
  interval(): number {
    return Math.max(1000 / this.perSecond, this.possible());
  }

  /** How long until the next picture is due; 0 when it is. */
  wait(now: number): number {
    return Math.max(0, this.last + this.interval() - now);
  }

  /** A picture is taken now. The next is counted from when this one was due, so that waiting for one to arrive slows nothing down in the mean;
   * from now, when this one is late by a whole turn. */
  take(now: number): void {
    const due = this.last + this.interval();
    this.last = now - due < this.interval() ? due : now;
  }

  /** A look took so long. */
  took(milliseconds: number, now: number): void {
    this.recent = [...this.recent, milliseconds].slice(-RECENT);
    const possible = this.possible();
    this.fewerSince = possible > Math.max(FEWER, 1000 / this.perSecond) ? (this.fewerSince ?? now) : null;
    this.tooSlowSince = possible > TOO_SLOW ? (this.tooSlowSince ?? now) : null;
  }

  /** Told by the time for a look, not by counting them: a window that stands still gives few pictures on every computer. */
  slow(now: number): Slow | null {
    const long = (since: number | null) => since !== null && now - since >= MINUTE;
    return long(this.tooSlowSince) ? "too slow" : long(this.fewerSince) ? "fewer" : null;
  }

  private possible(): number {
    return REST * median(this.recent);
  }
}
