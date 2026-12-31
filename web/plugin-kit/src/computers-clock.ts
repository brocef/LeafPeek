import type { Clock } from "./clock.js";

/** The time on the player's computer. */
export type ComputersClock = Pick<Clock, "seconds" | "date">;

const two = (number: number): string => String(number).padStart(2, "0");

/** This moment, in seconds since 1970, in a zone that is so many minutes ahead of UTC. @internal */
export function dateIn(seconds: number, ahead: number): string {
  const here = new Date((seconds + ahead * 60) * 1000).toISOString().slice(0, 19);
  const zone = Math.abs(ahead);
  return `${here}${ahead < 0 ? "-" : "+"}${two(Math.floor(zone / 60))}:${two(zone % 60)}`;
}

/** @internal */
export const dateOf = (moment: Date): string => dateIn(moment.getTime() / 1000, -moment.getTimezoneOffset());

export const COMPUTERS_CLOCK: ComputersClock = { seconds: () => Date.now() / 1000, date: () => dateOf(new Date()) };
