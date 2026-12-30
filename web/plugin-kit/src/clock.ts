/** The time on the player's computer. */
export interface Clock {
  /** Seconds since 1970. */
  seconds(): number;
  /** The date and time with its zone, to the second, such as "2026-12-29T19:58:07-05:00". */
  date(): string;
}

const two = (number: number): string => String(number).padStart(2, "0");

/** @internal */
export function dateOf(moment: Date): string {
  const ahead = -moment.getTimezoneOffset();
  const here = new Date(moment.getTime() + ahead * 60_000).toISOString().slice(0, 19);
  const zone = Math.abs(ahead);
  return `${here}${ahead < 0 ? "-" : "+"}${two(Math.floor(zone / 60))}:${two(zone % 60)}`;
}

export const COMPUTERS_CLOCK: Clock = { seconds: () => Date.now() / 1000, date: () => dateOf(new Date()) };
