// No damaged value in a stored record may stop a later visit. Another program can have written it, or a disk can have changed it, and the file is sound all the same. What a damaged record then means is in market-store.test.ts.
import { describe, expect, test } from "vitest";
import type { DatabaseProblem } from "@leafpeek/plugin-kit";
import { databaseError } from "../../web/plugin-kit/src/database-error.js";
import { type Asked, readable } from "../market_analyzer/store/before.js";
import { FILE } from "../market_analyzer/store/opening.js";
import { makeTables } from "../market_analyzer/store/tables.js";
import { writeVisit } from "../market_analyzer/store/writing.js";
import { opened } from "./market-database.js";
import { LEAFPEEK } from "./market-leafpeek.js";
import { ANOTHER, Game, ME, OTHER, START, laid, shop } from "./market-reader.js";

const PLACES = `'[[1, "Opal", 800, 1, 9, 0, 0]]'`, then = START - 300;
const visit = (id: number, seller: number, own: number): string => `insert into visit values (${id}, ${seller}, 1, 1, 'Market', 'Wares', ${then + id}, ${then + id + 20}, 1, ${own}, 1, 1, 1, 1)`;
/** A shop by its places, one by its slots, the own one in an evening of two parts, one that is being stocked, and a shop without a name. */
const STORE = [`insert into seller(name) values ('${OTHER}'), ('Seller B'), ('${ME}')`, "insert into world(name) values ('Scania'), ('Bera')", "insert into seller_world values (1, 1), (2, 1), (3, 1)",
  "insert into item(name, number, category) values ('Opal', null, 'Etc'), ('Subi Throwing-Stars', 2070000, 'Use')", visit(1, 1, 0), visit(2, 2, 0), visit(3, 3, 1), visit(4, 3, 1),
  ...[1, 2, 3, 4].map((id) => `insert into offer values (1, ${id}, 1, 800, 1, 9, 0, 1, null), (2, ${id}, 2, 9000, 1, 700, 0, 1, null)`), ...[1, 3, 4].map((id) => `insert into place values (${id}, 1, ${PLACES})`),
  "insert into slot values (2, 1, 1, 1, 800, 1, 9, 0, 5, null), (2, 2, null, 1, null, null, null, null, null, null)", `insert into counted values (3, ${then + 3}, '[]'), (4, ${then + 3}, '[["Opal", 800, 2]]')`, "insert into sale values (1, 5, 4, 1, 800, 2)",
  "insert into stocked values ('Hero B', 'Scania')", `insert into unnamed values (1, 1, 1, 'Market', 'Ores', ${then}, ${then})`, "insert into unnamed_offer values (1, 1, 1, 800, 1, 3, 0, 1)",
  `insert into totals values (1, '[["STR", 5]]')`, `insert into stats values (1, '[["STR", 5, 0]]', 1)`, "insert into looked(item, visit, n, price, per_bundle, stats, slot) values (1, 1, 1, 800, 1, 1, 1)"];

describe("whatever one value of a stored record is, later visits are written", () => {
  const VALUES = ["9223372036854775807", "-9223372036854775808", "9007199254740992", "9e999", "'text'", "'[]'", "cast(x'ff41' as text)", "x'41'", "null", "0", "-1", "1.5"];
  const TABLES = ["item", "world", "seller", "seller_world", "visit", "offer", "sale", "slot", "place", "counted", "stocked", "unnamed", "unnamed_offer", "looked", "stats", "totals", "sqlite_sequence"];
  const stars = (price: number): readonly [string, number, object] => ["Subi Throwing-Stars", 650, { id: 2_070_000, category: "Use", price }];

  test.each(TABLES)("%s", async (table) => {
    const { db } = await opened();
    makeTables(db);
    const columns = db.ask<{ name: string }>(`pragma table_info(${table})`).map(({ name }) => name);
    await db.close();
    const wrong: unknown[] = [], SAID = `${FILE} is damaged. `;
    for (const column of columns) for (const value of VALUES) {
      const folder = await laid(...STORE, `update or ignore ${table} set ${column} = ${value}`).catch(() => null); // SQLite itself takes only whole numbers as the number of a row
      if (!folder) continue;
      const game = await Game.start(folder);
      for (const count of [6, 5]) {
        await game.look(shop(OTHER, [["Opal", count], stars(9100 + count)]), 4);
        await game.look(shop("Seller B", [["Opal", count], stars(9100 + count)]), 4);
        await game.look(shop(ME, [["Opal", count], stars(9100 + count)], { own: "open" }), 4);
        await game.close(ANOTHER);
        await game.look(shop(null, [["Opal", 3]], { title: "Ores" }), 8);
        await game.close(ANOTHER);
      }
      const { lost, unsaved, trouble } = game.records;
      await game.goodbye();
      const many = (await folder.asked(`select count(*) from visit where started >= ${START}`))[0]![0] as number, looks = (await folder.asked(`select count(*) from unnamed where title = 'Ores' and started >= ${START}`))[0]![0] as number;
      if (lost !== 0 || unsaved !== 0 || trouble !== null || many < 6 || game.log.some((line) => column !== "id" || !line.startsWith(SAID)) || looks < 1) wrong.push([column, value, { lost, unsaved, trouble, many, looks }, game.log]);
    }
    expect(wrong).toEqual([]);
  }, 60_000);
});

