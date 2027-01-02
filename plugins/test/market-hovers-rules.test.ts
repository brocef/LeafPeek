// Single rules of the Market Analyzer on hovers and on the item under the mouse: the tests that stand beside the code in Rust, and what no question to both versions can ask. The questions are in market-hovers.test.ts.
import { readFileSync } from "node:fs";
import type { Unread } from "@leafpeek/plugin-kit";
import { expect, test } from "vitest";
import type { Check, Stat } from "../market_analyzer/checks.js";
import { Hover, type Numbers, Places, REASONS, type Sight, agrees, fits } from "../market_analyzer/hovers.js";
import { lookedAt, unreadPlace } from "../market_analyzer/pairing.js";
import type { Row } from "../market_analyzer/rows.js";
import { type SeenItem, UnderMouse, codesOf, everyCode, notRead, numbersUnread } from "../market_analyzer/under-mouse.js";
import { LEAFPEEK } from "./market-leafpeek.js";

const NOTHING_READ: Numbers = { name: null, improved: null, gender: null, typeShown: null, stats: null, slots: null };

// --- hovers.rs ---

/** The number behind the name and the gender are read with the name. null is "not read" where the number is null, and else "no gender"; 0 is "no number". */
test("a check is spoken against only by what both know", () => {
  type Said = readonly [improved: number | null, gender: string | null];
  const stats = (dex: number): readonly Stat[] => [["DEX", dex, dex - 6], ["Weapon Def.", 83, 0]];
  const numbers = (name: string | null, [improved, gender]: Said, dex: number, slots: number): Numbers => ({ name, improved, gender, typeShown: null, stats: stats(dex), slots });
  const check = ([improved, gender]: Said): Check =>
    ({ name: "Blue Avenger", id: null, price: 1_200_000, perBundle: 1, stats: stats(9), slots: 0, improved, gender, typeShown: null, read: 1, sold: false, ended: null, spot: null, soldHere: false });
  const agree = (here: Said, there: Said): boolean => agrees(numbers(here[0] === null ? null : "Blue Avenger", here, 9, 0), check(there));
  const unread: Said = [null, null], six: Said = [6, null];
  expect([agree(unread, unread), agree(six, unread), agree([0, "M"], unread), agree(unread, [6, "M"])]).toEqual([true, true, true, true]);
  const every: readonly Said[] = [six, [0, null], [6, "M"], [0, "F"]];
  expect(every.map((one) => every.map((other) => agree(one, other)))).toEqual(every.map((one) => every.map((other) => one === other)));
  const against = [numbers("Blue Avenger", six, 6, 0), numbers(null, unread, 9, 1), numbers("Steel Shield", six, 9, 0), { ...numbers("Blue Avenger", six, 9, 0), stats: null, slots: null }];
  expect(against.map((its) => agrees(its, check(unread)))).toEqual([false, false, false, true]);
});

const hoverOf = (sight: Partial<Sight>, unread: readonly number[]): Hover =>
  new Hover(LEAFPEEK, {
    sight: { points: [[5, 130]], top: 300, places: [], numbers: NOTHING_READ, atEdge: false, exact: false, place: [0, 0], ...sight },
    page: "top", last: 1, before: new Set(), read: new Map(), unread: new Set(unread), length: 0, dim: null, plain: new Set(),
  });

/** For an hour there is one entry for each thing that two pictures did not show, and the last stands at the end. */
test("a mouse held still makes no long list", () => {
  const hover = hoverOf({}, []), without = (row: number) => ({ unread: new Set([row]), dim: null, over: new Set<number>() });
  for (let picture = 0; picture < 14_400; picture += 1) hover.adds(without(picture % 7 === 6 ? 1 : 0)); // something lies over another row in every seventh
  expect([hover.pairs.length, hover.lately()]).toEqual([2, without(0)]);
});

/** Row 0 is not read, and ends at 36. A box that reaches up to it can cover it. */
test.each([[300, false], [50, true]])("rows between the description and the hovered row may be covered by it: one that begins at %d", (top, isClear) => {
  const places = [0, 40, 80, 120].map((y) => [0, y, 199, 36] as const);
  expect(lookedAt([5, 130], places.map(unreadPlace))).toContain(3);
  expect([hoverOf({ top, places }, [0]).isClearAbove(3), hoverOf({ top, places }, []).isClearAbove(3)]).toEqual([isClear, true]);
});

// --- under_mouse.rs ---

test("an item that is taken up again after a box that did not read has no name", () => {
  const under = new UnderMouse(LEAFPEEK);
  const seen = (name: string): SeenItem =>
    ({ numbers: { ...NOTHING_READ, name, improved: 0 }, on: { rows: new Set(), page: null }, why: null, sure: true, at: null, waits: false, parts: [], codes: [], every: [], made: null });
  under.see(9.5, seen("Brown Skullcap"), false);
  under.see(10, seen("Brown Skullcap"), false);
  expect(under.name(10)).toBe("Brown Skullcap");
  under.seeBox("no_name");
  expect(under.name(10.5)).toBeNull();
  // Its check is made now, so the page says so of it; but the box before could be another item's
  under.miss(11, { made: { row: null, spot: null }, waits: false, holds: true, already: false });
  expect([under.lines(11)[0], under.name(11)]).toEqual(["Brown Skullcap", null]);
  under.see(11.3, seen("Red Potion"), false);
  expect(under.name(11.3)).toBeNull();
  under.see(11.5, seen("Red Potion"), false);
  expect(under.name(11.5)).toBe("Red Potion");
  under.miss(12, { made: null, waits: false, holds: false, already: false });
  expect([under.name(13.9), under.name(14)]).toEqual(["Red Potion", null]);
});

