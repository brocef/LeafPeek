// Single rules of the Market Analyzer on a shop's list: the tests that stand beside the code in Rust, and what no question to both versions can ask. The questions are in market-listed.test.ts.
import { readFileSync } from "node:fs";
import { play, state } from "@leafpeek/plugin-kit/testing";
import { expect, test } from "vitest";
import { Counts } from "../market_analyzer/counts.js";
import { compareFields, divided } from "../market_analyzer/field.js";
import marketAnalyzer from "../market_analyzer/index.js";
import { type Name, idOf, together } from "../market_analyzer/names.js";
import { Keyed } from "../market_analyzer/ordered.js";
import { lookOf, rowOf, rowText } from "../market_analyzer/rows.js";
import { kindText } from "../market_analyzer/slot-sales.js";
import { Seen } from "../market_analyzer/sold.js";
import { ROWS, SCROLL_END } from "../market_analyzer/spot.js";
import { SpotPrices } from "../market_analyzer/spot-price.js";
import { LEAFPEEK, MANIFEST, TABLES } from "./market-leafpeek.js";

const read = (path: string): string => readFileSync(new URL(`../../${path}`, import.meta.url), "utf8");

test("the plugin starts with its manifest, and draws nothing yet", () => {
  const { last, log } = play(marketAnalyzer, [state()], { manifest: MANIFEST, tables: TABLES });
  expect([last?.panel, last?.shapes, log]).toEqual([[], [], []]);
});

test("the measures of the shop's window are the kit's", () => expect([ROWS, SCROLL_END]).toEqual([LEAFPEEK.helpers.shopWindow.rows, LEAFPEEK.helpers.shopWindow.scrollEnd]));

// --- field.rs ---

/** As far as `a_quotient_is_rounded_once` in Rust goes with numbers that JavaScript tells apart. */
test("a quotient is the nearest number to the true one, and there is none by 0", () => {
  expect([divided(9_007_199_254_740_991, 100), divided(-9_007_199_254_740_991, 3), divided(7, 2), divided(7, 0)]).toEqual([90_071_992_547_409.9, -3_002_399_751_580_330.5, 3.5, null]);
});

test("a text comes after every number, and nothing before them", () => {
  expect(compareFields("3", 900)).toBeGreaterThan(0);
  expect(compareFields(null, -1)).toBeLessThan(0);
  expect([compareFields(3, 3.0), compareFields(Infinity, Infinity), compareFields(null, null)]).toEqual([0, 0, 0]);
});

test("0 and -0 are one key, and a name with a sign of the key in it is another name", () => {
  const prices = new Keyed<number, string>(String, [[0, "one"], [-0, "other"]]);
  expect(prices.entries()).toEqual([[0, "other"]]);
  expect(kindText({ name: "1 5", price: 1, bundle: 1 })).not.toBe(kindText({ name: "5", price: 1, bundle: 11 }));
});

// --- names.rs ---

test("a name's records can hold texts for numbers", () => {
  const named = (low: Name["low"], high: Name["high"], category: string, seen: number, records: number, rows: number): Name => ({ low, high, category, seen, records, rows });
  const one = named(3, 7, "Etc", 1, 1, 2), other = named("x", "x", "", 2, 1, 1), neither = named(null, null, "", 0, 1, 1), both = named(3, "x", "Etc", 2, 2, 3);
  expect([together(one, other), together(other, one)]).toEqual([both, both]);
  expect([idOf(together(one, neither)), idOf(together(neither, other)), idOf(neither)]).toEqual([null, "x", null]);
});

// --- spot_price.rs ---

const isSpot = (name: string, each: number): boolean => SpotPrices.of(name, LEAFPEEK.items).has(each);

test.each([
  // NPCs pay 80, 200, 160, 5 and 2
  ["Silver Ore", 100_000, 99_999],
  ["Silver Ore", 500_000, 99_999.999],
  ["Opal Ore", 9_999_999, 1],
  ["Amethyst Ore", 200_000, 199_999],
  ["Red Potion", 100_000, 99_999],
  ["Apple", 100_000, 99_999],
  ["Silver Ore", 100_000, Infinity],
  ["Silver Ore", 100_000, NaN],
])("a price is for a spot from 100,000 and from 1,000 times what an NPC pays: %s for %d, and not for %d", (name, spot, none) => expect([isSpot(name, spot), isSpot(name, none)]).toEqual([true, false]));

