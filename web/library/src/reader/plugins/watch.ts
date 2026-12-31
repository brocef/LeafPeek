// Whether the plugins that run shut in still live (docs/browser-reader.md, "When a plugin goes wrong"). The browser says nothing when their process ends. So the reader asks each plugin's guard once a second.
//
// Silence is a suspicion and no proof: a hidden page on a busy computer gets little time, and then a guard answers late though nothing has ended. So a new guard without a plugin is started beside the silent ones. When it answers three
// times, a second apart, and an old one not once, the old one has ended. It shares their process where that still lives, so it is as slow as they are. The second between leaves time to an old one that is slow by itself alone.
//
// When new guards do not answer either, nobody can tell what has ended: the frame's file may be gone, or the page's policy forbids it. After several of them the plugin counts as one that could not be loaded.
//
// That takes more than a minute. So long before it the player is told that a frame does not seem to start. This goes by the looks as well, and ends nothing: a wrong guess is a sentence that goes again.

/** Milliseconds between two questions. */
const EVERY = 1000;
/** A look that comes so much later than it should does not count: the reader itself stood still, and answers may still wait to be heard. */
const LATE = 500;
/** So many questions in a row without an answer, and a new guard is started. */
const LEFT_OUT = 2;
/** Milliseconds without an answer after which it is started in any case, and after which one that does not answer is replaced, however late the looks are. */
const LONGEST_SILENCE = 30_000;
/** How often the new guard has to answer. It is asked with a look, right after the old ones.
 *
 * It is what a plugin that lives has against being ended with others. Tried with one that stands still once, at some moment up to 3 seconds after two others have ended: for 3.5 seconds none of 2,440 was ended, for 4 seconds 182. */
const ROUNDS = 3;
/** Looks for which a new guard has time to answer, at first and at most. After that another takes its place, with twice as long: the process can end with the new one already in it. One that cannot be loaded uses up the same time, so that the
 * site is not asked for its files every second. */
const [FIRST_PATIENCE, LONGEST_PATIENCE] = [3, 30];
/** After so many new guards in a row without an answer it is given up: for a plugin whose guard has never answered, or when the new ones cannot be loaded, after more than a minute, and else after about four. Under a very heavy load a check took up to four. */
const [FEW_GUARDS, GUARDS] = [5, 10];
/** After so many looks that were on time a frame that the browser is done with, and that has not said "ready", does not seem to start. The two come within milliseconds of each other. */
const STARTS_WITHIN = 5;
/** The same for a frame of which the browser has said nothing at all. Firefox and WebKit say nothing when the connection breaks, and no browser does while the site is slow to give out the file. So this is longer. */
const LOADS_WITHIN = 15;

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
  /** Its frame does not seem to start, or does so after all. The second only after the first. */
  unstarted?(is: boolean): void;
}

/** What has ended, and for how many milliseconds it had been silent. */
export type Silent<One> = { one: One; since: number }[];

interface Seen {
  /** The question that it was asked last has no answer. */
  waits: boolean;
  leftOut: number;
  answeredAt: number;
  spoke: boolean;
  everSpoke: boolean;
  /** So many new guards beside it did not answer either. */
  guards: number;
  /** Its frame runs. */
  runs: boolean;
  /** Looks on time without that which are left until it does not seem to start. */
  left: number;
}

interface Trial<One> {
  guard: Asked & { end(): void };
  /** The silent ones that are asked with it. */
  old: Set<One>;
  answers: number;
  began: number;
  /** It has answered the last question, and the next look asks the next. */
  goesOn: boolean;
  /** Looks since it last answered or was started, and when that was. */
  looks: number;
  since: number;
  /** Why it could not be started. */
  why: string;
}

type NewGuard = (answers: () => void, fails: (why: string) => void) => Asked & { end(): void };

export class Watch<One extends Asked> {
  readonly #clock: Clock;
  readonly #newGuard: NewGuard;
  readonly #ended: (silent: Silent<One>) => void;
  readonly #givenUp: (ones: One[], why: string) => void;
  readonly #seen = new Map<One, Seen>();
  #trial: Trial<One> | null = null;
  #patience = FIRST_PATIENCE;
  #due = 0;
  #forget: (() => void) | null = null;

