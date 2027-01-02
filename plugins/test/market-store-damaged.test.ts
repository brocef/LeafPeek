// No damaged value in a stored record may stop a later visit. Another program can have written it, or a disk can have changed it, and the file is sound all the same. What a damaged record then means is in market-store.test.ts.
import { describe, expect, test } from "vitest";
import type { DatabaseProblem } from "@leafpeek/plugin-kit";
import { databaseError } from "../../web/plugin-kit/src/database-error.js";
import { type Asked, readable } from "../market_analyzer/store/before.js";
import { FILE } from "../market_analyzer/store/opening.js";
import { makeTables } from "../market_analyzer/store/tables.js";
import { opened } from "./market-database.js";
import { ANOTHER, Game, ME, OTHER, START, laid, shop } from "./market-reader.js";

const PLACES = `'[[1, "Opal", 800, 1, 9, 0, 0]]'`, then = START - 300;
const visit = (id: number, seller: number, own: number): string => `insert into visit values (${id}, ${seller}, 1, 1, 'Market', 'Wares', ${then + id}, ${then + id + 20}, 1, ${own}, 1, 1, 1, 1)`;
/** A shop by its places, one by its slots, the own one in an evening of two parts, one that is being stocked, and a shop without a name. */
const STORE = [`insert into seller(name) values ('${OTHER}'), ('Seller B'), ('${ME}')`, "insert into world(name) values ('Scania'), ('Bera')", "insert into seller_world values (1, 1), (2, 1), (3, 1)",
  "insert into item(name, number, category) values ('Opal', null, 'Etc'), ('Subi Throwing-Stars', 2070000, 'Use')", visit(1, 1, 0), visit(2, 2, 0), visit(3, 3, 1), visit(4, 3, 1),
  ...[1, 2, 3, 4].map((id) => `insert into offer values (1, ${id}, 1, 800, 1, 9, 0, 1, null), (2, ${id}, 2, 9000, 1, 700, 0, 1, null)`), ...[1, 3, 4].map((id) => `insert into place values (${id}, 1, ${PLACES})`),
  "insert into slot values (2, 1, 1, 1, 800, 1, 9, 0, 5, null), (2, 2, null, 1, null, null, null, null, null, null)", `insert into counted values (3, ${then + 3}, '[]'), (4, ${then + 3}, '[["Opal", 800, 2]]')`, "insert into sale values (1, 5, 4, 1, 800, 2)",
  "insert into stocked values ('Hero B', 'Scania')", `insert into unnamed values (1, 1, 1, 'Market', 'Ores', ${then}, ${then})`, "insert into unnamed_offer values (1, 1, 1, 800, 1, 3, 0, 1)"];

describe("whatever one value of a stored record is, later visits are written", () => {
  const VALUES = ["9223372036854775807", "-9223372036854775808", "9007199254740992", "9e999", "'text'", "'[]'", "cast(x'ff41' as text)", "x'41'", "null", "0", "-1", "1.5"];
  const TABLES = ["item", "world", "seller", "seller_world", "visit", "offer", "sale", "slot", "place", "counted", "stocked", "unnamed", "unnamed_offer", "sqlite_sequence"];
  const stars = (price: number): readonly [string, number, object] => ["Subi Throwing-Stars", 650, { id: 2_070_000, category: "Use", price }];

  test.each(TABLES)("%s", async (table) => {
    const { db } = await opened();
    makeTables(db);
    const columns = db.ask<{ name: string }>(`pragma table_info(${table})`).map(({ name }) => name);
    await db.close();
    const wrong: unknown[] = [], SAID = `${FILE} is damaged, so a new one is begun. `;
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

  test.each(["item", "world", "seller", "visit", "unnamed"].flatMap((table) => ["4503599627370497", "-9223372036854775808"].map((number) => [table, number] as const)))("%s, %s: the whole file is set aside as it was, once, and a new one begins", async (table, number) => {
    const folder = await laid(...STORE, `update ${table} set id = ${number} where id = 1`), was = folder.files.get(FILE)!.slice();
    for (const line of [[`${FILE} is damaged, so a new one is begun. The old one is kept as ${ASIDE}. What was wrong: Error: a row in ${table} has a number that no record can have`], []]) {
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

  test.each(["9223372036854775807", "4503599627370497", "-1", "'x'", "null", "x'41'", "1.5", "3"])("%s: it is set to the highest visit", async (seq) => {
    expect(await counted(`update sqlite_sequence set seq = ${seq} where name = 'visit'`)).toEqual([1, 4]);
  });

  test("one that is right stays, also where the newest visits are summed up", async () => {
    expect(await counted("update sqlite_sequence set seq = 90 where name = 'visit'", "update sqlite_sequence set seq = 4503599627370496 where name = 'unnamed'")).toEqual([4503599627370496, 90]);
  });

  test.each([
    ["update world set last = 70 where id = 1", 70], ["update item set first = 81003 where id = 1", 81], ["insert into own_price values (1, 1, 0, 92, 1, 5, 800, 1, 0)", 92],
    ["insert into came values ('old', 1, 1, 1, null, 65, 33, 0)", 65], ["update world set last = 9007199254740992 where id = 1", 4],
  ] as const)("a summed up visit still says its number: %s", async (change, seq) => {
    expect(await counted(change, "delete from sqlite_sequence where name = 'visit'", "delete from sqlite_sequence where name = 'unnamed'")).toEqual([seq === 65 ? 33 : 1, seq]);
  });
});

describe("rows that are looked through one by one", () => {
  const shape = { a: (value: unknown): value is number => typeof value === "number" };
  /** A database that refuses the whole answer, and the rows at these places. `asked`: every question. */
  function refusing(many: number, wrong: readonly number[], why: DatabaseProblem = "refused", whyOne = why): { db: Asked; asked: string[] } {
    const asked: string[] = [];
    return { asked, db: { ask: ((sql: string) => {
      asked.push(sql);
      if (sql.startsWith("select count(*)")) return [{ many }];
      const at = /offset (\d+)$/.exec(sql)?.[1];
      if (at === undefined) throw databaseError(why, "made up");
      if (wrong.includes(Number(at))) throw databaseError(whyOne, "made up, for one");
      return [{ a: Number(at) }];
    }) as Asked["ask"] } };
  }

  test("those that can be read are given, in their order, and that one is missing", () => {
    const { db, asked } = refusing(4, [1]);
    expect(readable<{ a: number }>(db, shape, "select a from t")).toEqual({ rows: [{ a: 0 }, { a: 2 }, { a: 3 }], isAll: false });
    expect(asked).toHaveLength(6);
  });

  test("no more than 1,000 are looked at", () => {
    const { db, asked } = refusing(1_000_000, []);
    expect(readable<{ a: number }>(db, shape, "select a from t").rows).toHaveLength(1000);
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
