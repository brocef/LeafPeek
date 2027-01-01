// How the Tracker writes numbers and lengths of time. The rules are those of rust/tracker/src/texts.rs (there until commit 04d1a1ab4): a half goes to the even neighbour, where toFixed and Math.round go elsewhere.

/** To the nearest whole number, and halves to the even one. Never -0. */
export function rounded(number: number): number {
  const below = Math.floor(number), over = number - below;
  return (over < 0.5 || (over === 0.5 && below % 2 === 0) ? below : below + 1) + 0;
}

/** How often `of`, which is above 0, goes into the number, and what is left: down also below 0. */
function divided(number: number, of: number): [times: number, rest: number] {
  const over = number % of, rest = over < 0 ? over + of : over;
  return [Math.round((number - rest) / of), rest];
}

const two = (number: number): string => String(number).padStart(2, "0");

/** "1 h 05 min", and below an hour "5 min 09 s". */
export function duration(seconds: number): string {
  const [minutes, rest] = divided(seconds, 60);
  if (minutes < 60) return `${minutes} min ${two(Math.trunc(rest))} s`;
  return `${Math.floor(minutes / 60)} h ${two(minutes % 60)} min`;
}

/** The same without the seconds, which on the card would change all the time in the first hour. */
export const inMinutes = (seconds: number): string => (seconds >= 3600 ? duration(seconds) : `${divided(seconds, 60)[0]} min`);

/** A whole number with a comma after each three digits. */
export const grouped = (number: number): string => String(number).replace(/\B(?=(\d{3})+$)/g, ",");

/** The same for any number, rounded to a whole one. What was below 0 keeps its sign, also as "-0". */
export function groupedWhole(number: number): string {
  const isBelow = number < 0 || Object.is(number, -0);
  return `${isBelow ? "-" : ""}${grouped(Math.abs(rounded(number)))}`;
}