describe("a row whose own number is damaged", () => {
  const ASIDE = "market-damaged.sqlite3";

  test.each(["item", "world", "seller", "visit", "unnamed", "stats", "totals"].flatMap((table) => ["4503599627370497", "-9223372036854775808"].map((number) => [table, number] as const)))("%s, %s: the whole file is set aside as it was, once, and a new one begins", async (table, number) => {
    const folder = await laid(...STORE, `update ${table} set id = ${number} where id = 1`), was = folder.files.get(FILE)!.slice();
    for (const line of [[`${FILE} is damaged. It is kept as ${ASIDE}, and a new one is begun. What was wrong: Error: a row in ${table} has a number that no record can have`], []]) {
      const game = await Game.start(folder);
      await game.look(shop(OTHER, [["Opal", 6]]), 4);
      await game.close(ANOTHER);
      await game.goodbye();
      expect([game.log, [...folder.files.keys()].sort(), game.records.lost]).toEqual([line, [ASIDE, FILE], 0]);
    }
    expect(folder.files.get(ASIDE)).toEqual(was);
    expect(await folder.asked("select count(*) from visit")).toEqual([[2]]);
  });

  test("it cannot be set aside: nothing has changed, and both reasons are told", async () => {
    const folder = await laid(...STORE, "update visit set finished = 0", "update visit set id = 9007199254740992 where id = 1"), was = folder.files.get(FILE)!.slice();
    folder.failsToMove = true;
    const game = await Game.start(folder);
    expect(game.records.trouble).toBe("not opened");
    await game.goodbye();
    expect([[...folder.files.keys()], folder.files.get(FILE)]).toEqual([[FILE], was]);
    expect(game.log[0]).toMatch(/a row in visit has a number that no record can have\. No new file was begun: .*made up: it cannot be moved/);
  });

  test("the highest number that is none yet", async () => {
    const folder = await laid(...STORE, "update world set id = 4503599627370496 where id = 2"), game = await Game.start(folder);
    expect([game.log, [...folder.files.keys()]]).toEqual([[], [FILE]]);
  });
});

describe("only the count of the numbers that were given is damaged", () => {
  const counted = async (...changes: string[]): Promise<unknown> => {
    const folder = await laid(...STORE, ...changes), rows = await folder.asked("select count(*) from visit"), game = await Game.start(folder);
    await game.goodbye();
    expect([game.log, [...folder.files.keys()], await folder.asked("select count(*) from visit")]).toEqual([[], [FILE], rows]);
    return (await folder.asked("select name, seq from sqlite_sequence order by name")).map(([, seq]) => seq);
  };

  test.each(["9223372036854775807", "2251799813685249", "-1", "'x'", "null", "x'41'", "1.5", "3"])("%s: it is set to the highest visit", async (seq) => {
    expect(await counted(`update sqlite_sequence set seq = ${seq} where name = 'visit'`)).toEqual([1, 4]);
  });

  test("one that is right stays, also where the newest visits are summed up", async () => {
    expect(await counted("update sqlite_sequence set seq = 90 where name = 'visit'", "update sqlite_sequence set seq = 2251799813685248 where name = 'unnamed'")).toEqual([2251799813685248, 90]);
  });

  test.each([
    ["update world set last = 70 where id = 1", 70], ["update item set first = 81003 where id = 1", 81], ["insert into own_price values (1, 1, 0, 92, 1, 5, 800, 1, 0)", 92],
    ["insert into came values ('old', 1, 1, 1, null, 65, 33, 0)", 65], ["update world set last = 2251799813685249 where id = 1", 4],
  ] as const)("a summed up visit still says its number: %s", async (change, seq) => {
    expect(await counted(change, "delete from sqlite_sequence where name = 'visit'", "delete from sqlite_sequence where name = 'unnamed'")).toEqual([seq === 65 ? 33 : 1, seq]);
  });
});

