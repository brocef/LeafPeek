// items.json as the kit read it until 30 December 2026: all of it at once, into objects. The comparison in items-whole.test.ts holds the kit's own way to it.
import type { Named } from "../src/items.js";
import type { Category, ItemRecord } from "../src/index.js";

interface Line { id: number; name: string; category: Category; sub_category: string; cash?: boolean; one_item?: boolean; npc_price?: number }

const straight = (name: string): string => name.replaceAll("\u2019", "'");

function same<T>(values: readonly (T | null | undefined)[]): T | null {
  const [first = null] = values;
  return values.every((other) => (other ?? null) === first) ? first : null;
}

export function readWhole(text: string): Named {
  const groups = new Map<string, Line[]>();
  for (const line of (JSON.parse(text) as { items: Line[] }).items) {
    const key = `${line.category} ${line.name}`, group = groups.get(key);
    if (group) group.push(line);
    else groups.set(key, [line]);
  }
  const byName = new Map<string, ItemRecord[]>(), byId = new Map<number, ItemRecord>();
  for (const lines of groups.values()) {
    const [{ name, category, sub_category }] = lines as [Line], ids = lines.map(({ id }) => id);
    const item: ItemRecord = {
      name, category, ids, id: ids.length === 1 ? (ids[0] ?? null) : null, sub_category,
      sub_categories: [...new Set(lines.map((line) => line.sub_category))].sort(),
      cash: lines.some((line) => line.cash === true), one_item: lines.every((line) => line.one_item === true), npc_price: same(lines.map((line) => line.npc_price)),
    };
    for (const id of ids) byId.set(id, item);
    byName.set(straight(name), [...(byName.get(straight(name)) ?? []), item]);
  }
  return { allNamed: (name) => byName.get(straight(name)) ?? [], byId: (id) => byId.get(id) };
}
