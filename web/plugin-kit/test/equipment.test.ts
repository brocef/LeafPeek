import { expect, test } from "vitest";
import type { EquipmentRecord, ScrollRecord, SharedName, Stats } from "../src/index.js";
import { play, state } from "../src/testing.js";
import { answers, given } from "./given.js";

/** Stats as the answers have them: in the order of the table. */
type Listed<T, Name extends keyof T> = Omit<T, Name> & Record<Name, [string, number][]>;
interface Named {
  name: string;
  pieces: Listed<EquipmentRecord, "stats">[];
  for_women: number[];
  for_men: number[];
  of_kind: Record<string, number[]>;
  /** For each piece, those that are built like it. */
  same_build: number[][];
}
const { names, kinds, types, stat_names } = answers("equipment") as {
  names: Named[];
  kinds: { kind: number; scrolls: Listed<ScrollRecord, "adds">[] }[];
  types: { type: string; kind: number | null }[];
  stat_names: string[];
};
const { equipment } = given("equipment");
const listed = (stats: Stats): [string, number][] => Object.entries(stats);
const ids = (pieces: readonly EquipmentRecord[]): number[] => pieces.map(({ id }) => id);

test("each name has the pieces that the Rust version gives, also of one gender and one kind", () => {
  expect(names.filter(({ pieces }) => pieces.length > 1).length).toBeGreaterThan(10);
  expect(names.some(({ same_build }) => same_build.some((alike) => alike.length < same_build.length))).toBe(true);
  for (const { name, pieces, for_women, for_men, of_kind, same_build } of names) {
    const found = equipment.of(name);
    expect(found.map(({ stats, ...piece }) => ({ ...piece, stats: listed(stats) })), name).toEqual(pieces);
    expect([ids(equipment.of(name, "F")), ids(equipment.of(name, "M"))], name).toEqual([for_women, for_men]);
    for (const [kind, those] of Object.entries(of_kind)) expect(ids(equipment.of(name, null, Number(kind))), name).toEqual(those);
    expect(equipment.of(name, null, 999)).toEqual([]);
    expect(found.map((one) => ids(found.filter((other) => equipment.sameBuild(one, other)))), name).toEqual(same_build);
    for (const piece of found) expect(equipment.byId(piece.id)).toBe(piece);
  }
  expect(equipment.byId(-1)).toBeNull();
});

test("both kinds of apostrophe find a piece", () => {
  const all = names.map(({ name }) => name).filter((name) => /['\u2019]/.test(name));
  expect(all.length).toBeGreaterThan(0);
  for (const name of all) for (const other of [name.replaceAll("\u2019", "'"), name.replaceAll("'", "\u2019")]) expect(ids(equipment.of(other)), other).toEqual(ids(equipment.of(name)));
});

test("a wrong kind, or a word that is none, is an error", () => {
  const ask = equipment as unknown as Record<string, (...given: unknown[]) => unknown>;
  const [{ name }] = names as [Named];
  for (const [asked, why] of [
    [() => ask.of(null), "a name has to be a text, and not null"],
    [() => ask.of(name, "female"), 'the gender that equipment.of takes has to be one of "F", "M"'],
    [() => ask.of(name, null, "105"), "the kind that equipment.of takes has to be a number, and not a text"],
    [() => ask.byId("1302000"), "the ID that equipment.byId takes has to be a number, and not a text"],
    [() => ask.scrollsFor("105"), "the kind that equipment.scrollsFor takes, such as 105 for overalls, has to be a number, and not a text"],
    [() => ask.kindOfType(105), "the type that equipment.kindOfType takes has to be a text, and not a number"],
    [() => ask.typeOfKind("Outfit"), "the kind that equipment.typeOfKind takes has to be a number, and not a text"],
    [() => ask.sameBuild(equipment.of(name)[0], null), "equipment.sameBuild takes two pieces"],
    [() => ask.shared(null), "a name has to be a text, and not null"],
  ] as const) expect(asked).toThrow(why);
});

test("the same stats in another order are the same build", () => {
  const [one] = equipment.of(names.find(({ pieces }) => (pieces[0]?.stats.length ?? 0) > 1)?.name ?? "") as [EquipmentRecord];
  const turned = { ...one, stats: Object.fromEntries(Object.entries(one.stats).reverse()) };
  expect(equipment.sameBuild(one, turned)).toBe(true);
  for (const other of [{ ...turned, slots: 99 }, { ...turned, kind: 0 }, { ...turned, stats: { ...one.stats, STR: 99 } }]) expect(equipment.sameBuild(one, other)).toBe(false);
});

test("each kind has its scrolls, and each type its kind", () => {
  expect(kinds.filter(({ scrolls }) => scrolls.length > 0).length).toBeGreaterThan(20);
  for (const { kind, scrolls } of kinds) expect(equipment.scrollsFor(kind).map(({ adds, ...scroll }) => ({ ...scroll, adds: listed(adds) })), String(kind)).toEqual(scrolls);
  for (const { type, kind } of types) {
    expect(equipment.kindOfType(type), type).toBe(kind);
    if (kind !== null) expect(equipment.typeOfKind(kind)).toBe(type);
  }
  expect([equipment.kindOfType(null), equipment.typeOfKind(999)]).toEqual([null, null]);
  expect(equipment.statNames).toEqual(stat_names);
});

test("what is known of a name that several items have", () => {
  const asked = (answers("items") as { names: { name: string; shared: SharedName | null }[] }).names;
  for (const { name, shared } of asked) expect(equipment.shared(name), name).toBe(shared);
  expect(new Set(asked.map(({ shared }) => shared))).toEqual(new Set([null, "one item", "different items", "not known"]));
});

test("names that today's tables do not have: records that agree in part, and scrolls that differ", () => {
  const item = (id: number, name: string, more = {}) => ({ id, name, category: "Use", sub_category: "Consume", ...more });
  const scroll = (id: number, name: string, STR: number) => ({ id, name, kind: 100, tier: null, success: 1, destroy: 0, adds: { STR } });
  const texts = {
    "items.json": JSON.stringify({ items: [item(1, "Twins", { one_item: true }), item(2, "Twins"), item(3, "Scroll"), item(4, "Scroll"), item(5, "Half"), item(6, "Half")] }),
    "equipment.json": JSON.stringify({ equipment: [], scrolls: [scroll(3, "Scroll", 1), scroll(4, "Scroll", 2), scroll(5, "Half", 1)] }),
  };
  let shared: (SharedName | null)[] = [];
  play((leafpeek) => { shared = ["Twins", "Scroll", "Half"].map((name) => leafpeek.equipment.shared(name)); }, [state()], { tables: texts });
  expect(shared).toEqual(["not known", "different items", "different items"]);
});
