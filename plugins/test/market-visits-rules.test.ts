// Single rules of the Market Analyzer on visits, and on looks at shops without a name: the tests that stand beside the code in Rust, those of `unnamed_shop.rs` that need no store, and what no question to both versions can ask.
// The questions are in market-visits.test.ts.
import { afterEach, expect, test, vi } from "vitest";
import { Checks } from "../market_analyzer/checks.js";
import { type OneLook, Looks } from "../market_analyzer/looks.js";
import { type Button, type Look, type Row, lookOf } from "../market_analyzer/rows.js";
import { Visit } from "../market_analyzer/visit.js";
import { type Context, Visits } from "../market_analyzer/visits.js";
import { Counted } from "../market_analyzer/small.js";
import { Keyed } from "../market_analyzer/ordered.js";
import { Waiting } from "../market_analyzer/pictures.js";
import { type Answers, played, visitsNow, written } from "./market-book.js";
import { LEAFPEEK } from "./market-leafpeek.js";
import { ofOneProgram, visitsRun } from "./market-visits-asked.js";

const [TITLE, ME] = ["Cheap wares", "Hero A"];
/** The computer's clock when LeafPeek's shows 0. */
const START = 1_767_300_000;

const row = (name: string, its: Partial<Row> = {}): Row => ({ name, id: null, category: "Etc", price: 100, perBundle: 1, count: 1, sold: false, ...its });
const NOTHING_READ = lookOf({ own_open: null });
/** Another player's shop with these rows, whose name does not read. */
const shop = (...rows: string[]): Look => ({ ...NOTHING_READ, title: TITLE, rows: rows.map((name) => row(name)), buyItem: true });
/** The same with the button covered. */
const covered = (...rows: string[]): Look => ({ ...shop(...rows), buyItem: false });
const own = (button: Button, ...rows: string[]): Look => ({ ...covered(...rows), button });
const named = (seller: string): Look => ({ ...shop("Opal"), seller });
const contextIn = (server: string | null = null): Context => ({ server, channel: null, map: null, character: ME });
const NO_WORLDS = (): string[] => [];

// --- looks.rs ---

type Shown = readonly [at: number, look: Look | null, server?: string | null];

/** The looks that these pictures give, each picture so many seconds after the first, with the names of their rows. The last picture ends with the plugin. */
function lookedAt(pictures: readonly Shown[]): string[][] {
  const looks = new Looks(), found = new Set<OneLook>();
  for (const [at, look, server = null] of pictures) {
    const its = looks.see(look, contextIn(server), { now: START + at, picture: at });
    if (its) found.add(its);
  }
  const last = looks.end();
  if (last) found.add(last);
  return [...found].map(({ rows }) => rows.elements().map(({ name }) => name));
}

test("a shop without a name is a look with its rows", () => {
  expect(lookedAt([[0, shop("Opal", "Garnet")], [1, null]])).toEqual([["Opal", "Garnet"]]);
  // The pages of the list turned down and up, with a row at the page's end that another page has once more
  expect(lookedAt([[0, shop("Opal", "Garnet")], [1, shop("Topaz", "Opal", "Opal")], [2, shop("Opal", "Garnet")]])).toEqual([["Opal", "Opal", "Garnet", "Topaz"]]);
});

test("a row counts only from a picture with the button", () => {
  expect(lookedAt([[0, covered("Opal")], [1, covered("Opal")], [2, null]])).toEqual([]);
  // Of three pages the one in the middle never showed it, neither before nor after it did
  expect(lookedAt([[0, shop("Opal")], [1, covered("Garnet")], [2, covered("Garnet")], [3, shop("Topaz")]])).toEqual([["Opal", "Topaz"]]);
});

test("a shop whose title does not read is none", () => {
  const untitled: Look = { ...shop("Garnet"), title: null };
  expect(lookedAt([[0, untitled], [1, null]])).toEqual([]);
  expect(lookedAt([[0, { ...untitled, title: "" }]])).toEqual([]);
  expect(lookedAt([[0, shop("Opal")], [1, untitled], [2, shop("Topaz")]])).toEqual([["Opal", "Topaz"]]); // it adds nothing, and ends nothing
});

