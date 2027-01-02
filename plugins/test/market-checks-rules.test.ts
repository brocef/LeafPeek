// Single rules of the Market Analyzer on checks of equipment and price groups: the tests that stand beside the code in Rust, and what no question to both versions can ask. The questions are in market-checks.test.ts.
import { readFileSync } from "node:fs";
import type { EquipmentRecord, EquipmentTable, ShopPage } from "@leafpeek/plugin-kit";
import { expect, test } from "vitest";
import { type Check, Checks, type Picture, type Sight, type Stat, needsHover } from "../market_analyzer/checks.js";
import { CLEAN_AVERAGE, type Group, full, groupOf, isAverage, misfit, named, sameGroup, short } from "../market_analyzer/groups.js";
import { Pieces, type Shown, earlierWith, pieceIn, takenOver } from "../market_analyzer/later.js";
import { Keyed } from "../market_analyzer/ordered.js";
import type { Row } from "../market_analyzer/rows.js";
import { type Spot, spotText } from "../market_analyzer/spot.js";
import { LEAFPEEK } from "./market-leafpeek.js";

const { equipment } = LEAFPEEK;
const row = (name: string, price = 5): Row => ({ name, id: null, category: "Equip", price, perBundle: 1, count: 1, sold: false });
const check = (name: string, its: Partial<Check> = {}): Check =>
  ({ name, id: null, price: 5, perBundle: 1, stats: [], slots: 7, improved: null, gender: null, typeShown: null, read: 1_767_300_000, sold: false, ended: null, spot: null, soldHere: false, ...its });

// --- checks.rs ---

/** Only what a visit saw of the list in sight is counted anew with the number of its pages. */
test("what it showed of another list keeps its old numbers", () => {
  const unread = (certain: boolean): Shown => ({ what: null, certain, check: null });
  const sight = (page: ShopPage, pages: number | null, certain: boolean): Sight =>
    ({ at: new Keyed<Spot, Shown>(spotText, [[{ page, row: 0 }, unread(true)]]), earlier: earlierWith({ slots: new Map([[7, unread(certain)]]), pages, gives: false }) });
  const checks = new Checks(LEAFPEEK);
  const see = (page: number, now: number, pages: number): void => checks.see({ rows: [row("Blue Avenger")], whole: false, spots: [{ page, row: 0 }], now, page, pages, number: null, followed: true, taken: true });
  const old = sight(93, 3, true);
  see(93, 1, 3);
  checks.sights.push(old);
  see(62, 2, 4); // the list has another length
  see(93, 3, 3);
  const early = sight("bottom", null, false); // from before the number of pages was known
  // The third is of the list in sight; the last one too, but it has a place that is none of five pages
  const misread: Sight = { at: new Keyed<Spot, Shown>(spotText, [[{ page: 62, row: 0 }, unread(true)]]), earlier: old.earlier };
  checks.sights.push(old, sight(93, 3, true), early, misread);
  see(46, 4, 5);
  expect(checks.sights.map(({ earlier }) => [[...earlier.slots.keys()], earlier.pages])).toEqual([[[7], 3], [[7], 3], [[13], 5], [[7], null], [[7], 3]]);
});

// --- groups.rs ---

/** Work Gloves with these stats, each with its total and what was added, and so many enhancements left. */
function gloves(added: readonly (readonly [stat: string, more: number])[], left: number): Group | null {
  const stats = new Map<string, Stat>([["Weapon Def.", ["Weapon Def.", 6, 0]], ["Critical Rate", ["Critical Rate", 1, 0]]]);
  for (const [stat, more] of added) stats.set(stat, [stat, (stats.get(stat)?.[1] ?? 0) + more, more]);
  return groupOf("Work Gloves", check("Work Gloves", { stats: [...stats.values()], slots: left, typeShown: "Gloves" }), equipment);
}

const isSame = (one: Group | null, other: Group | null): boolean => one !== null && other !== null && sameGroup(one, other);

test.each(["Weapon Attack", "Magic Attack"])("gloves that differ in one attack alone are in two groups: %s", (attack) => {
  const [none, eight, ten] = [gloves([], 0), gloves([[attack, 8]], 0), gloves([[attack, 10]], 0)];
  expect([none, eight, ten]).not.toContain(null);
  expect([isSame(none, eight), isSame(eight, ten), isSame(none, ten)]).toEqual([false, false, false]);
  expect(isSame(gloves([["Weapon Attack", 10]], 0), gloves([["Magic Attack", 10]], 0))).toBe(false);
});

test("gloves alike in all that counts share a group", () => {
  const one = gloves([["Weapon Attack", 4]], 1);
  expect(isSame(one, gloves([["Weapon Attack", 4], ["Accuracy", 2]], 1))).toBe(true);
  expect(isSame(one, gloves([["Weapon Def.", 3], ["Weapon Attack", 4]], 1))).toBe(true);
  expect(isSame(one, gloves([["Weapon Attack", 4]], 0))).toBe(false);
});

