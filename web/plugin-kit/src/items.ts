// The game's items, as the readers know them. The rules are those of rust/reader/src/tables/items.rs and icons.rs.
import { RECORDS } from "./fields.js";
import { aText, aWhole, oneOf } from "./words.js";

export type Category = "Equip" | "Use" | "Setup" | "Etc" | "Cash";
const CATEGORIES: readonly Category[] = ["Equip", "Use", "Setup", "Etc", "Cash"];

/** A tab of the inventory, as `state.values.inventory` has it. */
export type Tab = "equip" | "use" | "setup" | "etc" | "cash" | "deco";
const TABS: readonly Tab[] = ["equip", "use", "setup", "etc", "cash", "deco"];

/** Every item of the game with one name in one category. Several IDs can share a name: the male and female versions of a hat, or two potions. */
export interface ItemRecord {
  readonly name: string;
  readonly category: Category;
  readonly ids: readonly number[];
  /** The game's ID, or null when several items have this name. */
  readonly id: number | null;
  /** The first ID's, when several share the name. */
  readonly sub_category: string;
  /** Every ID's, sorted. */
  readonly sub_categories: readonly string[];
  /** Whether any of its IDs is sold in the Cash Shop. */
  readonly cash: boolean;
  /** Whether what is known of its several IDs is the same in everything. Never for equipment. */
  readonly one_item: boolean;
  /** What an NPC shop pays for one, in mesos. null where that is not known, or not the same for all of its IDs. */
  readonly npc_price: number | null;
}

/** The game's items. A name can have a curly apostrophe or a straight one. */
export interface ItemsTable {
  byId(id: number): ItemRecord | null;
  /** The item with this full name, or null when there is none or when it is in several categories. `category`: look in this one alone. */
  named(name: string, category?: Category | null): ItemRecord | null;
  /** The items with this full name, one for each category that has it. */
  allNamed(name: string): readonly ItemRecord[];
  /** Whether more than one of the game's items has this full name, so that the name alone does not say which it is. */
  several(name: string): boolean;
  /** What an NPC shop pays for one item of this full name, in mesos. null where it is not known, and where items of the name differ in it. */
  npcPrice(name: string): number | null;
  /** The names that an item can have which LeafPeek knew by its picture as this one, in this tab of the inventory: its own among them, sorted. Empty when the picture tells which it is. `tab` is that of `state.values.inventory`; without it any item counts. */
  lookAlikes(name: string, tab?: Tab | null): readonly string[];
  /** Whether LeafPeek knows this item's picture. One that it does not know stays without a name in the inventory. */
  pictureKnown(name: string): boolean;
  /** The name with straight apostrophes, as names are compared. */
  straight(name: string): string;
}

/** One line of items.json. */
interface Line {
  id: number;
  name: string;
  category: Category;
  sub_category: string;
  cash?: boolean;
  one_item?: boolean;
  npc_price?: number;
}

/** items.json alone, which the equipment needs too. @internal */
export interface Named {
  allNamed(name: string): readonly ItemRecord[];
  byId(id: number): ItemRecord | undefined;
}

export function straight(name: string): string {
  // Such as the name of a slot that LeafPeek could not read
  return aText(name, "a name").replaceAll("\u2019", "'");
}

/** The value that all of them have, or null. */
function same<T>(values: readonly (T | null | undefined)[]): T | null {
  const [first = null] = values;
  return values.every((other) => (other ?? null) === first) ? first : null;
}

/** Items of one name in one category, as one record. Frozen: two plugins of one test have the same ones. */
function recordOf(lines: readonly Line[]): ItemRecord {
  const [{ name, category, sub_category }] = lines as readonly [Line], ids = lines.map(({ id }) => id);
  return Object.freeze(RECORDS.item.alone({
    name,
    category,
    ids: Object.freeze(ids),
    id: ids.length === 1 ? (ids[0] ?? null) : null,
    sub_category,
    sub_categories: Object.freeze([...new Set(lines.map((line) => line.sub_category))].sort()),
    cash: lines.some((line) => line.cash === true),
    one_item: lines.every((line) => line.one_item === true),
    npc_price: same(lines.map((line) => line.npc_price)),
  }));
}

const [ITEM, NAME] = ['\n  {"id": ', '"name": "'];
const [QUOTE, BACKSLASH, CURLY, STRAIGHT] = [34, 92, 0x2019, 39];
const mixed = (sum: number, letter: number): number => (Math.imul(sum, 31) + (letter === CURLY ? STRAIGHT : letter)) | 0;
function sumOf(name: string): number {
  let sum = 0;
  for (let at = 0; at < name.length; at += 1) sum = mixed(sum, name.charCodeAt(at));
  return sum;
}

/**
 * Finds items in the text of items.json, which has one on each line. Only where each line begins, its ID and a checksum of its name are kept for all of them; an item is read when somebody asks for it. All of them as
 * objects took each plugin more than 10 MB, of which it uses a few.
 * @internal
 */