// --- rust/market/tests/unread_parts.rs ---

const part = (reader: string, name: string, code: string, facts: Unread["facts"]): Unread => ({ reader, part: name, code, facts, place: null });
const inBox = (box: number, name: string, code: string): Unread => part("descriptions", name, code, { box, line: 4 });
const said = (unread: readonly Unread[]): [codes: string[], words: string[], every: string[]] => {
  const numbers = numbersUnread(unread);
  return [codesOf(numbers).map(([, its, code]) => `${its} ${code}`), notRead(numbers), everyCode(unread).map(([, its, code]) => `${its} ${code}`)];
};

test("only the numbers of the hovered item are told", () => {
  const unread = [
    inBox(2, "stat", "value_unread"), // the worn item's
    part("player_shop", "stat", "unread", { box: 1 }), // another reader's
    inBox(1, "name", "covered"), // no number
    inBox(1, "stat", "word_unread"), // the numbers do without it
    inBox(1, "box", "no_name"), // the box itself
    part("descriptions", "stats", "no_type", {}), // of no box
    inBox(1, "stat", "sum_differs"),
    inBox(1, "stat", "sum_differs"),
  ];
  expect(said(unread)).toEqual([["stat sum_differs"], ["Line 4 of its stats", "Line 4 of its stats"], ["name covered", "stat word_unread", "stat sum_differs"]]);
});

test("where only some lines were not found their code alone is told", () => {
  const some = inBox(1, "stats", "no_last_line");
  expect(said([some, inBox(1, "jobs", "unread")]).slice(0, 2)).toEqual([["stats no_last_line"], ["Some lines of its stats", "The row of its jobs"]]);
  // Another part is named first, so each code is told
  expect(said([some, inBox(1, "stat", "unread")]).slice(0, 2)).toEqual([["stats no_last_line", "stat unread"], ["Line 4 of its stats", "Some lines of its stats"]]);
});

// --- What no question to both versions can ask ---

test("the reasons of a report are those that LeafPeek takes, no more and no fewer", () => {
  const text = readFileSync(new URL("../../rust/telling/src/readings_file.rs", import.meta.url), "utf8");
  const [, many, list = ""] = /pub const REASONS: \[&str; (\d+)\] = \[([^\]]*)\]/.exec(text) ?? [], theirs = [...list.matchAll(/"([^"]*)"/g)].map(([, code]) => code);
  expect(theirs).toHaveLength(Number(many));
  expect([...REASONS].sort()).toEqual(theirs.sort());
});

test("a gender that the kit refuses fits no piece and breaks nothing", () => {
  const piece = LEAFPEEK.equipment.of("Work Gloves")[0]!, stats = Object.entries(piece.stats).map(([stat, total]): Stat => [stat, total, 0]);
  const fit = (gender: string | null): boolean => fits({ ...NOTHING_READ, name: "Work Gloves", gender, stats, slots: 5 }, "Work Gloves", LEAFPEEK);
  expect([fit(null), fit("X")]).toEqual([true, false]);
});

const frozen = <T>(value: T): T => {
  if (typeof value === "object" && value !== null && !Object.isFrozen(value)) Object.values(Object.freeze(value)).forEach(frozen);
  return value;
};

/** Rust copies what it is given. Here the same objects are kept, so nobody may change them, and sets are looked at before and after. */
test("pictures that are handed in stay as they are, and so does what was told", () => {
  const places = new Places(LEAFPEEK), list = frozen({ number: 1, page: "top" as const, read: true });
  const row = (name: string, price: number, sold = false): Row => ({ name, id: null, category: "Equip", price, perBundle: 1, count: 1, sold });
  const numbers: Numbers = { ...NOTHING_READ, name: "War Bow", improved: 0 }, inView = new Set([0, 1]), plain = new Set<number>();
  const open = (numbers: Numbers): Sight => ({ points: [[50, 60]], top: 83, places: [[5, 0, 199, 36], [5, 40, 199, 36]], numbers, atEdge: false, exact: true, place: [40, 96] });
  const look = (now: number, rows: readonly Row[], sight: Sight | null) => places.look(list, { now, rows: frozen(rows), open: frozen(sight), inView, plain });
  look(1, [row("Blue Moon", 5), row("War Bow", 7)], null);
  look(2, [row("Blue Moon", 5), row("War Bow", 7)], open(numbers));
  const ties = frozen(look(3, [row("Blue Moon", 5), row("War Bow", 7)], open(numbers))), told = frozen(places.found), shown = places.shown()!;
  expect(ties).toEqual([{ spot: { page: "top", row: 1 }, row: row("War Bow", 7), numbers, fits: false }]);
  look(4, [row("Blue Moon", 5), row("War Bow", 7, true)], open(numbers));
  look(5, [row("War Bow", 7)], null);
  expect([told?.row.sold, [...shown.on.rows], [...inView], [...plain]]).toEqual([false, [1], [0, 1], []]);
});
