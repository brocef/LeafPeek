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

/** The form in which `leafpeek/tables/items.json` promises its items: one on each line, with its ID and its name first (docs/game-data.md). */
const [LIST, LINE, NAME, END] = ['"items": [\n', '  {"id": ', ', "name": ', " ]\n}\n"];
const [QUOTE, BACKSLASH, CLOSES, ZERO, CURLY, STRAIGHT] = ['"', "\\", "}", "0", "\u2019", "'"].map((letter) => letter.charCodeAt(0)) as [number, number, number, number, number, number];

/** A number made of a name, the same for one with straight and with curly apostrophes. Two names can have the same. */
function sumOf(text: string, from = 0, end = text.length): number {
  let sum = 0;
  for (let at = from; at < end; at += 1) {
    const letter = text.charCodeAt(at);
    sum = (Math.imul(sum, 31) + (letter === CURLY ? STRAIGHT : letter)) | 0;
  }
  return sum;
}

/** Where each item stands in the text. */
interface Places {
  text: string;
  /** Where its line begins and ends, without the comma. */
  starts: Int32Array;
  ends: Int32Array;
  ids: Float64Array;
  sums: Int32Array;
}

/** Where the item ends that begins before `from`: at the first `}` that stands in no text. */
function closes(text: string, from: number): number {
  let quoted = false;
  for (let at = from; at < text.length; at += 1) {
    const letter = text.charCodeAt(at);
    if (letter === QUOTE) quoted = !quoted;
    else if (quoted && letter === BACKSLASH) at += 1;
    else if (!quoted && letter === CLOSES) return at;
  }
  return -1;
}

/** Looks at each line once and makes no objects. null where the text has another form. */
function placesIn(text: string): Places | null {
  const first = text.indexOf(LIST) + LIST.length;
  if (first < LIST.length) return null;
  const lineEnd = (from: number): number => text.indexOf("\n", from);
  let count = 0;
  for (let at = first; text.startsWith(LINE, at); count += 1) {
    at = lineEnd(at) + 1;
    if (at === 0) return null;
  }
  const places: Places = { text, starts: new Int32Array(count), ends: new Int32Array(count), ids: new Float64Array(count), sums: new Int32Array(count) };
  let at = first;
  for (let n = 0; n < count; n += 1) {
    const next = lineEnd(at), end = text.startsWith("},", next - 2) ? next - 1 : next;
    let id = 0, letter = at + LINE.length;
    for (let digit = text.charCodeAt(letter) - ZERO; digit >= 0 && digit <= 9; digit = text.charCodeAt(letter) - ZERO) [id, letter] = [10 * id + digit, letter + 1];
    if (letter === at + LINE.length || !text.startsWith(`${NAME}"`, letter)) return null;
    const from = letter + NAME.length;
    let escaped = false;
    for (letter = from + 1; letter < end && text.charCodeAt(letter) !== QUOTE; letter += 1) if (text.charCodeAt(letter) === BACKSLASH) [escaped, letter] = [true, letter + 1];
    // Every line but the last has a comma, and holds one item to its end
    if (letter >= end || closes(text, letter + 1) !== end - 1 || (end === next) !== (n === count - 1)) return null;
    [places.starts[n], places.ends[n], places.ids[n]] = [at, end, id];
    places.sums[n] = escaped ? sumOf(JSON.parse(text.slice(from, letter + 1)) as string) : sumOf(text, from + 1, letter);
    at = next + 1;
  }
  return text.slice(at) === END ? places : null; // else something is cut off, or more follows
}

/** The same items in the promised form. It reads all of them into objects, which takes a plugin more than 10 MB for as long as the browser does not tidy up. */
function laidOut(text: string): string {
  const lines = (JSON.parse(text) as { items: Line[] }).items.map(({ id, name, ...more }) => `${LINE}${id}${NAME}${JSON.stringify(name)}, ${JSON.stringify(more).slice(1)}`);
  return `${LIST}${lines.join(",\n")}${lines.length > 0 ? "\n" : ""}${END}`;
}

/**
 * The items by their names and IDs. Of all of them only four numbers each are kept, beside the text itself; an item is made when somebody asks for its name. A plugin asks for a few of the thousands, and there can be
 * several plugins, each with a table of its own.
 * @internal
 */
export function namedItems(given: string): Named {
  // In another form it is read as a whole, so that the answers are right all the same
  const places = placesIn(given) ?? placesIn(laidOut(given));
  if (!places) throw new Error("items.json holds an item whose ID is no whole number from 0 on, one without a name, or one with an object in a field");
  const { text, starts, ends, ids, sums } = places;
  const lineOf = (n: number): Line => JSON.parse(text.slice(starts[n], ends[n])) as Line;

  // Whoever asks for every item gets the few words that they share once and not thousands of times
  const words = new Map<string, string>(), alone = new Map<string, readonly string[]>();
  const word = (one: string): string => words.get(one) ?? (words.set(one, one), one);
  const listOf = (lines: readonly Line[]): readonly string[] => {
    const all = [...new Set(lines.map((line) => word(line.sub_category)))].sort(), [first] = all as [string];
    if (all.length > 1) return Object.freeze(all);
    const list = alone.get(first) ?? Object.freeze(all);
    alone.set(first, list);
    return list;
  };
  /** The items of one name in one category. Frozen: two plugins of one test have the same ones. */
  const recordOf = (lines: readonly Line[]): ItemRecord => {
    const [{ name, category, sub_category }] = lines as readonly [Line], own = lines.map(({ id }) => id);
    return Object.freeze(RECORDS.item.alone({
      name,
      category: word(category) as Category,
      ids: Object.freeze(own),
      id: own.length === 1 ? (own[0] ?? null) : null,
      sub_category: word(sub_category),
      sub_categories: listOf(lines),
      cash: lines.some((line) => line.cash === true),
      one_item: lines.every((line) => line.one_item === true),
      npc_price: same(lines.map((line) => line.npc_price)),
    }));
  };

  const made = new Map<string, readonly ItemRecord[]>(), none: readonly ItemRecord[] = Object.freeze([]);
  const allNamed = (asked: string): readonly ItemRecord[] => {
    const name = straight(asked), before = made.get(name);
    if (before) return before;
    const groups = new Map<string, Line[]>(), sum = sumOf(name);
    for (let n = sums.indexOf(sum); n >= 0; n = sums.indexOf(sum, n + 1)) {
      const line = lineOf(n), key = `${line.category} ${line.name}`;
      if (straight(line.name) !== name) continue; // another name with the same sum
      const group = groups.get(key);
      if (group) group.push(line);
      else groups.set(key, [line]);
    }
    if (groups.size === 0) return none; // and not kept: there is no end of names that no item has
    const found = Object.freeze([...groups.values()].map(recordOf));
    made.set(name, found);
    return found;
  };
  return {
    allNamed,
    byId: (id) => {
      const n = ids.indexOf(id); // no ID stands twice in the table (rust/dev/tests/repository/tables.rs)
      return n < 0 ? undefined : allNamed(lineOf(n).name).find((item) => item.ids.includes(id));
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
