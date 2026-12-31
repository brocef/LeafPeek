// What several helpers need.
import type { Reading, State } from "../messages.js";
import { FOR_A_HELPER } from "../missing.js";
import { PANELS_OF_VALUES } from "../panels.js";
import type { PlayerShop, Values } from "../values.js";
import { kindOf, noSuch } from "../words.js";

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

/** A state, for a helper that takes one. */
export function aState(state: State, helper: string): State {
  if (typeof state?.values !== "object" || state.values === null || typeof state.areas !== "object") throw new TypeError(`${helper} takes the whole state that draw gets, and not ${state && typeof state === "object" ? "a part of it" : kindOf(state)}`);
  return state;
}

/** The value of a state that a helper looks at. If the plugin never gets it, the plugin's log says that this helper wants it. */
export function valueFor<Name extends keyof Values>(helper: string, { values }: State, name: Name): Reading<Values[Name]> | undefined {
  if (Object.hasOwn(values, name)) return values[name];
  (values as { [FOR_A_HELPER]?: (name: string, helper: string) => void })[FOR_A_HELPER]?.(name, helper);
  return undefined;
}

/** `lookedAt` for another helper. */
export function lookedAtFor(helper: string, state: State, name: keyof Values): number | null {
  const at = valueFor(helper, state, name)?.read_at ?? null;
  const newest = state.new_picture_time ?? null;
  return at !== null && newest !== null && newest < at ? newest : at;
}

/**
 * When this value was last read in a new look at the game, or null when it never was. While the game stands still a browser sends its last picture again: `read_at` then goes on, and
 * this stands still. So a look is new when this has changed. It is on the clock of a state's `time`.
 */
export function lookedAt(state: State, name: keyof Values): number | null {
  aState(state, "lookedAt");
  if (typeof name !== "string" || !Object.hasOwn(PANELS_OF_VALUES, name)) throw new TypeError(`lookedAt: ${noSuch("value", name, Object.keys(PANELS_OF_VALUES))}`);
  void state.values[name]; // says so where the plugin never gets it
  return lookedAtFor("lookedAt", state, name);
}

/** The player's shop that is in sight, or null. */
export function shopInSight(helper: string, state: State): PlayerShop | null {
  const shop = valueFor(helper, state, "player_shop");
  return shop?.visible ? shop.value : null;
}
