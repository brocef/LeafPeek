// The player of the Market Analyzer's books (market-book.ts) has to notice each way in which an answer can be wrong, or not be there. Otherwise a plugin that answers wrongly would pass.
import { readFileSync } from "node:fs";
import { gunzipSync, gzipSync } from "node:zlib";
import { playBookInTurn } from "@leafpeek/plugin-kit/testing";
import { describe, expect, test } from "vitest";
import { type Answers, type Asked, type Book, type Fields, type Playing, type Wanted, bookFrom, laidOver, lineFrom, played, storeNow, visitsNow } from "./market-book.js";

const packed = (lines: readonly unknown[], name = "small"): Uint8Array => gzipSync([{ book: name, format: 1, lines: lines.length }, ...lines].map((line) => JSON.stringify(line)).join("\n"));

/** Two runs of a shop that counts what is put in, and a function. */
const LINES = [
  { run: "first", of: "shops" },
  { do: "put", many: 2, then: { gave: 2, visits: { 0: { seen: 2, sold: 0 } } } },
  { do: "sell", many: 1, then: { gave: 1, visits: { 0: { sold: 1 } } } },
  { do: "set", visit: 0, seen: 9 },
  { do: "put", many: 1, then: { gave: 3, visits: {} } },
  { function: "twice", arguments: { n: 4 }, answer: 8 },
  { function: "twice", arguments: { n: 5 }, answer: 10 },
  { run: "second", of: "shops" },
  { do: "put", many: 7, then: { gave: 7, visits: { 0: { seen: 7, sold: 0 } } } },
];
const SMALL = bookFrom(packed(LINES));
const LEAST = { "shops: put": 3, "shops: sell": 1, twice: 2 };

/** `fault`: what one step does to the fields behind the book's back. */
const shops = (fault: (fields: { seen: number; sold: number }, line: Fields) => void = () => {}) => () => {
  const fields = { seen: 0, sold: 0 };
  let all = 0;
  return {
    step(line: Fields) {
      const many = Number(line.many ?? 0);
      if (line.do === "put") fields.seen = all += many;
      if (line.do === "sell") fields.sold += many;
      if (line.do === "set") fields.seen = Number(line.seen);
      if (line.do === "put" && all === 3) fields.seen = 9;
      fault(fields, line);
      return { gave: line.do === "sell" ? many : all };
    },
    told: (visit: number) => visit === 0 ? { ...fields } : undefined,
  };
};
const twice = (given: unknown): number => 2 * (given as { n: number }).n;
const RIGHT: Answers = { runs: { shops: shops() }, functions: { twice } };
const wrongOf = (asked: Partial<Asked>, book: Book = SMALL): string[] => played(book, { answers: RIGHT, least: LEAST, ...asked }).wrong;