test.each(["open", "stocking"] as const)("nothing of the own shop gets in, whichever comes first: %s", (button) => {
  expect(lookedAt([[0, own(button, "Pearl")], [1, null]])).toEqual([]);
  // The other's first, and the own button reads in its third picture only
  expect(lookedAt([[0, shop("Opal")], [1, covered("Opal", "Pearl")], [2, covered("Opal", "Pearl")], [3, own(button, "Opal", "Pearl")]])).toEqual([["Opal"]]);
  // The own first, with its button covered to the end, or read before
  const after: Shown[] = [[0, covered("Opal", "Pearl")], [1, covered("Opal", "Pearl")], [2, shop("Opal")]], mine: Shown = [-1, own(button, "Opal", "Pearl")];
  expect(lookedAt(after)).toEqual([["Opal"]]);
  expect(lookedAt([mine, ...after])).toEqual([]);
  expect(lookedAt([mine, after[0]!, [0.5, null], ...after.slice(1)])).toEqual([["Opal"]]); // once the shop was out of sight
});

test("after the own shop by its name no look begins either", () => {
  expect(lookedAt([[0, named(ME)], [3, shop("Opal")]])).toEqual([]);
  expect(lookedAt([[0, named("Seller")], [3, shop("Opal")]])).toEqual([["Opal"]]);
});

test("a name that is covered for a moment leaves no look", () => {
  const away = (seconds: number): number => {
    const middle = Array.from({ length: Math.ceil(seconds * 4) }, (_, at): Shown => [10 + at / 4, shop("Opal")]);
    return lookedAt([[0, named("Seller")], ...middle, [10 + seconds, named("Seller")]]).length;
  };
  expect([away(1.9), away(2.1)]).toEqual([0, 1]);
  expect(lookedAt([[0, shop("Opal")], [0.5, null]])).toHaveLength(1); // without the name's return it is one, however short
});

test("a look ends when the shop is out of sight, or another one", () => {
  const one = shop("Opal");
  expect(lookedAt([[0, one], [1, one], [2, one]])).toHaveLength(1);
  expect(lookedAt([[0, one], [1, null], [2, one]])).toHaveLength(2);
  expect(lookedAt([[0, one], [1, { ...shop("Garnet"), title: "Another" }]])).toEqual([["Opal"], ["Garnet"]]);
  // The world becomes known, and is out of sight again: the same shop. Then it is another one
  const worlds: Shown[] = [[0, one, null], [1, one, "Windia"], [2, one, null], [3, one, "Windia"]];
  expect(lookedAt(worlds)).toHaveLength(1);
  expect(lookedAt([...worlds, [4, one, null], [5, one, "Bera"]])).toHaveLength(2);
});

test("a look is written after 2 seconds, every 10, and at its end", () => {
  const looks = new Looks(), written: number[] = [];
  let open: OneLook | null = null;
  for (let at = 0; at <= 25; at += 0.25) {
    const look = looks.see(shop("Opal"), contextIn(), { now: START + at, picture: at });
    if (!look) continue;
    expect([look.started, look.seen]).toEqual([START, START + at]);
    open = look;
    written.push(at);
  }
  expect([written, looks.isRecorded]).toEqual([[2, 12, 22], false]); // nobody gave it a number yet
  open!.number = 1;
  expect(looks.isRecorded).toBe(true);
  expect([looks.see(null, contextIn(), { now: START + 26, picture: 26 }), looks.isRecorded]).toEqual([open, false]);
});

/** The core sends a state more often than pictures are taken, also one without the shop before the first picture without it. */
test("a state with the same picture changes nothing", () => {
  const looks = new Looks(), shown = shop("Opal");
  let now = START;
  const see = (look: Look | null, picture: number | null): boolean => looks.see(look, contextIn(), { now: (now += 0.1), picture }) !== null;
  expect([see(shown, 5), see(null, 5), see(null, 6)]).toEqual([false, false, true]);
  // An older one, beside a shop that was read in a newer picture already
  expect([see(shown, 7), see(null, 6.5), looks.title]).toEqual([false, false, TITLE]);
  expect([see(null, 6.6), see(shown, 7), looks.title]).toEqual([false, false, TITLE]);
  expect([see(null, 8), see(shown, 7.5), looks.end()]).toEqual([true, false, null]); // and none begins by one
  // Where no picture comes any more, the look ends, but after the own shop nobody knows that it was out of sight
  expect([see(own("open"), 9), see(null, null), see(shown, 11), looks.end()]).toEqual([false, false, false, null]);
});

