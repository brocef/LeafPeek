// Whether an item has a name, whole or shortened by the game, as `known` in rust/reader/src/tables/items.rs says it.
import { readFileSync } from "node:fs";

const { items } = JSON.parse(readFileSync(new URL("../../../leafpeek/tables/items.json", import.meta.url), "utf8")) as { items: { name: string }[] };
const straight = (name: string): string => name.replaceAll("\u2019", "'");
const names = new Set(items.map(({ name }) => straight(name)));

export function isItem(name: string): boolean {
  const shown = straight(name);
  return names.has(shown) || (shown.endsWith("...") && [...names].some((one) => one.startsWith(shown.slice(0, -3))));
}