describe("the player of the books", () => {
  test("right answers, each counted by its kind", () => {
    expect(played(SMALL, { answers: RIGHT, least: LEAST })).toEqual({ right: LEAST, wrong: [] });
  });

  test("a wrong answer of a function, and the one after it is still asked", () => {
    const wrong = wrongOf({ answers: { ...RIGHT, functions: { twice: (given) => twice(given) === 8 ? 9 : twice(given) } } });
    expect(wrong).toEqual(["line 7, twice: answer: 8 in the book, 9 now", "twice: 1 answers were right, and there are to be 2"]);
  });

  test("what a step gave is wrong: the run ends there, and the next begins anew", () => {
    const begins = () => { const its = shops()(); return { ...its, step: (line: Fields) => line.do === "sell" ? { gave: 5 } : its.step(line) }; };
    expect(wrongOf({ answers: { ...RIGHT, runs: { shops: begins } } })).toEqual(["line 4, shops: sell: then/gave: 1 in the book, 5 now; then/visits/0/sold: 1 in the book, 0 now", "shops: put: 2 answers were right, and there are to be 3", "shops: sell: 0 answers were right, and there are to be 1"]);
  });

  test("what a step gave beside what the book has is wrong too, and so is a visit of which the book never told", () => {
    const begins = (of: (line: Fields) => object, told: (visit: number) => Fields | undefined = () => undefined) => () => {
      const its = shops()();
      return { step: (line: Fields) => ({ ...its.step(line), ...of(line) }), told: (visit: number) => its.told(visit) ?? told(visit) };
    };
    const first = (runs: () => Playing) => wrongOf({ answers: { ...RIGHT, runs: { shops: runs } } })[0];
    expect(first(begins((line) => line.do === "sell" ? { also: 5 } : {}))).toBe("line 4, shops: sell: then/also: nothing in the book, 5 now");
    expect(first(begins((line) => line.do === "sell" ? { also: null } : {}))).toBe("line 4, shops: sell: then/also: nothing in the book, null now");
    // Visits are asked for by `told`, so nothing is compared that stands beside what the step gave
    expect(first(begins(() => ({ visits: "whatever" })))).toBeUndefined();
    expect(first(begins(() => ({}), (visit) => visit === 1 ? { seen: 1 } : undefined))).toBe('line 3, shops: put: then/visits/1: nothing in the book, {"seen":1} now');
    // Also where the book has told of no visit yet, and where the step gave nothing that is a field
    const none = bookFrom(packed([{ run: "one", of: "shops" }, { do: "look", then: {} }]));
    const asks = (gave: unknown, told?: Fields) => wrongOf({ answers: { runs: { shops: () => ({ step: () => gave, told: () => told }) } }, least: { "shops: look": 1 } }, none)[0];
    expect(asks({})).toBeUndefined();
    expect(asks({}, { seen: 1 })).toBe('line 3, shops: look: then/visits/0: nothing in the book, {"seen":1} now');
    for (const gave of [undefined, null, 5, [1]]) expect(asks(gave)).toMatch(/^line 3, shops: look: then: \{\} in the book, .* now$/);
  });

  test("a field that changes too late, and one that changes though the book tells of no change", () => {
    const late = shops((fields, line) => { if (line.do === "sell") fields.sold = 0; });
    expect(wrongOf({ answers: { ...RIGHT, runs: { shops: late } } })[0]).toBe("line 4, shops: sell: then/visits/0/sold: 1 in the book, 0 now");
    const early = shops((fields, line) => { if (line.do === "sell") fields.seen = 3; });
    expect(wrongOf({ answers: { ...RIGHT, runs: { shops: early } } })[0]).toBe("line 4, shops: sell: then/visits/0/seen: 2 in the book, 3 now");
  });

  test("a field that is missing is no null, and one too many is wrong too", () => {
    const book = bookFrom(packed([{ function: "f", arguments: null, answer: { a: null } }]));
    const asks = (now: unknown) => wrongOf({ answers: { functions: { f: () => now } }, least: {} }, book)[0];
    expect(asks({})).toBe("line 2, f: answer/a: null in the book, nothing now");
    expect(asks({ a: null, b: 1 })).toBe("line 2, f: answer/b: nothing in the book, 1 now");
    expect(asks([null])).toMatch(/^line 2, f: answer: /);
  });

  test("what throws is wrong, and no more than that line", () => {
    const wrong = wrongOf({ answers: { ...RIGHT, functions: { twice: (given) => { if (twice(given) === 8) throw new Error("no such number"); return twice(given); } } }, least: { ...LEAST, twice: 1 } });
    expect(wrong).toEqual(["line 7, twice: no such number"]);
  });

  test("a kind that nothing answers has to be named with its step", () => {
    const answers = { runs: RIGHT.runs };
    const { twice: _, ...least } = LEAST;
    expect(wrongOf({ answers, least })).toEqual(["nothing answers twice, and no step is named in which it comes"]);
    expect(wrongOf({ answers, least, later: { twice: "10a" } })).toEqual([]);
    expect(wrongOf({ answers: { functions: RIGHT.functions }, least: { twice: 2 }, later: { shops: "5" } })).toEqual([]);
    expect(wrongOf({ answers: { functions: RIGHT.functions }, least: { twice: 2 } })).toEqual(["nothing answers shops, and no step is named in which it comes"]);
  });

  test("a kind that is to come later and is answered, or is not in the book", () => {
    expect(wrongOf({ later: { twice: "10a" }, least: { "shops: put": 3, "shops: sell": 1 } })).toEqual(["twice is to come later, and something answers it already"]);
    expect(wrongOf({ later: { thrice: "10a" } })).toEqual(["thrice is to come later, and the book does not ask it"]);
  });

  test("too few answers, and a kind without a number", () => {
    expect(wrongOf({ least: { ...LEAST, twice: 3 } })).toEqual(["twice: 2 answers were right, and there are to be 3"]);
    expect(wrongOf({ least: { "shops: put": 3, "shops: sell": 1 } })).toEqual(["twice: nobody says how many answers there are to be"]);
  });

  test("a number of answers that asks for nothing is refused", () => {
    for (const many of [0, -1, 1.5, NaN, Infinity]) expect(wrongOf({ least: { ...LEAST, twice: many } })).toEqual([`twice: at least ${many} answers is no whole number from 1 on`]);
  });

  test("a step cannot come later than its run, whose state is another one without it", () => {
    const { "shops: sell": _, ...least } = LEAST;
    const wrong = wrongOf({ least, later: { "shops: sell": "5" } });
    expect(wrong[0]).toBe("line 4, shops: sell: a step cannot come later, only a whole run or a function");
    // Nor where the whole run comes later
    expect(wrongOf({ answers: { functions: RIGHT.functions }, least: { twice: 2 }, later: { shops: "5", "shops: sell": "6" } })).toEqual(["shops: sell is to come later, and the book does not ask it"]);
  });

  test("a question of a store and what is done to a page can come later, and a step that changes the store cannot", () => {
    const LATER = { values: "7", "page: parts": "9", "page: new": "9" };
    const book = (...more: unknown[]): Book => bookFrom(packed([{ run: "one" }, { at: 1, rows: { visits: { new: [[1]] } } }, { at: 1, ask: "values", given: {}, answer: 5 }, { at: 1, page: 0, new: true }, { at: 1, page: 0, do: "parts", answer: [] },
      { at: 1, ask: "counts", given: {}, answer: 1 }, ...more, { at: 2, ask: "counts", given: {}, answer: 1 }]));
    const asked: string[] = [];
    const store = () => { let many = 0; return { step: (line: Fields) => { asked.push(String(line.ask ?? Object.keys(line)[1])); if ("rows" in line) many += 1; return "ask" in line ? many : null; } }; };
    const asks = (later: Record<string, string>, its = book()) => played(its, { answers: { runs: { store } }, least: { counts: 2 }, later }).wrong;
    expect(asks(LATER)).toEqual([]);
    expect(asked).toEqual(["rows", "counts", "counts"]);
    // What only prepares is no question: it may not be left out in silence either
    for (const [kind, step] of [["store: rows", { at: 2, rows: {} }], ["store: wrote", { at: 2, wrote: {} }]] as const) {
      expect(asks({ ...LATER, [kind]: "6" }, book(step))).toContain(`line ${kind === "store: rows" ? 3 : 8}, ${kind}: a step cannot come later, only a whole run or a function`);
    }
    // Nor behind the name of a question that can wait
    expect(asks(LATER, book({ at: 2, ask: "values", rows: {} }))).toContain("line 8, values: a step cannot come later, only a whole run or a function");
  });

  test("a wanted difference is let through at its line, its place and with its value alone, and has to be there", () => {
    const answers = { ...RIGHT, functions: { twice: (given: unknown) => twice(given) === 8 ? 9 : twice(given) } };
    const one: Wanted = { book: "small", line: 7, at: "answer", now: 9, reason: "so" };
    expect(wrongOf({ answers, wanted: [one] })).toEqual([]);
    for (const other of [{ ...one, line: 8 }, { ...one, at: "answer/0" }, { ...one, now: 10 }]) expect(wrongOf({ answers, wanted: [other], least: { ...LEAST, twice: 1 } })).toHaveLength(2);
    expect(wrongOf({ wanted: [one] })).toEqual(["line 7, answer: this was to differ, and does not so (so)"]);
    expect(wrongOf({ wanted: [{ ...one, book: "another" }] })).toEqual([]);
  });

  test("numbers that JavaScript does not read or would round", () => {
    const line = lineFrom('{"a": [Infinity, -Infinity, 9007199254740993, 9007199254740991, 0.12345678901234567, 1e20], "b": "Infinity of 9007199254740993 \\" NaN"}');
    expect(line).toEqual({ a: [Infinity, -Infinity, 9007199254740993n, 9007199254740991, 0.12345678901234567, 1e20], b: 'Infinity of 9007199254740993 " NaN' });
    const book = { name: "small", lines: [{ number: 2, line: lineFrom('{"function": "f", "answer": 9007199254740993}') }] };
    expect(wrongOf({ answers: { functions: { f: () => 9007199254740992 } }, least: {} }, book)).toEqual(["line 2, f: answer: \"9007199254740993\" in the book, 9007199254740992 now"]);
  });

  test("a book that was cut off, or is none", () => {
    const whole = [{ book: "small", format: 1, lines: 3 }, LINES[0], LINES[1]].map((line) => JSON.stringify(line)).join("\n");
    expect(() => bookFrom(gzipSync(whole))).toThrow("tells of 3 lines, and there are 2");
    expect(() => bookFrom(gzipSync("{}"))).toThrow("no book");
    expect(() => played({ name: "small", lines: SMALL.lines.slice(1) }, { answers: RIGHT, least: LEAST })).toThrow("a step without a run");
  });
});