/** The computer's clock goes back by 100 seconds in a look, and the seller's name reads some seconds later. */
test.each([[true, [2, 12]], [false, [2.25, 12.25]]])("a clock that is set back loses no look: with pictures %s", (hasPictures, expected) => {
  const momentAt = (at: number, back: number) => ({ now: START + at - back, picture: hasPictures ? at : null });
  let looks = new Looks();
  const written: number[] = [];
  for (let at = 0; at <= 15; at += 0.25) if (looks.see(shop("Opal"), contextIn(), momentAt(at, at < 1 ? 0 : 100))) written.push(at);
  expect(written).toEqual(expected); // without a picture's time the moment of the change counts as none
  looks = new Looks();
  for (let at = 0; at <= 5; at += 1) looks.see(shop("Opal"), contextIn(), momentAt(at, at < 1 ? 0 : 100));
  expect(looks.see(named("Seller"), contextIn(), momentAt(6, 100))).not.toBeNull();
});

/** Whether the shop is said to be recorded after each picture, once the look has a number. */
function said(): (look: Look) => boolean {
  const looks = new Looks(), all = new Set<OneLook>();
  let at = 0;
  return (look) => {
    at += 20; // so that each picture has the look written
    const its = looks.see(look, contextIn(), { now: START + at, picture: at });
    if (its) all.add(its);
    for (const one of all) one.number = 1;
    return looks.isRecorded;
  };
}

test("a page that never showed the button is not said to be recorded", () => {
  const says = said();
  says(shop("Opal", "Garnet"));
  expect(says(shop("Opal", "Garnet"))).toBe(true);
  // The mouse on the button, a description over the rows, and the title out of sight
  expect([says(covered("Opal", "Garnet")), says(covered("Garnet")), says(covered()), says({ ...covered("Opal"), title: null })]).toEqual([true, true, true, true]);
  // Another page, of which one row was on the page before
  expect([says(covered("Garnet", "Topaz")), says(covered()), says({ ...shop("Garnet", "Topaz"), title: null })]).toEqual([false, false, false]);
  expect([says(covered("Opal")), says(shop("Garnet", "Topaz")), says(covered("Garnet", "Topaz"))]).toEqual([true, true, true]);
});

test("a row that is covered for a moment changes no words", () => {
  const says = said();
  const page = (rows: readonly (string | null)[], scrolled: number, buyItem: boolean): boolean =>
    says({ ...shop(), rows: rows.map((name) => name && row(name)) as (Row | null)[], firstRowVisible: scrolled === 0, lastRowVisible: false, scrollPosition: scrolled, buyItem });
  page(["Opal", "Garnet"], 0, true);
  expect(page(["Opal", "Garnet"], 0, true)).toBe(true);
  for (const rows of [["Opal", "Topaz"], ["Opal", null], [null, null], [null, "Topaz"], ["Opal", null]]) expect(page(rows, 62, false), String(rows)).toBe(false);
  // Back on the page before, where the same place is covered, that row says nothing any more
  expect(page(["Opal", null], 0, false)).toBe(true);
  expect([page(["Opal", "Topaz"], 62, false), page(["Opal", "Topaz"], 62, true), page(["Opal", null], 62, false)]).toEqual([false, true, true]);
});

// --- unnamed_shop.rs, what needs no store ---

const frozen = <T>(value: T): T => {
  if (typeof value === "object" && value !== null && !Object.isFrozen(value)) Object.values(Object.freeze(value)).forEach(frozen);
  return value;
};

/** All that stands in the visits and the looks that come of these pictures, as in the plugin: each picture goes to the looks, and then to the visits. */
function evening(pictures: readonly Shown[], withLooks = true) {
  const visits = new Visits(LEAFPEEK), looks = new Looks(), found = new Set<Visit>(), kept = new Set<OneLook>();
  for (const [at, look, server = null] of pictures) {
    const moment = frozen({ now: START + at, picture: at }), context = frozen(contextIn(server));
    const its = withLooks ? looks.see(frozen(look), context, moment) : null;
    if (its) kept.add(its);
    for (const [visit] of visits.see(frozen(look), context, moment, NO_WORLDS)) if (visit.recorded) found.add(visit);
  }
  const last = looks.end();
  if (last) kept.add(last);
  return {
    visits: [...found].map(({ seller, title, started, seen, rows }) => ({ seller, title, started, seen, rows: rows.elements().map(({ name, count }) => `${name} ${count}`) })),
    looks: [...kept].map(({ rows }) => rows.elements().map(({ name }) => name)),
  };
}

