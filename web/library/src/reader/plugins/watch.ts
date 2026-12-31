// Whether the plugins that run shut in still live (docs/browser-reader.md, "When a plugin goes wrong"). The browser says nothing when their process ends. So the reader asks each plugin's guard once a second.
//
// Silence is a suspicion and no proof: a hidden page on a busy computer gets little time, and then a guard answers late though nothing has ended. So a new guard without a plugin is started beside the silent ones. When it answers three
// times and an old one not once, the old one has ended. It shares their process where that still lives, so it is as slow as they are.

/** Milliseconds between two questions. */
const EVERY = 1000;
/** A look that comes so much later than it should does not count: the reader itself stood still, and answers may still wait to be heard. */
const LATE = 500;
/** So many questions in a row without an answer, and a new guard is started. */
const LEFT_OUT = 2;
/** Milliseconds without an answer after which it is started in any case, however late the looks are. */
const LONGEST_SILENCE = 30_000;
/** How often the new guard has to answer. */
const ROUNDS = 3;
/** Looks for which a new guard has time to answer, at first and at most. After that another takes its place, with twice as long: the process can end with the new one already in it. */
const [FIRST_PATIENCE, LONGEST_PATIENCE] = [3, 30];

export interface Clock {
  /** Milliseconds, and it never goes back. */
  now(): number;
  /** Does something later. What it gives takes that back. */
  after(milliseconds: number, does: () => void): () => void;
}

/** One who can be asked, and whose answers are told to `Watch.answered`. */
export interface Asked {
  ask(): void;
  /** Its guard has answered since the last look. At most once a second. */
  lives(): void;
}

/** What has ended, and for how many milliseconds it had been silent. */
export type Silent<One> = { one: One; since: number }[];

interface Seen {
  /** The question that it was asked last has no answer. */
  waits: boolean;
  leftOut: number;
  answeredAt: number;
  spoke: boolean;
}

interface Trial<One> {
  guard: Asked & { end(): void };
  /** The silent ones that are asked with it. */
  old: Set<One>;
  answers: number;
  /** Looks since it last answered. */
  looks: number;
}

export class Watch<One extends Asked> {
  readonly #clock: Clock;
  readonly #newGuard: (answers: () => void, fails: () => void) => Asked & { end(): void };
  readonly #ended: (silent: Silent<One>) => void;
  readonly #seen = new Map<One, Seen>();
  #trial: Trial<One> | null = null;
  #patience = FIRST_PATIENCE;
  #due = 0;
  #forget: (() => void) | null = null;

  /** @param newGuard starts a guard without a plugin. `fails`: it could not be started
   * @param ended is told of all that ended together, at once. They are watched no more */
  constructor(clock: Clock, newGuard: (answers: () => void, fails: () => void) => Asked & { end(): void }, ended: (silent: Silent<One>) => void) {
    [this.#clock, this.#newGuard, this.#ended] = [clock, newGuard, ended];
  }

  add(one: One): void {
    this.#seen.set(one, { waits: false, leftOut: 0, answeredAt: this.#clock.now(), spoke: false });
    if (this.#forget === null) this.#next();
  }

  remove(one: One): void {
    this.#seen.delete(one);
    this.#clears(one);
    if (this.#seen.size > 0) return;
    this.#forget?.();
    this.#forget = null;
  }

  /** @param last whether it was the answer to the last question */
  answered(one: One, last: boolean): void {
    const seen = this.#seen.get(one);
    if (!seen) return;
    Object.assign(seen, { waits: seen.waits && !last, leftOut: 0, answeredAt: this.#clock.now(), spoke: true });
    this.#clears(one);
  }

  #next(): void {
    this.#due = this.#clock.now() + EVERY;
    this.#forget = this.#clock.after(EVERY, () => this.#look());
  }

  #look(): void {
    const now = this.#clock.now(), counts = now - this.#due <= LATE, live: One[] = [];
    this.#next();
    for (const [one, seen] of this.#seen) {
      if (counts && seen.waits) seen.leftOut += 1;
      if (counts && seen.spoke) live.push(one);
      if (counts) seen.spoke = false;
      seen.waits = true;
      one.ask();
      if (seen.leftOut >= LEFT_OUT || now - seen.answeredAt >= LONGEST_SILENCE) this.#suspects(one);
    }
    if (this.#trial && counts) this.#hurries(this.#trial);
    for (const one of live) one.lives(); // last, since anything can follow from it
  }

  #suspects(one: One): void {
    if (this.#trial) {
      if (this.#trial.answers === 0) this.#trial.old.add(one); // later it would not be asked as often as the new guard
      return;
    }
    const guard = this.#newGuard(() => this.#answers(trial), () => { if (this.#trial === trial) this.#over(); }), trial: Trial<One> = { guard, old: new Set([one]), answers: 0, looks: 0 };
    this.#trial = trial;
    this.#asks(trial);
  }

  /** The silent ones first: so what the new one answers was asked after them. */
  #asks(trial: Trial<One>): void {
    if (trial.answers >= ROUNDS) return this.#judges(trial);
    for (const one of trial.old) one.ask();
    trial.guard.ask();
  }

  #answers(trial: Trial<One>): void {
    if (this.#trial !== trial) return;
    Object.assign(trial, { answers: trial.answers + 1, looks: 0 });
    this.#patience = FIRST_PATIENCE;
    this.#asks(trial);
  }

  #judges({ old }: Trial<One>): void {
    this.#over();
    const now = this.#clock.now(), silent = [...old].map((one) => ({ one, since: now - this.#seen.get(one)!.answeredAt }));
    for (const one of old) this.remove(one);
    this.#ended(silent);
  }

  /** This one lives, or is gone. When no other is silent, nothing has happened. */
  #clears(one: One): void {
    if (this.#trial?.old.delete(one) && this.#trial.old.size === 0) this.#over();
  }

  #hurries(trial: Trial<One>): void {
    if ((trial.looks += 1) <= this.#patience) return;
    this.#patience = Math.min(2 * this.#patience, LONGEST_PATIENCE);
    this.#over(); // the next look starts another
  }

  #over(): void {
    this.#trial?.guard.end();
    this.#trial = null;
  }
}
