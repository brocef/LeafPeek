// When the reader takes its next picture, and whether the computer keeps up. All times are milliseconds on one clock, which the caller reads.
import type { Slow } from "./messages.js";

const REST = 0.5; // of a look's own time, in which no picture is taken after it: so the computer is not kept busy without a pause
const RECENT = 5; // new pictures behind the usual time
const MINUTE = 60_000;
/** The milliseconds from one picture to the next from which a computer is slow, when it stays so for a minute: fewer than 1.5 a second, and than 0.5. */
const FEWER = 1000 / 1.5, TOO_SLOW = 1000 / 0.5;

export function median(list: readonly number[]): number {
  return list.length === 0 ? 0 : [...list].sort((a, b) => a - b)[Math.floor(list.length / 2)];
}

/** The pace of one share. */
export class Pace {
  /** The most pictures a second that the player wants. It may change at any time and holds at once. */
  perSecond = 2;
  /** Told by the time for a new picture, not by counting them: a window that stands still gives few on every computer. */
  slow: Slow | null = null;
  private last = -Infinity; // when the last picture was due
  private free = -Infinity; // no picture is due before this
  private recent: number[] = [];
  private fewerSince: number | null = null;
  private tooSlowSince: number | null = null;

  /** How long until the next picture is due; 0 when it is. */
  wait(now: number): number {
    return Math.max(0, this.last + 1000 / this.perSecond - now, this.free - now);
  }

  /** How long the rest after the last look still takes, whether or not it is the next picture's turn. */
  resting(now: number): number {
    return Math.max(0, this.free - now);
  }

  /** A picture is taken now. The next is counted from when this one was due, so that waiting for one to arrive slows nothing down in the mean;
   * from now, when this one is late by a whole turn. */
  take(now: number): void {
    const turn = 1000 / this.perSecond, due = this.last + turn;
    this.last = now - due < turn ? due : now;
  }

  /** Nothing else ran for a while, so the pictures of that time still wait in the stream, and the first to arrive is the oldest. For so long none is
   * due: they all arrive meanwhile, and the newest is left. */
  rest(milliseconds: number, now: number): void {
    this.free = now + milliseconds;
  }

  /** Something else was done for the page after a look. The rest is as long as for a look, and never shorter than it was. */
  alsoTook(milliseconds: number, now: number): void {
    this.free = Math.max(this.free, now + REST * milliseconds);
  }

  /** A look took so long: at a new picture, or at the last one again, which is often quicker and says nothing of how slow the computer is. */
  took(milliseconds: number, now: number, again: boolean): void {
    this.rest(REST * milliseconds, now);
    if (again) return;
    this.recent = [...this.recent, milliseconds].slice(-RECENT);
    const possible = (1 + REST) * median(this.recent);
    this.fewerSince = possible > Math.max(FEWER, 1000 / this.perSecond) ? (this.fewerSince ?? now) : null;
    this.tooSlowSince = possible > TOO_SLOW ? (this.tooSlowSince ?? now) : null;
    const long = (since: number | null) => since !== null && now - since >= MINUTE;
    this.slow = long(this.tooSlowSince) ? "too slow" : long(this.fewerSince) ? "fewer" : null;
  }
}