/** The same window in pictures a quarter of a second apart, up to but without the end. */
const watched = (from: number, to: number, look: Look | null): Shown[] => Array.from({ length: (to - from) * 4 }, (_, at) => [from + at / 4, look]);

/** Nothing tells for certain that the first shop was the seller's. */
test("the rows of a shop without a name never go to the seller who comes next", () => {
  const found = evening([...watched(0, 5, shop("Opal", "Garnet")), ...watched(5, 10, { ...shop("Opal", "Topaz"), seller: "Seller A" }), ...watched(10, 15, null)]);
  expect([found.visits.map(({ rows }) => rows), found.looks]).toEqual([[["Opal 1", "Topaz 1"]], [["Opal", "Garnet"]]]);
});

test("nothing is kept of the own shop without its name", () => {
  const mine = own("open", "Pearl");
  const found = evening([...watched(0, 5, mine), ...watched(5, 6, null), ...watched(6, 9, shop("Opal")), ...watched(9, 15, { ...mine, button: "unread" }), ...watched(15, 20, null)]); // at last its button never reads
  expect(found).toEqual({ visits: [], looks: [["Opal"]] });
});

test("every visit is as without the looks, and nothing that is handed in is changed", () => {
  const sells = (count: number, seller: string | null): Look => ({ ...shop(), seller, rows: [row("Opal", { count }), row("Garnet")], firstRowVisible: true, lastRowVisible: true });
  const pictures = [
    ...watched(0, 4, sells(9, "Seller A")), ...watched(4, 8, sells(9, null)), ...watched(8, 12, sells(7, "Seller A")), ...watched(12, 15, null), ...watched(15, 19, { ...sells(9, ME), button: "stocking" }),
    ...watched(19, 23, { ...sells(9, ME), button: "open" }), ...watched(23, 27, { ...sells(5, ME), button: "open" }), ...watched(27, 28, null), ...watched(28, 31, shop("Topaz")), ...watched(31, 34, null),
  ];
  const [both, alone] = [evening(pictures), evening(pictures, false)];
  expect([both.visits.length, both.looks.length]).toEqual([3, 2]); // that there was something to compare
  expect(both.visits).toEqual(alone.visits);
});

// --- What is handed over ---

afterEach(() => void vi.restoreAllMocks());

const sealed = new WeakSet<object>();
const refuses = (): never => { throw new Error("what was handed over is changed"); };

/** Nothing in it can be changed afterwards, all the way down. Of the plugin's own classes only those that hold data are gone into: `Checks` goes on changing by itself. */
function seal(value: unknown): void {
  if (typeof value !== "object" || value === null || sealed.has(value)) return;
  const form = Object.getPrototypeOf(value) as unknown, hasEntries = [Map, Set, Counted, Keyed].some((its) => value instanceof its);
  if (!hasEntries && !(value instanceof Waiting) && form !== Object.prototype && form !== Array.prototype && form !== null) return;
  sealed.add(value);
  if (hasEntries) {
    for (const name of ["set", "add", "atLeast", "delete", "clear", "retain"]) if (name in value) Object.defineProperty(value, name, { value: refuses });
    for (const entry of (value as Map<unknown, unknown>).entries()) seal(entry);
  }
  Object.values(value).forEach(seal);
  Object.freeze(value);
}

