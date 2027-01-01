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

/** Two of the same kind: one that is asked, and one that is led astray at each step. `turned`: the copy is asked and the one that it was made of is led astray, else the other way round. */
function copied(Kind: any, turned: boolean): any {
  return class {
    its: any;
    constructor(...given: unknown[]) { this.its = new Kind(...given); }
    #beside(astray: (one: any) => void): any {
      const before = this.its, copy = before.copy();
      expect(copy).toBeInstanceOf(Kind);
      for (const told of ["rows", "page", "pages", "underMouse", "movedFrom", "number", "read", "length"]) expect(copy[told], told).toStrictEqual(before[told]);
      this.its = turned ? copy : before;
      astray(turned ? before : copy);
      return this.its;
    }
    follow(now: State): void {
      const shop = now.values.player_shop, { time } = now;
      const its = this.#beside((one) => {
        // Covered, then the pages turned back and forth, with the times of a picture that came later, and the shop closed
        const as = (value: object | undefined, later: number): State => ({
          ...now, time: time + later, picture_time: time + later, new_picture_time: time + later, values: { ...now.values, ...(shop && { player_shop: { ...shop, read_at: time + later, value: { ...shop.value, ...value } } }) },
        }) as State;
        const ends = (first: boolean) => ({ first_row_visible: first, last_row_visible: !first, scroll_position: null });
        one.follow(as({ rows: shop?.value.rows.map(() => null) ?? [] }, 0.25));
        [true, false, true, false].forEach((first, at) => one.follow(as(ends(first), 0.5 + at / 4)));
        one.follow({ ...now, time: time + 2, picture_time: time + 2, new_picture_time: time + 2, values: {} } as State);
        one.forget();
      });
      its.follow(now);
    }
    take(shop: unknown): void {
      const its = this.#beside((one) => { one.take({ rows: [], first_row_visible: true, last_row_visible: false, scroll_position: null }); one.forget(); });
      its.take(shop);
    }
    forget(): void { this.#beside((one) => one.forget()).forget(); }
    rowText(row: number): string { return this.its.rowText(row); }
    pageText(): string { return this.its.pageText(); }
    get number(): number { return this.its.number; }
    get pages(): unknown { return this.its.pages; }
    get page(): unknown { return this.its.page; }
    get read(): boolean { return this.its.read; }
    get length(): number { return this.its.length; }
    get rows(): unknown { return this.its.rows; }
    get underMouse(): unknown { return this.its.underMouse; }
    get movedFrom(): unknown { return this.its.movedFrom; }
  };
}

test.each([["helper_remembered", "RememberedShop", true], ["helper_remembered", "RememberedShop", false], ["helper_slots", "ShopSlots", true], ["helper_slots", "ShopSlots", false]] as const)(
  "%s: a copy of a %s goes on as the book has it, and neither knows what the other is given (the copy is asked: %s)", (name, kind, turned) => {
    const helpers = { ...HELPERS, [kind]: copied(HELPERS[kind], turned) };
    compared(name, (asks) => answer(helpers, name, asks, isItem));
  });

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

test("a rate takes what ordinary play brings: a late amount, one that cannot be told, and a clock that begins again", () => {
  const { RateTracker } = HELPERS;
  const rate = new RateTracker();
  // Started with the time of a state, which can be later than that of the next event's picture
  rate.add(100.3, 0);
  for (const [time, amount] of [[100.1, 50], [101, 50], [100.5, 10], [120, null], [130, 40]] as const) rate.add(time, amount);
  expect(rate.perHour(140.3)).toBeCloseTo((100 * 3600) / 40, 6); // without the one from before the start
  const none = new RateTracker();
  none.add(5, null);
  expect(none.perHour(100)).toBeNull();
  none.add(50, 1); // so this is the first
  expect(none.perHour(70)).toBeNull();
  // The reader began again after hours
  rate.add(30_000, 5);
  expect(() => { for (const time of [0.5, 3, 40]) rate.add(time, 5); }).not.toThrow();
  // Swapped, which nothing but a mistake can be, it says once, and begins anew
  const swapped = new RateTracker();
  swapped.add(500_000, 800);
  expect(() => swapped.add(40, 806)).toThrow("It takes the time first and then the amount");
  for (const time of [1000, 1060]) swapped.add(time, 5);
  expect(swapped.perHour(1060)).toBe(300);
});

test("late events and a clock that begins again are no error for the other helpers either", () => {
  const { Presence, Stretches, RememberedShop, ShopSlots, lookedAt } = HELPERS;
  const shop = { player_shop: { rows: [], first_row_visible: true, last_row_visible: true } as never };
  const at = (time: number, picture: number | null = time): State => state(shop, { time, picture_time: picture, new_picture_time: picture }) as unknown as State;
  const [presence, stretches, remembered, slots] = [new Presence(9000), new Stretches(), new RememberedShop(), new ShopSlots()];
  for (const now of [at(9000), at(9001, null), at(8990), at(0.2), at(0), at(0.4), state({}, { time: 0.6 }) as unknown as State]) {
    presence.see(now);
    presence.hear({ kind: "exp_progress", stint: 1, time: now.time - 3, sequence: 1, data: { amount: null } } as never);
    presence.hear({ kind: "exp_received", stint: 1, time: now.time - 3, sequence: 1, data: {} } as never);
    presence.sign(now.time - 5, "a click");
    remembered.follow(now);
    slots.follow(now);
    lookedAt(now, "player_shop");
  }
  stretches.begin("pause", 9000);
  stretches.end("pause", 0.5); // begun before the clock began again
  stretches.end("pause", 0.6);
  stretches.add(9, 8);
  expect([stretches.all(), stretches.seconds(9000, 0.5)]).toEqual([[], 0]);
});

test("how long until the player is away can be changed in the middle of a silence, which goes on", () => {
  // As in rust/helpers/src/presence.rs, where the field can be set
  const quiet = (awayAfter: number) => {
    const presence = new HELPERS.Presence(0, { awayAfter });
    /** Pictures without a sign until then, and since when the player is away. */
    const until = (begin: number, end: number): number | null => {
      for (let time = begin; time <= end; time += 1) presence.see(state({}, { time }) as unknown as State);
      return presence.awaySince;
    };
    return { presence, until };
  };
  const shorter = quiet(120);
  expect([shorter.until(1, 50), shorter.presence.awayAfter]).toEqual([null, 120]);
  shorter.presence.awayAfter = 30;
  expect([shorter.presence.awaySince, shorter.presence.awayAfter]).toEqual([null, 30]); // it counts from the next picture
  expect(shorter.until(51, 51)).toBe(0);
  expect(shorter.presence.sign(52, "a click")).toEqual({ start: 0, end: 52, sign: "a click", away: true });
  expect([shorter.until(53, 81), shorter.until(82, 82)]).toEqual([null, 52]);
  const longer = quiet(30);
  expect(longer.until(1, 20)).toBeNull();
  longer.presence.awayAfter = 100;
  expect([longer.until(21, 99), longer.until(100, 100)]).toEqual([null, 0]);
  longer.presence.awayAfter = 500; // who is away already stays so until the next sign
  expect(longer.until(101, 110)).toBe(0);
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