export function namedItems(text: string): Named {
  let count = 0;
  for (let at = text.indexOf(ITEM); at >= 0; at = text.indexOf(ITEM, at + 1)) count += 1;
  const [starts, ids, sums] = [new Int32Array(count), new Int32Array(count), new Int32Array(count)];
  for (let n = 0, at = text.indexOf(ITEM); at >= 0; n += 1, at = text.indexOf(ITEM, at + 1)) {
    let id = 0, letter = at + ITEM.length;
    for (let digit = text.charCodeAt(letter) - 48; digit >= 0 && digit <= 9; digit = text.charCodeAt(letter) - 48) [id, letter] = [10 * id + digit, letter + 1];
    const from = letter = text.indexOf(NAME, letter) + NAME.length;
    let sum = 0, escaped = false;
    for (let code = text.charCodeAt(letter); code !== QUOTE; code = text.charCodeAt(letter)) {
      if (code === BACKSLASH) [escaped, letter] = [true, letter + 1];
      sum = mixed(sum, code);
      letter += 1;
    }
    [starts[n], ids[n], sums[n]] = [at + 1, id, escaped ? sumOf(JSON.parse(text.slice(from - 1, letter + 1)) as string) : sum];
  }
  const line = (n: number): Line => {
    const end = text.indexOf("\n", starts[n]!), found = text.slice(starts[n], end);
    return JSON.parse(found.endsWith(",") ? found.slice(0, -1) : found) as Line;
  };
  const read = new Map<string, readonly ItemRecord[]>(), none: readonly ItemRecord[] = Object.freeze([]);
  const allNamed = (asked: string): readonly ItemRecord[] => {
    const name = straight(asked), known = read.get(name);
    if (known) return known;
    const groups = new Map<string, Line[]>(), sum = sumOf(name);
    for (let n = sums.indexOf(sum); n >= 0; n = sums.indexOf(sum, n + 1)) {
      const one = line(n), key = `${one.category} ${one.name}`;
      if (straight(one.name) !== name) continue;
      const group = groups.get(key);
      if (group) group.push(one);
      else groups.set(key, [one]);
    }
    if (groups.size === 0) return none; // not kept: there is no end of names that no item has
    const found = Object.freeze([...groups.values()].map(recordOf));
    read.set(name, found);
    return found;
  };
  return {
    allNamed,
    byId: (id) => {
      const n = ids.indexOf(id);
      return n < 0 ? undefined : allNamed(line(n).name).find((item) => item.ids.includes(id));
    },
  };
}

/** The category of the items that a tab holds. The Cash Shop's equipment is in the decoration tab. Any other tab, such as "cash", can hold every kind. */
const IN_TAB: ReadonlyMap<string | null, Category> = new Map([["equip", "Equip"], ["deco", "Equip"], ["use", "Use"], ["setup", "Setup"], ["etc", "Etc"]]);

function goesIn(item: ItemRecord, tab: string | null): boolean {
  if ((tab === "equip" || tab === "deco") && item.cash !== (tab === "deco")) return false;
  const category = IN_TAB.get(tab);
  return category === undefined || item.category === category;
}

/** @internal */
export function itemsTable(items: Named, sharedIcons: string, pictures: string): ItemsTable {
  // The IDs of the items of each picture that items of different names have
  const groupOf = new Map<number, readonly number[]>();
  for (const group of (JSON.parse(sharedIcons) as { pictures: number[][] }).pictures) for (const id of group) groupOf.set(id, group);
  const idsOf = (name: string): Set<number> => new Set(items.allNamed(name).flatMap(({ ids }) => ids));
  /** The items of other names that have the picture of one with this name. */
  const others = (name: string): ItemRecord[] => {
    const ids = idsOf(name);
    return [...ids].flatMap((id) => groupOf.get(id) ?? []).filter((id) => !ids.has(id)).flatMap((id) => items.byId(id) ?? []);
  };
  // A picture that several items share can stand there without a name
  const pictured = Object.values((JSON.parse(pictures) as { pictures: Record<string, string | null> }).pictures).filter((name) => name !== null);
  const known = new Set([...pictured, ...pictured.flatMap(others).map(({ name }) => name)].map(straight));

  return Object.freeze<ItemsTable>({
    byId: (id) => items.byId(aWhole(id, "the ID that items.byId takes")) ?? null,
    named: (name, category = null) => {
      if (category !== null) oneOf(category, CATEGORIES, "the category that items.named takes");
      const found = items.allNamed(name).filter((item) => category === null || item.category === category);
      return found.length === 1 ? (found[0] ?? null) : null;
    },
    allNamed: items.allNamed,
    several: (name) => idsOf(name).size > 1,
    npcPrice: (name) => same(items.allNamed(name).map((item) => item.npc_price)),
    lookAlikes: (name, tab = null) => {
      if (tab !== null) oneOf(tab, TABS, "the tab that items.lookAlikes takes");
      const alike = others(name).filter((item) => goesIn(item, tab));
      if (alike.length === 0) return [];
      return [...new Set([...items.allNamed(name).filter((item) => goesIn(item, tab)), ...alike].map((item) => item.name))].sort();
    },
    pictureKnown: (name) => known.has(straight(name)),
    straight,
  });
}
