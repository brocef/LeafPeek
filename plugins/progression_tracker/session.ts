// What was gained while a session ran. After rust/tracker/src/session.rs (there until commit 04d1a1ab4). The items are in things.ts. Times are LeafPeek's own, as in an event.
import type { Event, LeafPeek, Presence, RateTracker, Reading, Silence, State, Stretches } from "@leafpeek/plugin-kit";
import type { KeptSession } from "./kept.js";
import { rounded } from "./texts.js";
import { Things } from "./things.js";

/** Seconds without a sign of the player from which on the log tells of it. */
const WORTH_A_LINE = 30;

/** What a session uses of LeafPeek. */
export type Used = Pick<LeafPeek, "helpers" | "items" | "log">;

export class Session {
  /** All that does not count since it was first resumed: pauses by hand ("pause"), the time without the game ("game") and the time without the player ("away"). The length and both rates rest on it. */
  readonly leftOut: Stretches;
  readonly things: Things;
  /** EXP lost in deaths. */
  lost = 0;
  mesos = 0;
  /** null while it is paused, or over. */
  runningSince: number | null = null;

  readonly #leafpeek: Used;
  /** The date, as in the file. */
  readonly #started: string;
  /** Kept from before LeafPeek was started again. */
  #seconds = 0;
  /** When it was first resumed since then. */
  #first: number | null = null;
  /** EXP gained less lost; a misread that is corrected later adds nothing. */
  #net = 0;
  /** When the EXP last fell, and by how much. */
  #fall: { at: number; by: number } | null = null;
  readonly #expRate: RateTracker;
  readonly #mesoRate: RateTracker;
  #resumedAt: number | null = null;
  #pausedAt: number | null = null;
  /** Since it was resumed without one. */
  #waitsForAPicture = false;
  /** Looks for signs of the player while the session runs, unless that is turned off. */
  #presence: Presence | null = null;
  /** When the accepted EXP, and which one, was read as the session was resumed, if it was not up to date, until it is known from when the next gain counts. */
  #oldExp: Reading<number> | null = null;