describe("rows that stand under a number which no visit has yet", () => {
  // The next visit is the 5th, and the next look the 2nd
  test.each([
    "update place set visit = 5 where visit = 4", "update offer set visit = 5 where visit = 4", "update offer set visit = 7 where visit = 4", "insert into sale values (1, 5, 5, 1, 800, 3)", "update slot set visit = 5", "update counted set visit = 5 where visit = 4",
    "insert into looked(item, visit, n) values (1, 5, 1)", "update unnamed_offer set unnamed = 2",
  ])("they go, and all visits and looks are written: %s", async (change) => {
    const folder = await laid(...STORE, change), game = await Game.start(folder);
    for (const [seller, count] of [["Seller D", 9], ["Seller E", 9], ["Seller D", 7]] as const) { await game.look(shop(seller, [["Opal", count]]), 4); await game.close(ANOTHER); }
    for (const title of ["Ores", "More"]) { await game.look(shop(null, [["Opal", 3]], { title }), 8); await game.close(ANOTHER); }
    await game.goodbye();
    expect([game.log, game.records.lost, await folder.asked("select count(*) from visit"), await folder.asked("select count(*) from unnamed")]).toEqual([[], 0, [[7]], [[3]]]);
    expect(await folder.asked("select visit, pieces from sale where visit > 4")).toEqual([[7, 2]]);
    expect(await folder.asked("select visit, count(*) from offer where visit > 4 group by 1")).toEqual([[5, 1], [6, 1], [7, 1]]);
    expect(await folder.asked("select unnamed, count(*) from unnamed_offer where unnamed > 1 group by 1")).toEqual([[2, 1], [3, 1]]);
  });
});

describe("damaged numbers and texts of what was read of a piece", () => {
  test.each(["stats", "totals"])("%s: pieces are written all the same", async (table) => {
    const elsewhere = await Game.start(await laid());
    await elsewhere.look(shop(OTHER, [["Opal", 9]]), 3);
    const its = elsewhere.visits.open!, more = <T extends object>(of: T, other: object): T => new Proxy(of, { get: (_, name) => { const value: unknown = Reflect.get(name in other ? other : of, name); return typeof value === "function" ? value.bind(of) as unknown : value; } });
    const piece = (stats: unknown): unknown => ({ name: "Opal", id: null, price: 800, perBundle: 1, stats, slots: 7, improved: 0, gender: null, typeShown: null, read: 5, ended: null, sold: false });
    const made = (stats: unknown, started: number): typeof its => { const own = { number: null as number | null, started, checks: more(its.checks, { all: () => [piece(stats)], slot: () => 1 }) }; return new Proxy(its, { get: (of, name) => { const value: unknown = Reflect.get(name in own ? own : of, name); return typeof value === "function" ? value.bind(of) as unknown : value; }, set: (_, name, value) => Reflect.set(own, name, value) }); };
    for (const column of table === "stats" ? ["text", "totals"] : ["text"]) for (const value of ["9223372036854775807", "9e999", "'[]'", "cast(x'ff41' as text)", "x'41'", "0", "-1", "1.5"]) {
      const { db } = await opened();
      makeTables(db);
      writeVisit(db, LEAFPEEK.items, made([["STR", 5, 0]], 1), true);
      db.change(`update ${table} set ${column} = ${value}`);
      for (const [at, stats] of [[["STR", 5, 0]], [["DEX", 5, 0]], [["STR", 5, 1]]].entries()) writeVisit(db, LEAFPEEK.items, made(stats, at + 2), true);
      expect([column, value, db.ask("select count(*) as many from looked l join stats t on t.id = l.stats")]).toEqual([column, value, [{ many: 4 }]]);
      await db.close();
    }
  });
});

describe("what a damaged value means for the sales", () => {
  const sells = async (shown: Parameters<Game["look"]>[0], ...change: string[]): Promise<unknown> => {
    const folder = await laid(...STORE, ...change), game = await Game.start(folder);
    await game.look(shown, 4);
    await game.goodbye();
    return folder.asked("select pieces from sale where visit > 4");
  };

  test("places that cannot be read: the record says nothing, and is not taken for an older one without places", async () => {
    const shown = shop(OTHER, [["Opal", 6]]);
    expect(await sells(shown)).toEqual([[3]]);
    for (const wrong of ["x'41'", "cast(x'ff41' as text)", "'{}'"]) expect([wrong, await sells(shown, `update place set shown = ${wrong}`)]).toEqual([wrong, []]);
  });

  test("a seller was seen in a world whose name is damaged, and is in another one now: visits without a world are of neither", async () => {
    const shown = shop(OTHER, [["Opal", 6]]);
    expect(await sells(shown, "update visit set world = null")).toEqual([[3]]);
    expect(await sells({ ...shown, world: "Bera" }, "update visit set world = null", "update world set name = cast(x'ff41' as text) where id = 1")).toEqual([]);
  });
});