describe("today's answers over those of a closed book", () => {
  const CLOSED = bookFrom(packed([{ function: "twice", arguments: { n: 4 }, answer: 7 }, { opening: "a file", read_only: 1, answer: 2 }, { run: "a run" }, { ask: "counts", answer: 3 }, { rows: {} }], "closed"));
  const over = (...lines: unknown[]): Book => laidOver(CLOSED, bookFrom(packed(lines, "now")));

  test("take their place, and all else stays", () => {
    const book = over({ line: 2, answer: 8 }, { line: 3, read_only: 5, answer: 6 });
    expect(book.lines.map(({ line }) => [line.read_only, line.answer])).toEqual([[undefined, 8], [5, 6], [undefined, undefined], [undefined, 3], [undefined, undefined]]);
    const answers: Answers = { functions: { twice }, opening: () => ({ read_only: 5, answer: 6 }), runs: { store: () => ({ step: () => 3 }) } };
    expect(played(book, { answers, least: { twice: 1, opening: 1, counts: 1 } }).wrong).toEqual([]);
    expect(played(CLOSED, { answers, least: { counts: 1 } }).wrong).toHaveLength(2);
  });

  test("are refused for a line that is not there, asks nothing, or has two", () => {
    expect(() => over({ line: 9, answer: 8 })).toThrow("does not have: 9");
    expect(() => over({ line: 6, answer: 8 })).toThrow("does not ask that");
    expect(() => over({ line: 2, read_only: 1, answer: 8 })).toThrow("does not ask that");
    expect(() => over({ line: 2 })).toThrow("does not ask that");
    expect(() => over({ line: 2, answer: 8 }, { line: 2, answer: 8 })).toThrow("two answers for one line");
  });
});