  /** @param newGuard starts a guard without a plugin. `fails`: it could not be started, and why
   * @param ended is told of all that ended together, at once. They are watched no more
   * @param givenUp is told of those that nobody can judge: no new guard answers either. `why` is empty where nobody said why. They are watched no more */
  constructor(clock: Clock, newGuard: NewGuard, ended: (silent: Silent<One>) => void, givenUp: (ones: One[], why: string) => void) {
    [this.#clock, this.#newGuard, this.#ended, this.#givenUp] = [clock, newGuard, ended, givenUp];
  }

  add(one: One): void {
    this.#seen.set(one, { waits: false, leftOut: 0, answeredAt: this.#clock.now(), spoke: false, everSpoke: false, guards: 0, runs: false, left: LOADS_WITHIN });
    if (this.#forget === null) this.#next();
  }

  remove(one: One): void {
    this.#seen.delete(one);
    this.#clears(one);
    if (this.#seen.size > 0) return;
    this.#forget?.();
    this.#forget = null;
  }

  /** The browser is done with its frame, whether it shows it or not. */
  loaded(one: One): void {
    const seen = this.#seen.get(one);
    if (seen && !seen.runs && seen.left > 0) seen.left = STARTS_WITHIN;
  }

  /** Its frame runs. What its guard and the plugin make of that is another matter. */
  runs(one: One): void {
    const seen = this.#seen.get(one);
    if (!seen || seen.runs) return;
    seen.runs = true;
    if (seen.left === 0) one.unstarted?.(false);
  }

  /** @param last whether it was the answer to the last question */
  answered(one: One, last: boolean): void {
    const seen = this.#seen.get(one);
    if (!seen) return;
    Object.assign(seen, { waits: seen.waits && !last, leftOut: 0, answeredAt: this.#clock.now(), spoke: true, everSpoke: true, guards: 0 });
    this.#clears(one);
    this.runs(one);
  }

  #next(): void {
    this.#due = this.#clock.now() + EVERY;
    this.#forget = this.#clock.after(EVERY, () => this.#look());
  }

  #look(): void {
    const now = this.#clock.now(), counts = now - this.#due <= LATE, live: One[] = [], silent: One[] = [], unstarted: One[] = [];
    this.#next();
    for (const [one, seen] of this.#seen) {
      if (counts && seen.waits) seen.leftOut += 1;
      if (counts && seen.spoke) live.push(one);
      if (counts) seen.spoke = false;
      if (counts && !seen.runs && seen.left > 0 && (seen.left -= 1) === 0) unstarted.push(one);
      seen.waits = true;
      one.ask();
      if (seen.leftOut >= LEFT_OUT || now - seen.answeredAt >= LONGEST_SILENCE) silent.push(one);
    }
    if (this.#trial) this.#goesOn(this.#trial, silent, now, counts);
    else if (silent.length > 0) this.#begins(silent, now);
    for (const one of live) one.lives(); // last, since anything can follow from it
    for (const one of unstarted) if (this.#seen.get(one)?.runs === false) one.unstarted?.(true); // and some of it may have been its end
  }

  #begins(silent: One[], now: number): void {
    const guard = this.#newGuard(() => this.#answers(trial), (why) => { trial.why = why; trial.guard.end(); });
    const trial: Trial<One> = { guard, old: new Set(silent), answers: 0, began: now, goesOn: false, looks: 1, since: now, why: "" };
    this.#trial = trial;
    guard.ask();
  }

  /** The old ones have been asked in this look already. So what the new one answers was asked after them. */
  #goesOn(trial: Trial<One>, silent: One[], now: number, counts: boolean): void {
    // What ends together does not fall silent together: one that had just answered a question does so a look later. It is judged with the others, and as strictly: the new guard answers three times more. Otherwise it would get a trial of
    // its own after theirs, three seconds later. One that has answered since the beginning waits for the next trial, so nobody can put this one off again and again: who has not answered
    // since then joins with the second look that counts at the latest, and so the verdict comes at most two seconds later, however many there are.
    for (const one of silent) {
      if (trial.old.has(one) || (trial.answers > 0 && this.#seen.get(one)!.answeredAt >= trial.began)) continue;
      trial.old.add(one);
      trial.answers = 0;
    }
    if (trial.goesOn) {
      trial.goesOn = false;
      return trial.guard.ask();
    }
    if (counts) trial.looks += 1;
    if (trial.looks > this.#patience || now - trial.since >= LONGEST_SILENCE) this.#replaces(trial); // the next look starts another
  }

  #answers(trial: Trial<One>): void {
    if (this.#trial !== trial || trial.goesOn) return;
    Object.assign(trial, { answers: trial.answers + 1, goesOn: true, looks: 1, since: this.#clock.now() });
    this.#patience = FIRST_PATIENCE;
    if (trial.answers >= ROUNDS) this.#judges(trial);
  }

  /** It did not answer, or could not be started. */
  #replaces({ old, why }: Trial<One>): void {
    this.#patience = Math.min(2 * this.#patience, LONGEST_PATIENCE);
    this.#over();
    const lost = [...old].filter((one) => {
      const seen = this.#seen.get(one)!;
      return (seen.guards += 1) >= (seen.everSpoke && why === "" ? GUARDS : FEW_GUARDS);
    });
    for (const one of lost) this.remove(one);
    if (lost.length > 0) this.#givenUp(lost, why);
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

  #over(): void {
    this.#trial?.guard.end();
    this.#trial = null;
  }
}
