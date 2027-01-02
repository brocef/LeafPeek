// A value as the database holds it. After rust/market/src/field.rs.
//
// SQLite lets a column of numbers hold a text, and a damaged record does: LeafPeek shows a dash for it, and nothing else goes wrong. So what is only passed on is kept as it is.
import { compareTexts } from "./ordered.js";

export type Field = number | string | null;

/** Nothing comes first, then numbers, then texts. */
const sort = (field: Field): number => (field === null ? 0 : typeof field === "number" ? 1 : 2);

/** How SQLite orders what a column can hold: below 0 when the first comes first, above 0 when the other does. Two that are 0 apart are the same. */
export function compareFields(one: Field, other: Field): number {
  if (typeof one === "number" && typeof other === "number") return one - other || 0;
  if (typeof one === "string" && typeof other === "string") return compareTexts(one, other);
  return sort(one) - sort(other);
}

/** The quotient of two whole numbers; null for a division by 0. The version in Rust takes care of numbers above 2^53 too, which the kit's database refuses. */
export const divided = (one: number, other: number): number | null => (other === 0 ? null : one / other);
