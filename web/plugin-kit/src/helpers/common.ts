// What several helpers need.
import type { State } from "../messages.js";
import type { PlayerShop, Values } from "../values.js";

/** Adds up and keeps what each step rounds away, as LeafPeek does everywhere: ten times 0.1 is 1. */
export function sum(numbers: Iterable<number>): number {
  let [total, lost] = [0, 0];
  for (const number of numbers) {
    const next = total + number;
    lost += Math.abs(total) >= Math.abs(number) ? total - next + number : number - next + total;
    total = next;
  }
  return lost !== 0 && Number.isFinite(lost) ? total + lost : total;
}

/** To the nearest whole number, and from the middle to the even one. Math.round goes up from there. */
export function rounded(number: number): number {
  const below = Math.floor(number);
  const over = number - below;
  return over < 0.5 || (over === 0.5 && below % 2 === 0) ? below : below + 1;
}

/** Whether two values from JSON are the same, their fields in any order. */
export function equal(one: unknown, other: unknown): boolean {
  if (one === other) return true;
  if (typeof one !== "object" || typeof other !== "object" || one === null || other === null || Array.isArray(one) !== Array.isArray(other)) return false;
  const [fields, others] = [Object.entries(one), other as Record<string, unknown>];
  return fields.length === Object.keys(other).length && fields.every(([name, value]) => Object.hasOwn(other, name) && equal(value, others[name]));
}

/**
 * When this value was last read in a new look at the game, or null when it never was. While the game stands still a browser sends its last picture again: `read_at` then goes on, and
 * this stands still. So a look is new when this has changed. It is on the clock of a state's `time`.
 */
export function lookedAt(state: State, name: keyof Values): number | null {
  const at = state.values[name]?.read_at ?? null;
  const newest = state.new_picture_time ?? null;
  return at !== null && newest !== null && newest < at ? newest : at;
}

/** The player's shop that is in sight, or null. */
export function shopInSight(state: State): PlayerShop | null {
  const shop = state.values.player_shop;
  return shop?.visible ? shop.value : null;
}
