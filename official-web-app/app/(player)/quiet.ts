// Whether a reader that says nothing is told to the player. A healthy one speaks about once a second, also when the picture stays the same.

// In milliseconds.
const LONG = 20_000;
const STOOD_STILL = 2000; // between two looks, which are a second apart
/** Looks after the page stood still, before a silence counts: the reader stood still too, and its first word is still on the way. */
const GOOD_LOOKS = 3;

export class Quiet {
  #last: number;
  #good = GOOD_LOOKS;

  /** @param now when it begins: the computer can sleep before the first look too */
  constructor(now: number) {
    this.#last = now;
  }

  /** Looks once a second: `now` is the time, and `silent` for how many milliseconds the reader has said nothing. Gives whether that is told. */
  look(now: number, silent: number): boolean {
    this.#good = now - this.#last > STOOD_STILL ? 0 : this.#good + 1;
    this.#last = now;
    return this.#good >= GOOD_LOOKS && silent >= LONG;
  }
}