test.each<[readonly (readonly [string, number])[], number, string[]]>([
  [[["Weapon Attack", 10]], 0, ["10 attack, crit 1, 0 left", "10 attack, 0 left", "Weapon Attack 10, Critical Rate 1, 0 enhancements left"]],
  [[["Magic Attack", 6]], 2, ["6 magic, crit 1, 2 left", "6 magic, 2 left", "Magic Attack 6, Critical Rate 1, 2 enhancements left"]],
  [[], 5, [CLEAN_AVERAGE, CLEAN_AVERAGE, "Critical Rate 1, 5 enhancements left"]],
])("the attack of gloves stands first in their words: %j, %d left", (added, left, words) => expect([named, short, full].map((says) => says(gloves(added, left)!, equipment))).toEqual(words));

const TABLE = JSON.parse(readFileSync(new URL("../../leafpeek/tables/equipment.json", import.meta.url), "utf8")) as { equipment: { id: number; name: string }[] };

/** So `clean, average` gloves are the same piece as before both attacks counted. */
test("no gloves have an attack of their own", () => {
  const all = TABLE.equipment.map(({ id }) => equipment.byId(id)!).filter(({ kind }) => equipment.typeOfKind(kind) === "Gloves");
  expect(all.length).toBeGreaterThan(50); // else nothing was looked at
  expect(all.filter(({ stats }) => Object.hasOwn(stats, "Weapon Attack") || Object.hasOwn(stats, "Magic Attack"))).toEqual([]);
});

// --- What the game's table does not have ---

const made = (piece: Partial<EquipmentRecord>): EquipmentRecord => ({ id: 1, name: "Made-up Cap", gender: null, kind: 100, slots: 7, stats: {}, ...piece });
const tableOf = (...pieces: EquipmentRecord[]): EquipmentTable => ({ ...equipment, of: (name, _gender, kind = null) => pieces.filter((piece) => piece.name === name && (kind === null || piece.kind === kind)) });

test("a piece that cannot be scrolled needs no hover, and one of which nobody knows it does", () => {
  const needs = (...slots: (number | null)[]): boolean => needsHover("Made-up Cap", tableOf(...slots.map((its) => made({ slots: its }))));
  expect([needs(0), needs(null), needs(7), needs(0, 7), needs(0, 0), needs()]).toEqual([false, true, true, true, false, false]);
});

test("a name that the version in Rust finds as it stands, the kit finds too: none of the table's has a curly apostrophe", () => {
  expect(TABLE.equipment.length).toBeGreaterThan(1000);
  expect(TABLE.equipment.filter(({ name }) => name.includes("\u2019"))).toEqual([]);
});

// --- What the kit refuses, and a damaged record or a wrongly read description has ---

test("a stat that no piece has, and a gender that is none, fit no piece and break nothing", () => {
  const piece = equipment.of("Work Gloves")[0]!;
  for (const stat of ["Weapon Atack", "__proto__", "constructor"]) expect(misfit(piece, [[stat, 3, 0]], 5)).toBe(`${stat} is not the item's`);
  const clean = Object.entries(piece.stats).map(([stat, total]): Stat => [stat, total, 0]);
  const of = (gender: string | null): boolean => groupOf("Work Gloves", check("Work Gloves", { stats: clean, slots: 5, gender }), equipment) !== null;
  expect([of(null), of("X")]).toEqual([true, false]);
});

test("two pieces read at times without an end, of a damaged record, are two", () => {
  const [one, other] = [pieceIn(check("War Bow", { read: Infinity })), pieceIn(check("War Bow", { read: -Infinity }))];
  expect([Pieces.of([check("War Bow", { read: Infinity })]).has(one), new Pieces([one]).has(other)]).toEqual([true, false]);
});

// --- Nothing that is handed in, or kept twice, is changed ---

const frozen = <T>(value: T): T => {
  if (typeof value === "object" && value !== null && !Object.isFrozen(value)) Object.values(Object.freeze(value)).forEach(frozen);
  return value;
};

test("pictures, rows and checks that are handed in stay as they are", () => {
  const checks = new Checks(LEAFPEEK), spot: Spot = { page: "top", row: 0 };
  const look = (rows: readonly Row[], now: number): Picture => frozen<Picture>({ rows, whole: true, spots: rows.map((_, at): Spot => ({ page: "top", row: at })), now, page: "top", pages: 1, number: 1, followed: true, taken: true });
  checks.see(look([row("War Bow"), row("Blue Moon")], 1));
  checks.add(frozen(check("War Bow", { spot, read: 1 })));
  checks.see(look([{ ...row("War Bow"), sold: true }, row("Blue Moon")], 2));
  checks.see(look([row("Blue Moon")], 3));
  expect(checks.own()).toEqual([check("War Bow", { spot, read: 1, sold: true, soldHere: true })]);
  expect(checks.now.gone).toHaveLength(1);
});

test("a check is taken over with what it says, and the earlier visit keeps its own", () => {
  const what = (sold: boolean) => ({ kind: { name: "War Bow", price: 5, bundle: 1 }, sold });
  const its = check("War Bow", { spot: { page: "top", row: 0 } }), earlier = earlierWith({ slots: new Map([[1, { what: what(false), certain: true, check: its }]]), pages: 1 });
  const found = takenOver([earlier], new Map([[1, { what: what(true), certain: true, check: null }]]), 1, new Pieces(), 1, equipment);
  expect([found.get(1)?.sold, its.sold]).toEqual([true, false]);
  expect(isAverage({ name: "No Such Thing", kind: 100, totals: [], left: 7 }, equipment)).toBe(false);
});