  /** @param date the time now, as the file has it */
  constructor(leafpeek: Used, date: string) {
    const { Stretches, RateTracker, lookedAt } = leafpeek.helpers;
    this.#leafpeek = leafpeek;
    this.#started = date;
    this.leftOut = new Stretches();
    [this.#expRate, this.#mesoRate] = [new RateTracker({ leftOut: this.leftOut }), new RateTracker({ leftOut: this.leftOut })];
    this.things = new Things(() => leafpeek.items, lookedAt);
  }

  /** A session that was running or paused when the plugin stopped. It is paused, since nobody knows what happened in between. */
  static ofKept(leafpeek: Used, { started, seconds, exp, exp_lost: lost, mesos, items }: KeptSession): Session {
    const session = new Session(leafpeek, started);
    session.#seconds = Math.max(0, seconds);
    session.#net = exp - lost;
    [session.lost, session.mesos] = [lost, mesos];
    session.things.keep(items);
    return session;
  }

  /** All that was gained. */
  get exp(): number {
    return this.#net + this.lost;
  }

  /** `pictures`: whether the game is in sight. No time counts before it is. `oldExp`: the accepted EXP when it is not up to date. The next gain is counted from it, so it began before the click. */
  resume(now: number, oldExp: Reading<number> | null, pictures: boolean): void {
    if (!pictures) this.leftOut.begin("game", now);
    this.leftOut.end("pause", now);
    this.#first ??= now;
    for (const bag of this.things.bags) bag.start = now;
    [this.runningSince, this.#resumedAt, this.#pausedAt, this.#oldExp] = [now, now, null, oldExp];
    [this.#presence, this.#waitsForAPicture] = [this.#watches(now), !pictures];
  }

  #watches(since: number): Presence {
    return new this.#leafpeek.helpers.Presence(since);
  }

  /**
   * What happens to the inventory from now on, until it is seen again, is no gain and no loss. Not part of `pause`: End pauses too, and the inventory shown just after it still counts. `another`: it can be another
   * character's.
   */
  forget(another: boolean): void {
    for (const bag of this.things.bags) bag.forget(another);
  }

  pause(now: number): void {
    if (this.runningSince === null) return;
    this.leftOut.begin("pause", now);
    this.leftOut.end("away", now); // nobody looks for signs in a pause
    [this.runningSince, this.#pausedAt, this.#presence] = [null, now, null];
  }

  /** How long it ran: all the time since it began, but for what is left out. */
  length(now: number): number {
    const first = this.#first;
    return first !== null && now > first ? this.#seconds + now - first - this.leftOut.seconds(first, now) : this.#seconds;
  }

  /** Looks for signs of the player in what was just drawn. `after`: the seconds without one from which on they are away, or null for never. Gives whether they are away and it was not known yet. */
  watch(state: State, after: number | null): boolean {
    if (this.runningSince === null) return false;
    if (after === null) {
      this.leftOut.end("away", state.time);
      this.#presence = null;
      return false;
    }
    const presence = this.#presence ??= this.#watches(state.time); // it was just turned on
    presence.awayAfter = after;
    this.#heard(presence.see(state));
    if (presence.awaySince === null || this.waits()) return false;
    this.leftOut.begin("away", presence.awaySince);
    return true;
  }

  /** A click on a button of the session: the player is there. */
  clicked(now: number): void {
    this.#heard(this.#presence?.sign(now, "a click") ?? null);
  }

  #heard(silence: Silence | null): void {
    if (!silence) return;
    const { start, end, sign, away } = silence;
    if (away) {
      this.leftOut.begin("away", start);
      this.leftOut.end("away", end);
    } else this.leftOut.cancel("away");
    if (end - start > WORTH_A_LINE) this.#leafpeek.log(`no sign of the player for ${rounded(end - start)} s, then ${sign}`);
  }

  /** Whether the session waits for the player to come back. */
  waits(): boolean {
    return this.leftOut.goesOn("away");
  }

  /** A picture taken then: the game is in sight. An event says so too, but a click can come between it and the picture's state. */
  picture(time: number): void {
    const since = this.leftOut.begun("game");
    if (since !== null && time > since) this.leftOut.end("game", time);
    if (!this.#waitsForAPicture || this.#resumedAt === null || time <= this.#resumedAt) return;
    this.#waitsForAPicture = false;
    if (this.#presence) this.#presence = this.#watches(time); // nobody could give a sign before it
  }

  /** The same the other way round, for a session that began after the event, or that no event reached. */
  noPicture(now: number): void {
    this.leftOut.begin("game", now);
  }

  /** The accepted EXP at each drawing. When the old one was read again unchanged, nothing was gained before that reading, so the next gain counts. A different EXP says nothing yet: the event of its gain can still be on its way. */
  expRead(exp: Reading<number>): void {
    if (this.#oldExp && exp.value === this.#oldExp.value && exp.read_at > this.#oldExp.read_at) this.#oldExp = null;
  }

  /** Whether this is the gain counted from the old EXP. Only the first one is. A new stint starts from an EXP of its own. */
  #isOfTheOldExp({ kind, time }: Event): boolean {
    if ((kind !== "exp_progress" && kind !== "stint_started") || !this.#oldExp || time <= this.#oldExp.read_at) return false;
    this.#oldExp = null;
    return true;
  }

  add(event: Event): void {
    const { kind, time, data } = event;
    // Time without the game does not count
    if (kind === "capture_paused" || kind === "game_window_lost") this.leftOut.begin("game", time);
    if (kind === "capture_resumed" || kind === "game_window_found") this.leftOut.end("game", time);
    this.#heard(this.#presence?.hear(event) ?? null); // before its gain is counted, so that this counts in full
    const isOfTheOldExp = this.#isOfTheOldExp(event); // also for an event from before the click: the next gain is counted from its EXP
    // Events can arrive a moment after the button was clicked
    const isTooLate = this.runningSince === null && this.#pausedAt !== null && time > this.#pausedAt;
    if (this.#resumedAt === null || time < this.#resumedAt || isTooLate) return;
    const before = this.exp;
    switch (kind) {
      case "exp_progress": {
        const { amount } = data;
        if (amount === null || isOfTheOldExp) return; // that one was partly gained before the session was resumed
        this.#net += amount;
        if (amount < 0) this.#fall = { at: time, by: -amount };
        break;
      }
      case "died":
      case "death_updated":
        // The fall that was counted just now, from the same picture, was this death's
        if (this.#fall?.at === time) {
          this.lost += this.#fall.by;
          this.#fall = null;
        }
        break;
      case "mesos_gained":
        this.mesos += data.amount;
        this.#mesoRate.add(time, data.amount);
        break;
      case "item_gained":
        this.things.gained(time, data.item, data.count, data.category.toLowerCase(), data.id);
    }
    if (this.exp !== before) this.#expRate.add(time, this.exp - before);
  }

  /** EXP and mesos per hour over the last minutes. They stand still while no time counts. */
  perHour(now: number): [exp: number | null, mesos: number | null] {
    return [this.#expRate.perHour(now), this.#mesoRate.perHour(now)];
  }

  asKept(now: number): KeptSession {
    return { started: this.#started, seconds: rounded(this.length(now)), exp: this.exp, exp_lost: this.lost, mesos: this.mesos, items: this.things.saved() };
  }
}