/** Rust copies what it keeps, and the checks and hovers here keep the very objects that they are given. So a visit makes a new one where it changes something. */
test("nothing that a visit hands over is changed afterwards", () => {
  const handed = { checks: 0, pictures: 0, answers: 0 };
  /** Seals what goes into these functions, and what comes out of them. */
  const watch = (form: object, names: readonly string[], counts: keyof typeof handed): void => {
    for (const name of names) {
      const real = (form as Record<string, (...given: unknown[]) => unknown>)[name]!;
      vi.spyOn(form as Record<string, (...given: unknown[]) => unknown>, name).mockImplementation(function (this: unknown, ...given: unknown[]) {
        given.forEach(seal);
        handed[counts] += 1;
        const answer = real.apply(this, given);
        seal(answer);
        return answer;
      });
    }
  };
  watch(Checks.prototype, ["hold", "topNow", "before", "doubtful", "lastRead", "firm"], "checks");
  watch(Visit.prototype, ["places", "sight", "seenSold", "counted"], "answers");
  // And all that stands in a visit after a step, but for its counted rows, to which the visit itself adds
  let seen = new Set<Visit>();
  const { see } = Visits.prototype;
  vi.spyOn(Visits.prototype, "see").mockImplementation(function (this: Visits, ...given) {
    given.forEach(seal);
    handed.pictures += 1;
    const out = see.apply(this, given);
    for (const visit of [...out.map(([one]) => one), ...(this.open ? [this.open] : [])]) seen.add(visit);
    return out;
  });
  const run = (): ReturnType<typeof visitsRun> => {
    const { step, told } = visitsRun();
    seen = new Set();
    return {
      step: (line) => {
        const gave = step(line);
        for (const { top, held, earlier, stacks, order, unsure, certain, watched, rows, last } of seen) [top, held, earlier, stacks, order, unsure, certain, watched.sales, watched.pages, rows.keys(), last.keys()].forEach(seal);
        return gave;
      },
      told,
    };
  };
  const answers: Answers = { runs: { visits: run }, functions: {} };
  const ours = (wrong: readonly string[]): string[] => wrong.filter((one) => one.startsWith("line"));
  for (const book of [visitsNow(), written("market-visits-cases", new URL("market-visits-cases.jsonl.gz", import.meta.url))]) expect(ours(played(ofOneProgram(book).book, { answers, least: {} }).wrong).slice(0, 3)).toEqual([]);
  expect(Math.min(...Object.values(handed))).toBeGreaterThan(5000); // that there was something to change
}, 120_000);

/** It may not, and this is why: the first visit has ended, and nobody is told. */
test("a question to the store that fails in the middle of a picture loses the visit that ended with it, and nothing after it", () => {
  const visits = new Visits(LEAFPEEK);
  const see = (at: number, seller: string, server: string | null, known = NO_WORLDS) => visits.see(named(seller), contextIn(server), { now: START + at, picture: at }, known).map(([visit, ended]) => [visit.seller, visit.server, ended]);
  see(0, "Seller A", "Bera");
  expect(see(1, "Seller B", null)).toEqual([["Seller A", "Bera", true], ["Seller B", null, false]]);
  expect(() => see(2, "Seller A", null, () => { throw new Error("the store is full"); })).toThrow("the store is full");
  expect(visits.open).toBeNull();
  expect(see(3, "Seller A", null)).toEqual([["Seller A", "Bera", false]]); // it goes on, and nobody was told that the visit of Seller B ended
  expect(see(4, "Seller B", null)).toEqual([["Seller A", "Bera", true], ["Seller B", null, false]]);
});

// --- What no question asks ---

/** The questions tell of them in another order. As the `BTreeSet` in Rust: also by a letter's code and not by JavaScript's units, and a world that is an empty text is one. */
test("the shops that are being stocked come by their sellers and worlds, however they were told", () => {
  const visits = new Visits(LEAFPEEK), inOrder = [["A", null], ["A", ""], ["A", "Bera"], ["A", "Scania"], ["Z", null], ["a", "Bera"], ["\ue000", null], ["\u{1f341}", null]] as const;
  visits.told([4, 7, 3, 0, 6, 2, 5, 1].map((at) => ({ seller: inOrder[at]![0], server: inOrder[at]![1] })));
  expect(visits.stocked.map(({ seller, server }) => [seller, server])).toEqual(inOrder);
  visits.told([{ seller: "B", server: null }]);
  expect(visits.stocked.map(({ seller }) => seller)).toEqual(["A", "A", "A", "A", "B", "Z", "a", "\ue000", "\u{1f341}"]);
});

/** As many visits without a channel as are remembered: the oldest is left out once one more comes. */
test("a channel that is read late goes to the newest 500 visits", () => {
  const visits = new Visits(LEAFPEEK), found: Visit[] = [];
  for (let at = 0; at <= 500; at += 1) for (const [visit, ended] of visits.see(named(`Seller ${at}`), contextIn(), { now: START + at, picture: at }, NO_WORLDS)) if (!ended) found.push(visit);
  expect(found).toHaveLength(501);
  const placed = visits.place(null, 7, 0);
  expect([placed.length, placed[0] === found[1], found[0]!.channel, found[500]!.channel]).toEqual([500, true, null, 7]);
  expect(visits.place(null, 8, 0)).toEqual([]); // each is told once
});