test("the damaged file is set aside, and the new one cannot be made: the log names where the old one lies, and the next try makes one", async () => {
  const folder = await laid(...STORE, "update visit set id = 9007199254740992 where id = 1"), was = folder.files.get(FILE)!.slice();
  const game = await Game.start(folder, START, null, { waits: false });
  folder.onMoved = () => { game.failsToOpen = true; };
  await game.passes(0);
  expect([[...folder.files.keys()], folder.files.get("market-damaged.sqlite3")]).toEqual([["market-damaged.sqlite3"], was]);
  expect(game.log).toHaveLength(2);
  expect(game.log[0]).toContain("It is kept as market-damaged.sqlite3");
  expect(game.log.join()).not.toContain("No new file was begun");
  game.failsToOpen = false;
  await game.look(shop(OTHER, [["Opal", 6]]), 30);
  await game.goodbye();
  expect((await folder.visits()).length).toBe(1);
});

describe("rows of which some cannot be read", () => {
  const shape = { a: (value: unknown): value is number => typeof value === "number" };
  /** A database that refuses the whole answer, and the rows at these places. `asked`: every question. */
  function refusing(many: number, wrong: readonly number[], why: DatabaseProblem = "refused", whyOne = why): { db: Asked; asked: string[] } {
    const asked: string[] = [];
    return { asked, db: { ask: ((sql: string) => {
      asked.push(sql);
      if (sql.startsWith("select count(*)")) return [{ many }];
      const [, some, from] = (/limit (\d+) offset (\d+)$/.exec(sql) ?? []).map(Number);
      if (some === undefined || from === undefined) throw databaseError(why, "made up");
      const its = Array.from({ length: some }, (_, at) => from + at);
      if (its.some((at) => wrong.includes(at))) throw databaseError(whyOne, "made up, for one");
      return its.map((a) => ({ a }));
    }) as Asked["ask"] } };
  }

  test("those that can be read are given, in their order, and that one is missing", () => {
    const { db, asked } = refusing(4, [1]);
    expect(readable<{ a: number }>(db, shape, "select a from t")).toEqual({ rows: [{ a: 0 }, { a: 2 }, { a: 3 }], isAll: false });
    expect(asked).toHaveLength(6);
  });

  test("a few among many cost a few questions, and the only row none", () => {
    const { db, asked } = refusing(3000, [7, 8, 2999]), { rows, isAll } = readable<{ a: number }>(db, shape, "select a from t");
    expect([rows.length, isAll, rows.some(({ a }) => [7, 8, 2999].includes(a)), rows.every(({ a }, at) => at === 0 || rows[at - 1]!.a < a)]).toEqual([2997, false, false, true]);
    expect(asked.length).toBeLessThan(60);
    const one = refusing(1, [0]);
    expect([readable<{ a: number }>(one.db, shape, "select a from t"), one.asked.length]).toEqual([{ rows: [], isAll: false }, 2]);
  });

  test("no more than 1,000 questions are asked for them", () => {
    const { db, asked } = refusing(3000, Array.from({ length: 3000 }, (_, at) => at));
    expect(readable<{ a: number }>(db, shape, "select a from t")).toEqual({ rows: [], isAll: false });
    expect(asked).toHaveLength(1002);
  });

  test.each(["over", "too long", "too much", "full"] as const)("an error that is none of the record's goes on: %s", (why) => {
    const all = refusing(4, [], why), one = refusing(4, [1], "refused", why);
    expect(() => readable<{ a: number }>(all.db, shape, "select a from t")).toThrow("made up");
    expect(all.asked).toHaveLength(1);
    expect(() => readable<{ a: number }>(one.db, shape, "select a from t")).toThrow("made up, for one");
  });

  test("wrong SQL is an error, and no record that is missing", async () => {
    const { db } = await opened();
    expect(() => readable<{ a: number }>(db, shape, "select a from nowhere")).toThrow("no such table");
  });
});