describe("the books in the repository", () => {
  const WANTED = JSON.parse(readFileSync(new URL("market-otherwise.json", import.meta.url), "utf8")) as Wanted[];

  /** Every visit and every answer as the book itself has it: so its form is the one that is played here, and nothing in it is passed over. */
  test("can be played from the first line to the last", () => {
    const visits = visitsNow(), answersOf = new Map(visits.lines.map(({ line }) => [line, line.answer]));
    let at = 0;
    const functions = Object.fromEntries(visits.lines.flatMap(({ line }) => typeof line.function === "string" ? [[line.function, () => answersOf.get(next("function"))]] : []));
    const next = (what: string): Fields => { while (!(what in visits.lines[at]!.line)) at += 1; return visits.lines[at++]!.line; };
    const begins = () => {
      const known = new Map<number, Fields>();
      return {
        step(line: Fields) {
          const then = line.then as Fields | undefined;
          for (const [visit, fields] of Object.entries(then?.visits ?? {})) known.set(Number(visit), { ...known.get(Number(visit)), ...fields });
          return then;
        },
        told: (visit: number) => known.get(visit),
      };
    };
    const runs = Object.fromEntries(["visits", "checks", "listed", "hovers", "under"].map((of) => [of, begins]));
    const { right, wrong } = played(visits, { answers: { functions, runs }, least: {} });
    expect(wrong.filter((why) => !why.endsWith("nobody says how many answers there are to be"))).toEqual([]);
    expect(right).toMatchObject({ "listed: take": 987, "visits: see": 7936, "visits: look": 6771, "hovers: look over": 2261, "under: miss": 876, "checks: look": 223, pieces_sold: 517, dates: 154 });
    const some = (...of: string[]) => Object.entries(right).filter(([kind]) => of.some((one) => kind.startsWith(`${one}: `))).reduce((all, [, many]) => all + many, 0);
    expect([some("visits", "checks", "listed", "hovers", "under"), Object.values(right).reduce((all, many) => all + many, 0)]).toEqual([35_401, 36_933]);
  }, 120_000);

  test("have today's answers over the store's closed book", () => {
    const store = storeNow();
    const answered = store.lines.filter(({ line }) => "answer" in line);
    expect([store.lines.length, answered.length, answered.filter(({ line }) => "function" in line).length]).toEqual([12_039, 10_713, 4_408]);
  });

  const MANIFEST = `
name: market_analyzer
title: Market Analyzer
version: 1.0.0
kit: 1
events: [whereabouts_changed]
reads: [player_shop, descriptions, to_sell, dragged_item, character_info]
database: true
settings:
  good_deal_percent: {type: integer, default: -10, minimum: -100, maximum: 0, description: "Good"}
  bad_deal_percent: {type: integer, default: 10, minimum: 0, maximum: 1000, description: "Bad"}
  lookback_days: {type: integer, default: 7, minimum: 1, maximum: 30, description: "Days"}
`;

  /**
   * The kit refuses what no LeafPeek sends, such as a setting beyond its limits or a time of the wrong clock. A plugin that only opens its database gets through the evenings when its empty drawing is put in the place of each answer: so
   * each message is one that the kit takes, and each database can be laid. This goes through the built kit, as every plugin does.
   */
  test.each([["market-played", 283, 18_298], ["market-refused", 36, 2_446]])("%s has only what the kit takes", async (name, runs, messages) => {
    const [head = "", ...lines] = gunzipSync(readFileSync(new URL(`../../rust/books/${name}.jsonl.gz`, import.meta.url))).toString("utf8").trimEnd().split("\n");
    const nothing = { type: "draw", shapes: [], panel: [], data: null };
    const bare = lines.map((text) => {
      const { database: _, log: __, answer, ...line } = JSON.parse(text) as Fields;
      return JSON.stringify({ ...line, answer: answer === null ? null : nothing });
    });
    const clocks: number[] = [];
    const found = await playBookInTurn(async ({ clock, database }) => {
      clocks.push(clock.seconds());
      await database.open("scans.sqlite3");
    }, [head, ...bare].join("\n"), { manifest: MANIFEST, database: { file: "scans.sqlite3" } });
    // In one evening a folder lies in the place of the database
    expect(found.different.map(({ run }) => run)).toEqual(name === "market-played" ? ["the file with the visits cannot be opened"] : []);
    expect([found.runs, found.messages]).toEqual([runs, messages]);
    expect(Math.min(...clocks)).toBeGreaterThan(978_307_200); // 2001
  }, 120_000);

  test("differ on purpose only in the store's own book, each time with a reason", () => {
    expect(WANTED.filter(({ book, reason }) => book !== "market-store" || reason === "")).toEqual([]);
  });
});
