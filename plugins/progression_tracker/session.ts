// What was gained while a session ran. After rust/tracker/src/session.rs (there until commit 04d1a1ab4). The items are in things.ts. Times are LeafPeek's own, as in an event.
import type { Event, LeafPeek, RateTracker, Reading, State, Stretches } from "@leafpeek/plugin-kit";
import { Fighting, type Sign } from "./fighting.js";
import type { KeptSession } from "./kept.js";
import { rounded } from "./texts.js";
import { Things } from "./things.js";

/** Seconds for which a sign of fighting holds. In 7.7 minutes of hunting the longest time without one was 14.5 seconds, and 23.4 on the way to another map (work item 2027-01-02 on the time while fighting). @internal */
export const HOLDS = 20;
/** Seconds without a sign from which on the log tells of it, so that evenings of play show whether `HOLDS` is right. */
const WORTH_A_LINE = 10;

/** What a session uses of LeafPeek. */
export type Used = Pick<LeafPeek, "helpers" | "items" | "log">;

export class Session {
  /** All that does not count since it was first resumed: pauses by hand ("pause"), the time without the game ("game") and the time without fighting ("idle"). The last is open from each
   * sign of fighting until the next, so the length is always that up to the last sign and never goes back. The length and both rates rest on it. */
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
  /** Looks for signs of fighting, or null where all time counts. */
  #fighting: Fighting | null = null;
  /** The last sign since it was resumed. */
  #sign: number | null = null;
  /** Since when the time runs without a wait. */
  #runsSince: number | null = null;
  /** Gained while the time stood still, so in the sums and not in the numbers per hour. */
  readonly #apart = { exp: 0, mesos: 0 };
  /** Whether some of the time was counted by fighting, and whether some was not. */
  readonly #counted = { fighting: false, otherwise: false };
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
  static ofKept(leafpeek: Used, { started, seconds, exp, exp_lost: lost, mesos, items, time, exp_apart: expApart = 0, mesos_apart: mesosApart = 0 }: KeptSession): Session {
    const session = new Session(leafpeek, started);
    session.#seconds = Math.max(0, seconds);
    session.#net = exp - lost;
    [session.lost, session.mesos] = [lost, mesos];
    session.things.keep(items);
    Object.assign(session.#apart, { exp: expApart, mesos: mesosApart });
    Object.assign(session.#counted, { fighting: time !== undefined, otherwise: time !== "fighting" });
    return session;
  }

  /** All that was gained. */
  get exp(): number {
    return this.#net + this.lost;
  }

  /** `isOnlyFighting`: whether only the time counts in which the player fights. `pictures`: whether the game is in sight. No time counts before it is. `oldExp`: the accepted EXP when it is not up to date. The next gain is counted from it, so it began before the click. */
  resume(now: number, oldExp: Reading<number> | null, pictures: boolean, isOnlyFighting: boolean): void {
    if (!pictures) this.leftOut.begin("game", now);
    this.leftOut.end("idle", now);
    this.leftOut.end("pause", now);
    this.#first ??= now;
    for (const bag of this.things.bags) bag.start = now;
    [this.runningSince, this.#resumedAt, this.#pausedAt, this.#oldExp] = [now, now, null, oldExp];
    [this.#fighting, this.#sign, this.#runsSince] = [null, null, null]; // the time never runs from a sign before a pause to one after it
    if (isOnlyFighting) this.#standsStill(now);
    else this.#counted.otherwise = true;
  }

  /** From here on no time counts until the next sign. */
  #standsStill(now: number): void {
    this.#fighting = new Fighting();
    this.#counted.fighting = true;
    this.leftOut.begin("idle", now);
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
    this.leftOut.begin("pause", now); // "idle" stays open, since a sign from before the click can still be told
    [this.runningSince, this.#pausedAt] = [null, now];
  }

  /** How long it ran: all the time since it began, but for what is left out. */
  length(now: number): number {
    const first = this.#first;
    return first !== null && now > first ? this.#seconds + now - first - this.leftOut.seconds(first, now) : this.#seconds;
  }

  /** Looks for signs of fighting in what was just drawn. `isOnlyFighting`: as in `resume`. The player can change it while the session runs. */
  watch(state: State, isOnlyFighting: boolean): void {
    if (this.runningSince === null) return;
    const { time } = state;
    if (!isOnlyFighting && this.#fighting) {
      // What the last sign still holds for counts, and all from now on
      if (this.waits(time)) this.leftOut.end("idle", time);
      else this.leftOut.cancel("idle");
      [this.#fighting, this.#sign, this.#runsSince, this.#counted.otherwise] = [null, null, null, true];
    } else if (isOnlyFighting && !this.#fighting) {
      this.#standsStill(time);
      [this.#sign, this.#runsSince] = [time, time]; // the time ran until now
    }
    const sign = this.#fighting?.see(state);
    if (sign) this.#fights(sign);
  }

  /** The time between two signs counts where it is no longer than `HOLDS`, and no other time does. */
  #fights({ at, from, words }: Sign): void {
    const last = this.#sign, resumed = this.#resumedAt;
    // One can be told after a newer one, and after a click that it came before
    if (resumed === null || at < resumed || (last !== null && at <= last) || (this.runningSince === null && this.#pausedAt !== null && at > this.#pausedAt)) return;
    const begins = Math.max(from, resumed), silence = last === null ? null : begins - last;
    if (silence !== null && silence <= HOLDS) this.leftOut.cancel("idle");
    else {
      this.leftOut.end("idle", begins);
      this.#runsSince = begins;
      for (const rate of [this.#expRate, this.#mesoRate]) rate.add(begins, 0); // starts its clock
    }
    this.leftOut.begin("idle", at);
    this.#sign = at;
    if (silence !== null && silence > WORTH_A_LINE) this.#leafpeek.log(`no sign of fighting for ${rounded(silence)} s, then ${words}`);
  }

  /** Whether the time ran then, as far as is known yet: since the last sign for as long as that holds. */
  #runsAt(time: number): boolean {
    return this.#sign !== null && this.#runsSince !== null && time >= this.#runsSince && time - this.#sign <= HOLDS;
  }

  /** Whether the time ran throughout while the gain of this sign can have come. Else a rate would have the gain without its time. */
  #ranFor({ at, readAt }: Sign): boolean {
    return this.#runsSince !== null && this.#runsSince <= readAt && this.#runsSince < at;
  }

  /** Whether the session waits for a fight. */
  waits(now: number): boolean {
    return this.#fighting !== null && this.runningSince !== null && (this.#sign === null || now - this.#sign > HOLDS);
  }

  /** Since when the time stands still for a pause or without the game, or null. */
  get isHeldSince(): number | null {
    const held = [this.leftOut.begun("pause"), this.leftOut.begun("game")].filter((time) => time !== null);
    return held.length > 0 ? Math.min(...held) : null;
  }

  /** A picture taken then: the game is in sight. An event says so too, but a click can come between it and the picture's state. */
  picture(time: number): void {
    const since = this.leftOut.begun("game");
    if (since !== null && time > since) this.#gameIsBack(time);
  }

  /** What fell or rose while it was gone is no sign. */
  #gameIsBack(time: number): void {
    this.leftOut.end("game", time);
    if (this.#fighting) this.#fighting = new Fighting();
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
    if (kind === "capture_resumed" || kind === "game_window_found") this.#gameIsBack(time);
    const sign = this.#fighting?.hear(event) ?? null;
    const isOfTheOldExp = this.#isOfTheOldExp(event); // also for an event from before the click: the next gain is counted from its EXP
    if (sign) this.#fights(isOfTheOldExp ? { ...sign, from: sign.at } : sign); // before its gain is counted, which goes by whether the time ran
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
        if (this.#fighting && !this.#runsAt(time)) this.#apart.mesos += data.amount;
        else this.#mesoRate.add(time, data.amount);
        break;
      case "item_gained":
        this.things.gained(time, data.item, data.count, data.category.toLowerCase(), data.id);
    }
    if (sign && !this.#ranFor(sign)) this.#apart.exp += this.exp - before;
    else if (this.exp !== before) this.#expRate.add(time, this.exp - before);
  }

  /** What of the sums was gained in time that counts. */
  get inItsTime(): readonly [exp: number, mesos: number] {
    return [this.exp - this.#apart.exp, this.mesos - this.#apart.mesos];
  }

  /** EXP and mesos per hour over the last minutes. They stand still while no time counts. */
  perHour(now: number): [exp: number | null, mesos: number | null] {
    return [this.#expRate.perHour(now), this.#mesoRate.perHour(now)];
  }

  asKept(now: number): KeptSession {
    const { exp, mesos } = this.#apart, { fighting, otherwise } = this.#counted;
    return {
      started: this.#started, seconds: rounded(this.length(now)), exp: this.exp, exp_lost: this.lost, mesos: this.mesos, items: this.things.saved(),
      ...(fighting && { time: otherwise ? "mixed" : "fighting" }), ...(exp !== 0 && { exp_apart: exp }), ...(mesos !== 0 && { mesos_apart: mesos }),
    };
  }
}