test.each<[string, number]>([
  ["Armor Crafting Catalyst", 109_999], ["Scroll Crafting Catalyst", 119_999], ["Mushmom Spore", 315_000], ["Flaming Feather", 299_999], ["Gloves Attack Scroll: Intermediate", 2_300_000], ["Kumbi Throwing Stars", 1_920_000],
  ["Wooden Top", 850_000], ["Work Gloves", 8_300_000], ["Painting of Zombie Mushmom", 9_999_999], ["Leaf", 9_999_999], ["Wares That No Table Has", 9_999_999],
])("a dear thing seen in shops is none: %s", (name, each) => expect(isSpot(name, each)).toBe(false));

test("only etc and use items that an NPC pays more than a meso for can have one", () => {
  const { items } = JSON.parse(read("leafpeek/tables/items.json")) as { items: { id: number; name: string }[] };
  const names = [...new Set(items.map(({ name }) => name))], can = names.filter((name) => isSpot(name, 2e9));
  const isOther = (name: string): boolean => LEAFPEEK.items.allNamed(name).some(({ category, ids }) => (category !== "Etc" && category !== "Use") || ids.some((id) => (2_040_000 <= id && id <= 2_049_999) || (2_070_000 <= id && id <= 2_079_999)));
  expect(can.filter(isOther)).toEqual([]);
  expect(can.length).toBeGreaterThan(200); // else nothing was looked at
  expect(names.filter((name) => name.includes(" Scroll: ")).length).toBeGreaterThan(100);
  expect(SpotPrices.NONE.has(2e9)).toBe(false);
}, 60_000);

/** Today's table has no name of both sorts for which NPCs pay more than a meso. */
test("a name that an etc item and a piece of equipment share has none", () => {
  const item = LEAFPEEK.items.named("Silver Ore")!, gloves = LEAFPEEK.items.named("Work Gloves", "Equip")!;
  const from = (...named: typeof item[]): number | null => SpotPrices.of("Shared", { npcPrice: () => 80, allNamed: () => named }).from;
  expect([from(item), from(item, gloves), from(gloves, item)]).toEqual([100_000, null, null]);
});

/** Today's table has no record with both kinds of number. */
test("a record of which one ID is a throwing star's has none", () => {
  const item = LEAFPEEK.items.named("Silver Ore")!, shared = { ...item, ids: [...item.ids, 2_070_000] };
  expect(SpotPrices.of("Shared", { npcPrice: () => 80, allNamed: () => [shared] }).from).toBe(null);
});

// --- rows.rs ---

test("what a value does not have is null, and never missing", () => {
  const row = { name: "Opal", price: 5, per_bundle: 1, count: 2 };
  const known = { name: "Opal", id: null, category: "", price: 5, perBundle: 1, count: 2, sold: false };
  expect(rowOf(row)).toStrictEqual(known);
  expect(rowOf({ ...row, id: null, category: null })).toStrictEqual(known);
  expect(rowText(rowOf(row)!)).toBe(rowText(known));
  expect(lookOf({})).toStrictEqual({ seller: null, title: null, rows: [], firstRowVisible: null, lastRowVisible: null, scrollPosition: null, button: "not asked", buyItem: false });
});

// --- counts.rs ---

test.each(['[["Opal",1e999,1]]', '[["Opal",-1e999,1]]', '[["Opal",5,1e999]]'])("a number without an end is in no record but a damaged one: %s", (text) => {
  expect(Counts.read(text)).toBe(null);
  expect(Counts.read(text.replace(/-?1e999/, "1e9"))?.entries()).toHaveLength(1);
});

// --- sold.rs ---

test("a visit from before slots were stored has none, and all of them are certain", () => {
  const seen = new Seen();
  expect([seen.last, seen.read, seen.certain, seen.sold.size, seen.checks.size, seen.slots.size, seen.places.size]).toEqual([0, 0, true, 0, 0, 0, 0]);
});
