/** The time on the player's computer. */
export interface ComputersClock {
  /** Seconds since 1970. */
  seconds(): number;
  /** The date and time with its zone, to the second, such as "2026-12-29T19:58:07-05:00". */
  date(): string;
}

/** The clocks that a plugin has. LeafPeek's own, by which states and events are timed, is another one than the computer's. */
export interface Clock extends ComputersClock {
  /** The seconds since 1970 of a state's or an event's `time` or of a value's `read_at`, as a `time` in a drawing needs them: `{ time: leafpeek.clock.secondsOf(event.time) }`. */
  secondsOf(time: number): number;
}
