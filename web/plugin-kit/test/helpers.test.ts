// The kit's helpers against the answer book that those in Rust are held to, rust/books/helpers.jsonl. tests/node/plugin-kit-helpers.test.mjs asks both what the book does not.
import { readFileSync } from "node:fs";
import { expect, test } from "vitest";
import type { State } from "../src/index.js";
import { equal, rounded, sum } from "../src/helpers/common.js";
import { HELPERS } from "../src/helpers/index.js";
import { state } from "../src/testing.js";
import { given } from "./given.js";
import { ELSEWHERE, answer, answerOfTable, unpacked } from "./helpers-answers.js";
import { isItem } from "./item-names.js";

const lines = readFileSync(new URL("../../../rust/books/helpers.jsonl", import.meta.url), "utf8").split("\n").filter(Boolean).slice(1).map((line) => JSON.parse(line));
const asked = new Map<string, any[]>();
for (const line of lines) asked.set(line.function, [...(asked.get(line.function) ?? []), line]);

const HELPERS_ASKED = { helper_said: 18, helper_slots: 63, helper_remembered: 123, helper_rate: 29, helper_stretches: 10, helper_presence: 29, helper_covered: 51 };
const TABLES_ASKED = {
  table_maps: 1, table_map: 6, table_titled: 17, table_equipment: 1, table_equipment_by_id: 6, table_equipment_of: 57, table_scrolls_for: 54, table_kind_of_type: 27, table_stat_names: 1, table_shared: 1,
  table_same_builds: 1,
};

test("the book has what is asked here, and nothing that nobody answers", () => {
  // A name that is new here needs an answer in helpers-answers.ts, or a word in ELSEWHERE why the kit has none
  const own = [...asked].filter(([name]) => !ELSEWHERE.test(name)).map(([name, cases]) => [name, cases.length]);
  expect(Object.fromEntries(own)).toEqual({ helper_constants: 1, ...HELPERS_ASKED, ...TABLES_ASKED });
});

/** Compares to the last bit, as Rust's answers are. `told`: what of an answer counts. */
function compared(name: string, answerTo: (given: any) => unknown, told = (answer: any): unknown => answer): void {
  const different: string[] = [];
  for (const line of asked.get(name) ?? []) {
    try {
      expect(told(answerTo(unpacked(line.arguments)))).toStrictEqual(told(unpacked(line.answer)));
    } catch (error) {
      different.push(`${line.case}: ${(error as Error).message}`);
    }
  }
  expect(different.slice(0, 3), `${different.length} cases differ`).toEqual([]);
}

test.each(Object.keys(HELPERS_ASKED))("%s answers as the book has it", (name) => compared(name, (asks) => answer(HELPERS, name, asks, isItem)));

const linesOf = (table: string) => JSON.parse(readFileSync(new URL(`../../../leafpeek/tables/${table}.json`, import.meta.url), "utf8"))[table] as { id: number; name: string }[];
const every = { maps: linesOf("maps").map(({ id }) => id), equipment: linesOf("equipment").map(({ id }) => id), items: linesOf("items").map(({ name }) => name) };

/** By their IDs: the whole of the equipment stands in the book in an order of Rust's own. */
const byId = (all: number[][]): number[][] => [...all].sort(([one, other], [another, others]) => one - another || other - others);

const TOLD: Record<string, (answer: any) => unknown> = { table_equipment: byId, table_same_builds: byId, table_map: ([map]) => map };

test.each(Object.keys(TABLES_ASKED))("%s answers as the book has it", (name) => {
  compared(name, (asks) => answerOfTable(given("items", "equipment", "maps"), name, asks, every), TOLD[name]);
});

test("the numbers that a plugin can ask for are the core's", () => {
  // The other numbers of this entry are inside the helpers, whose answers show them, but for the kinds of events, which are the core's
  const { rows, pitch, row_place, scroll_end, hovered, shortest } = unpacked(asked.get("helper_constants")?.[0].answer);
  const { firstRow, ...others } = HELPERS.shopWindow;
  expect([others, Object.values(firstRow)]).toEqual([{ rows, pitch, scrollEnd: scroll_end }, row_place]);
  expect(HELPERS.hoveredPoints([100, 200, 0, 0])).toEqual(hovered);
  expect(HELPERS.RateTracker.shortest).toBe(shortest);
});

test("sums, halves and comparisons are LeafPeek's, and not JavaScript's", () => {
  expect([sum(Array(10).fill(0.1)), sum([1e100, 1, -1e100]), sum([])]).toEqual([1, 1, 0]);
  expect([0.5, 1.5, 2.5, 2.4, 2.6, 7].map(rounded)).toEqual([0, 2, 2, 2, 3, 7]);
  expect([equal({ a: [1, null], b: 2 }, { b: 2, a: [1, null] }), equal({ a: 1 }, { b: 1 }), equal([1], { 0: 1 }), equal({ a: undefined }, {}), equal(null, {})]).toEqual([true, false, false, false, false]);
});

test("a rate that has its own time left out forgets what it no longer needs, and one that shares it does not", () => {
  const leftOut = new HELPERS.Stretches();
  leftOut.add(100, 200);
  const shared = new HELPERS.RateTracker({ minutes: 1, leftOut });
  for (const time of [0, 1000, 2000]) shared.add(time, 1);
  expect(leftOut.all()).toEqual([[100, 200]]);
});

test("a value was looked at when it was read, or when the newest new picture came if that was before", () => {
  // As State::looked_at in rust/types/src/protocol.rs. The answers of the shop's helpers rest on it too
  const at = (newest: number | null) => HELPERS.lookedAt(state({ level: 3 }, { time: 8, new_picture_time: newest }) as State, "level");
  expect([at(8), at(5), at(9), at(null)]).toEqual([8, 5, 8, 8]);
  expect(HELPERS.lookedAt(state() as State, "level")).toBeNull();
});

test("names count as the same with I and l alike, and letters speak for and against one", () => {
  const { sameName, compareLetters } = HELPERS;
  expect([sameName("Ilona", "llona"), sameName("Ann", "Anna"), sameName("", "Ann"), sameName("Ann", null)]).toEqual([true, false, null, null]);
  expect(compareLetters("Ann", [])).toEqual({ agree: [], against: [] });
  expect(compareLetters("Änn", [["n", 40]])).toEqual({ agree: [], against: [] });
  expect(compareLetters("Ann", [["n", 40], ["😀", 1], ["n", 0]])).toEqual({ agree: [1], against: [3] });
});

test("letters say of a name what they say in Rust", () => {
  // tests/node/plugin-kit-helpers.test.mjs asks many more, where there is a cargo. These are some of its questions, with what Rust answered
  const cases = JSON.parse(readFileSync(new URL("answers/letters.json", import.meta.url), "utf8")) as { name: string; seen: [string, number][]; agree: number[]; against: number[] }[];
  expect(cases.length).toBeGreaterThan(20);
  for (const { name, seen, ...said } of cases) expect(HELPERS.compareLetters(name, seen), name).toEqual(said);
});
