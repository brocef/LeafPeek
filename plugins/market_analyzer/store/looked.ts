// What was read of a piece of equipment, out of its record. After `check` in rust/market/src/store/earlier.rs.
import type { Check, Stat } from "../checks.js";
import { isNumber, isText, isWhole, orNull } from "./before.js";

/** The columns of a check `c` of an item `i`, whose numbers stand in `t`, and what each has to hold. */
export const CHECK = "i.name, i.number as id, c.price, c.per_bundle, t.text as stats, c.left, c.improved, c.gender, c.type, c.read, c.sold";
export interface StoredCheck { name: string; id: number | null; price: number; per_bundle: number; stats: string; left: number; improved: number | null; gender: string | null; type: string | null; read: number; sold: number | null }
export const CHECK_SHAPE = {
  name: isText, id: orNull(isWhole), price: isWhole, per_bundle: isWhole, stats: isText, left: isWhole, improved: orNull(isWhole), gender: orNull(isText), type: orNull(isText), read: isNumber, sold: orNull(isWhole),
};

/** The numbers of a piece as they are stored: each one's name, how much it is, and how much of that scrolls added. null for a text that is none. */
export function statsFrom(text: string): readonly Stat[] | null {
  let list: unknown;
  try {
    list = JSON.parse(text);
  } catch {
    return null;
  }
  const isStat = (one: unknown): one is Stat => Array.isArray(one) && one.length === 3 && isText(one[0]) && isWhole(one[1]) && isWhole(one[2]);
  return Array.isArray(list) && list.every(isStat) ? list : null;
}

/** The check. Where it was hovered and whether it was sold while the shop was open are not stored. null: its numbers are damaged. */
export function checkFrom({ name, id, price, per_bundle: perBundle, stats: text, left, improved, gender, type, read, sold }: StoredCheck): Check | null {
  const stats = statsFrom(text);
  return stats && { name, id, price, perBundle, stats, slots: left, improved, gender, typeShown: type, read, sold: sold !== null && sold !== 0, ended: null, spot: null, soldHere: false };
}
