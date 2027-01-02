// What the Market Analyzer keeps of what was seen, when the database refuses, is over, or the program ends. Successor of rust/market/tests/crashes.rs, refused.rs and of what unnamed_store.rs says of writing; a program that held the file
// there is a store that is full here. That the rows themselves are right, market-written.test.ts holds against the version in Rust, and an end at every point is in market-store-ends.test.ts.
import { describe, expect, test } from "vitest";
import type { DatabaseProblem } from "@leafpeek/plugin-kit";
import { databaseError } from "../../web/plugin-kit/src/database-error.js";
import { type Asked, comparedWith, lastFinished, shopOf } from "../market_analyzer/store/before.js";
import { sumUp } from "../market_analyzer/store/days.js";
import { FILE, openStore } from "../market_analyzer/store/opening.js";
import { makeTables } from "../market_analyzer/store/tables.js";
import { writeChannel, writeStocked, writeVisit } from "../market_analyzer/store/writing.js";
import { playInTurn } from "@leafpeek/plugin-kit/testing";
import { opened } from "./market-database.js";
import { LEAFPEEK } from "./market-leafpeek.js";
import { ANOTHER, Folder, Game, ME, OTHER, START, type Shown, laid, shop } from "./market-reader.js";

const DAY = 86_400, AGAIN = 10;
const own = (count: number, button: Shown["own"] = "open"): Shown => shop(ME, [["Opal", count]], { own: button });
const other = (count: number): Shown => shop(OTHER, [["Opal", count]]);

const REFUSED = "create trigger refuses before insert on visit when (select name from seller where id = new.seller) = 'Seller B' begin select raise(abort, 'refused on purpose'); end";

describe("the program ends", () => {
  test("a visit left open by an end does not make its sales count twice", async () => {
    const folder = new Folder(), game = await Game.start(folder);
    await game.look(other(10), 3);
    await game.close(ANOTHER);
    await game.look(other(6), 30);
    expect([await folder.sold(), await folder.visits()]).toEqual([[["Opal", 4]], [[OTHER, 1], [OTHER, 0]]]);
    const again = await Game.start(folder, game.kill() + 60);
    await again.look(other(6), 3);
    await again.close(ANOTHER);
    expect([await folder.sold(), game.log, again.log]).toEqual([[["Opal", 4]], [], []]);
  });

  /** The own shop was open the day before with 100 Opal, and closed again. */
  async function lastShop(folder: Folder): Promise<Game> {
    const game = await Game.start(folder);
    await game.look(own(100), 3);
    await game.close(DAY);
    return game;
  }

  test.each([1, 2, 24, 120])("an end %i pictures after the opening makes up no sale", async (pictures) => {
    const folder = new Folder(), game = await lastShop(folder);
    await game.look(own(60, "stocking"), 3);
    await game.look(own(60), pictures);
    const again = await Game.start(folder, game.kill() + 120);
    await again.look(own(60), 3);
    expect(await folder.sold()).toEqual([]);
    await again.look(own(50), 3);
    await again.close(6);
    expect(await folder.sold()).toEqual([["Opal", 10]]);
    await again.goodbye();
    expect([await folder.sold(), again.log]).toEqual([[["Opal", 10]], []]);
  });

  test("a sale while the program was down is found against the opening's record", async () => {
    const folder = new Folder(), game = await lastShop(folder);
    await game.look(own(60, "stocking"), 3);
    await game.look(own(60), 60);
    const again = await Game.start(folder, game.kill() + 120);
    await again.look(own(50), 30);
    expect(await folder.sold()).toEqual([["Opal", 10]]);
  });

  test("a new start while a shop is open: it gets a second record, and no sale is made up or counted twice", async () => {
    const folder = new Folder(), game = await Game.start(folder);
    await game.look(other(10), 3);
    await game.close(ANOTHER);
    await game.look(other(6), 30);
    const again = await Game.start(folder, game.kill() + 1);
    await again.look(other(5), 30);
    await again.goodbye();
    const then = [[["Opal", 4], ["Opal", 1]], [[OTHER, 1], [OTHER, 1], [OTHER, 1]]];
    expect([await folder.sold(), await folder.visits()]).toEqual(then);
    await (await Game.start(folder, again.now + 60)).goodbye();
    expect([await folder.sold(), await folder.visits()]).toEqual(then);
  });
});

describe("no room, or a statement that takes too long", () => {
  test("while the own shop is being stocked: nothing is lost", async () => {
    const folder = new Folder(), game = await Game.start(folder);
    await game.look(own(100), 3);
    await game.close(DAY);
    game.refuses = "full";
    await game.look(shop(ME, [["Topaz", 1]], { own: "stocking" }), 5);
    expect([game.records.trouble, game.records.unsaved]).toEqual(["full", 0]);
    game.refuses = null;
    await game.look(shop(ME, [["Topaz", 1]], { own: "stocking" }), 30);
    expect([await folder.asked("select seller, world from stocked"), game.records.trouble]).toEqual([[[ME, "Scania"]], null]);
    await game.close(70);
    await game.look(shop(ME, [["Topaz", 1], ["Opal", 60]], { own: "open" }), 3);
    expect([(await folder.visits()).length, await folder.sold(), await folder.asked("select * from stocked")]).toEqual([2, [], []]);
  });

  test.each(["full", "too long", "too much"] as const)("%s: what was seen meanwhile is written afterwards, in its order", async (why) => {
    const folder = new Folder(), game = await Game.start(folder);
    game.refuses = why;
    for (const count of [10, 8, 7]) {
      await game.look(other(count), 2);
      await game.look(shop("Seller B", [["Garnet", 5]]), 2);
      await game.close(ANOTHER);
    }
    expect([game.records.trouble, game.records.unsaved, game.records.lost, await folder.visits()]).toEqual([why, 6, 0, []]);
    game.refuses = null;
    await game.close(AGAIN);
    await game.show(null, 0.5);
    const all = [[[OTHER, 1], ["Seller B", 1], [OTHER, 1], ["Seller B", 1], [OTHER, 1], ["Seller B", 1]], [["Opal", 2], ["Opal", 1]]];
    expect([game.records.trouble, game.records.unsaved, await folder.visits(), await folder.sold()]).toEqual([null, 0, ...all]);
    await (await Game.start(folder, game.kill() + 60)).goodbye();
    expect([await folder.visits(), await folder.sold()]).toEqual(all);
  });

  test("sales that are recorded are not counted again after a visit's end was refused", async () => {
    const folder = new Folder(), game = await Game.start(folder);
    await game.look(other(10), 3);
    await game.close(ANOTHER);
    await game.look(other(6), 30); // written while the shop is open
    expect(await folder.sold()).toEqual([["Opal", 4]]);
    game.refuses = "full";
    await game.close(ANOTHER);
    expect(game.records.unsaved).toBe(1);
    game.refuses = null;
    await game.look(other(5), 3);
    await game.close(AGAIN);
    await game.close(ANOTHER);
    expect(await folder.sold()).toEqual([["Opal", 4], ["Opal", 1]]);
  });

  test("nothing is tried for 10 seconds, and a clock that is set back does not make it wait longer", async () => {
    const game = await Game.start(new Folder());
    game.refuses = "full";
    await game.look(other(10), 1);
    const before = game.calls;
    await game.look(other(10), 3);
    expect(game.calls).toBeLessThan(before + 20); // the worlds of a seller are asked for all the same
    game.refuses = null;
    game.now -= 3600;
    await game.show(other(10), 0.5);
    expect([game.records.unsaved, game.records.trouble]).toEqual([0, null]);
  });

  test("after a refusal the next try comes 10 seconds later, and not before", async () => {
    const game = await Game.start(new Folder());
    game.refuses = "full";
    await game.show(other(10), 0);
    await game.show(other(10), 0);
    expect(game.records.trouble).toBe("full");
    const since = game.now;
    game.refuses = null;
    game.now = since + AGAIN - 0.5;
    await game.show(other(10), 0);
    expect([game.records.trouble, game.records.unsaved]).toEqual(["full", 1]);
    game.now = since + AGAIN;
    await game.show(other(10), 0);
    expect([game.records.trouble, game.records.unsaved]).toEqual([null, 0]);
  });

  test("a channel that is learned later is written, also while its visit waits, and takes no visit's place", async () => {
    const folder = new Folder(), game = await Game.start(folder);
    await game.look(other(10), 3);
    const visit = game.visits.open!;
    visit.channel = null; // the pictures did not show it
    game.records.take([[visit, false]], null, game.now);
    await game.passes(1);
    expect(await folder.asked("select channel from visit")).toEqual([[null]]);
    visit.channel = 7;
    game.records.place([visit], game.now);
    await game.passes(1);
    expect([await folder.asked("select channel from visit"), game.records.unsaved]).toEqual([[[7]], 0]);
    game.refuses = "full";
    visit.seen += 5;
    game.records.take([[visit, false]], null, game.now);
    game.records.place([visit], game.now);
    expect(game.records.unsaved).toBe(1);
    game.refuses = null;
    game.now += AGAIN;
    game.records.take([], null, game.now);
    await game.passes(1);
    expect([await folder.asked("select seen from visit"), game.records.unsaved]).toEqual([[[visit.seen]], 0]);
  });

  test.each([true, false])("what waits is written at the goodbye, if there is room then: %s", async (isFree) => {
    const folder = new Folder(), game = await Game.start(folder);
    game.refuses = "full";
    await game.look(other(5), 1);
    if (isFree) game.refuses = null;
    await game.goodbye();
    expect([await folder.visits(), game.log]).toEqual(isFree ? [[[OTHER, 1]], []] : [[], ["1 shop visit could not be kept"]]);
  });

  /** The kit's own "full", and not one that is made up: 30 rows of new items each time, until no more fit in. */
  test("a store that is really full keeps what it has, and takes the rest once there is room", async () => {
    const folder = await laid("create table ballast(a blob)", "insert into ballast values (randomblob(150000))"), many = (visit: number): Shown => shop(`Seller ${visit}`, Array.from({ length: 30 }, (_, at) => [`Item ${visit} ${at} ${"x".repeat(60)}`, 1] as const));
    folder.room = 400_000;
    const game = await Game.start(folder);
    let visits = 0;
    for (; game.records.trouble === null && visits < 100; visits += 1) {
      await game.look(many(visits), 2);
      await game.close(3);
    }
    expect([game.records.trouble, visits < 100, game.records.unsaved]).toEqual(["full", true, 1]);
    expect([(await folder.visits()).length > 2, await folder.asked("select count(*) from visit v where not exists (select 1 from offer where visit = v.id)")]).toEqual([true, [[0]]]);
    game.records.db!.change("delete from ballast");
    await game.show(null, AGAIN);
    await game.show(null, 1);
    expect([(await folder.visits()).length, game.records.unsaved, game.records.trouble]).toEqual([visits, 0, null]);
  });
});

describe("LeafPeek does not take what was written", () => {
  /** What the store has when nothing goes wrong. */
  async function evening(goes: (game: Game, folder: Folder) => void | Promise<void>, ends: (game: Game, folder: Folder) => void | Promise<void>): Promise<{ game: Game; folder: Folder; then: unknown }> {
    const folder = new Folder(), game = await Game.start(folder);
    await game.look(other(10), 3);
    await game.close(ANOTHER);
    await goes(game, folder);
    await game.look(other(6), 3);
    await game.look(shop("Seller B", [["Garnet", 5]]), 3);
    await game.close(ANOTHER);
    await ends(game, folder);
    await game.show(null, AGAIN);
    await game.look(other(5), 3);
    await game.show(null, 5);
    await game.show(null, AGAIN);
    await game.show(null, AGAIN);
    return { game, folder, then: await folder.tables() };
  }
  const nothing = (): void => undefined;

  test.each([["no room", "full"], ["failed", "not saved"]] as const)("%s: it counts as not saved until LeafPeek has it", async (refuses, why) => {
    const asItIs = await evening(nothing, nothing);
    const { game, then, folder } = await evening((_, its) => { its.refuses = refuses; }, async (its, where) => {
      expect([its.records.trouble, its.records.unsaved, (await where.visits()).length]).toEqual([why, 2, 1]);
      // It can be read all the same. What is taken by a full store is nothing more
      expect(its.records.db?.ask("select count(*) as visits from visit")).toEqual([{ visits: why === "full" ? 2 : 3 }]);
      where.refuses = null;
    });
    expect(then).toEqual(asItIs.then);
    expect([game.records.unsaved, game.records.trouble, game.openings]).toEqual([0, null, 1]);
    await (await Game.start(folder, game.kill() + 60)).goodbye();
    expect(await folder.tables()).toEqual(then);
  });

  test("over, since somebody else wrote the file: it is opened again, and all that was not saved is written once", async () => {
    const asItIs = await evening(nothing, nothing);
    const { game, then, folder } = await evening((_, its) => { its.touch(); }, nothing);
    expect(then).toEqual(asItIs.then);
    expect([game.records.unsaved, game.records.trouble, game.openings]).toEqual([0, null, 2]);
    await (await Game.start(folder, game.kill() + 60)).goodbye();
    expect(await folder.tables()).toEqual(then);
  });

  test.each(["Seller C", "Seller B"])("over, and the file is an older one by then: a number that is another visit's, of %s, is not taken for the visit's own", async (seller) => {
    const folder = new Folder(), game = await Game.start(folder);
    await game.look(other(10), 1);
    const older = folder.files.get(FILE)!;
    await game.close(3);
    await game.look(shop("Seller B", [["Garnet", 5]]), 3);
    // Somebody puts the older file there, and another program writes a visit into it, which gets the number that Seller B's has
    const { db, bytes } = await opened({ file: older });
    db.run(`insert into seller(name) values ('${seller}'); insert into visit(seller, started, seen, finished) values ((select id from seller where name = '${seller}'), 5, 6, 1)`);
    folder.files.set(FILE, await bytes());
    await db.close();
    await game.look(shop("Seller B", [["Garnet", 4]]), 30);
    await game.look(shop("Seller B", [["Garnet", 4]]), 30);
    await game.goodbye();
    expect(await folder.visits()).toEqual([[OTHER, 1], [seller, 1], ["Seller B", 1]]);
  });

  /**
   * The own shop is stocked with 9 and a stack of throwing stars, and the store notes that. It opens: part 1 is written, and the note goes with it. Neither is saved. Two and the stack are sold, part 1 ends and part 2 begins. Now the
   * database is over, and the one that is opened again has the note and no part 1. Part 2 has to be held against part 1 all the same: a stack counts only there.
   */
  test("the own shop was opened and sold from, and the note that it is being stocked comes back: what sold is counted once", async () => {
    const folder = new Folder(), game = await Game.start(folder);
    const mine = (count: number, sold: boolean, button: Shown["own"] = "open"): Shown => shop(ME, [["Opal", count], ["Subi Throwing-Stars", 700, { id: 2_070_000, category: "Use", price: 9000, sold }]], { own: button });
    await game.look(mine(9, false, "stocking"), 3);
    expect(await folder.asked("select seller from stocked")).toEqual([[ME]]);
    folder.refuses = "failed";
    await game.look(mine(9, false), 3);
    await game.look(mine(7, true), 4);
    const parts = game.records.db!.ask("select id from visit");
    expect([parts.length, await folder.visits(), await folder.asked("select seller from stocked")]).toEqual([2, [], [[ME]]]);
    folder.refuses = null;
    folder.touch();
    await game.look(mine(7, true), 50);
    expect(game.openings).toBe(2);
    await game.goodbye();
    expect([await folder.sold(), await folder.visits(), await folder.asked("select * from stocked")]).toEqual([[["Opal", 2], ["Subi Throwing-Stars", 1]], [[ME, 1], [ME, 1]], []]);
    expect(await folder.asked("select visit, sold from counted order by visit")).toEqual([[1, '[["Opal",800,2]]'], [2, '[["Opal",800,2],["Subi Throwing-Stars",9000,1]]']]);
  });
});

describe("one visit alone is refused", () => {
  test("it is dropped and told, the next shop has a number of its own, and the others are written", async () => {
    const folder = await laid(REFUSED), game = await Game.start(folder);
    await game.look(shop("Seller B", [["Garnet", 5]]), 2);
    expect([game.visits.open!.seller, game.visits.open!.number]).toEqual(["Seller B", null]);
    await game.look(other(10), 2);
    await game.look(shop("Seller B", [["Garnet", 5]]), 2);
    await game.close(ANOTHER);
    expect([await folder.visits(), game.records.lost, game.records.unsaved, game.records.trouble]).toEqual([[[OTHER, 1]], 1, 0, null]);
    expect(await folder.asked("select id from visit")).toEqual([[1]]);
    expect(await folder.asked("select count(*) from offer where visit not in (select id from visit)")).toEqual([[0]]);
    expect(game.log[0]).toContain("refused on purpose");
    await game.goodbye();
    expect(game.log.at(-1)).toBe("1 shop visit could not be kept");
  });

  test("a visit that was written keeps its number and its rows when it is refused later, and is tried again", async () => {
    const folder = await laid("create trigger refuses before update on visit when new.channel = 13 begin select raise(abort, 'refused on purpose'); end"), game = await Game.start(folder);
    await game.look(other(10), 3);
    const before = await folder.tables(), visit = game.visits.open!;
    visit.channel = 13;
    visit.seen += 1;
    game.records.take([[visit, false]], null, game.now);
    await game.passes(1);
    expect(await folder.asked("select finished from visit")).toEqual([[1]]); // it counts as ended, and nothing else is another
    before.visits![0]![9] = 1;
    expect([visit.number, game.records.lost, await folder.tables()]).toEqual([1, 1, before]);
    visit.channel = 1;
    game.records.take([[visit, false]], null, game.now);
    await game.passes(1);
    expect([game.records.lost, game.records.unsaved, (await folder.visits()).length]).toEqual([0, 0, 1]);
  });
});

describe("the store is opened", () => {
  test("a damaged file is set aside and kept, and what was seen goes into a new one", async () => {
    const folder = new Folder(), damaged = new TextEncoder().encode("not a database ".repeat(200));
    for (const [number, aside] of [[1, "market-damaged.sqlite3"], [2, "market-damaged-2.sqlite3"]] as const) {
      folder.files.set(FILE, damaged);
      const game = await Game.start(folder);
      await game.look(other(7), 2);
      await game.goodbye();
      expect([await folder.visits(), folder.files.size, folder.files.get(aside)]).toEqual([[[OTHER, 1]], 1 + number, damaged]);
      expect([game.log.length, game.log[0]]).toEqual([1, expect.stringContaining(`${FILE} is damaged. It is kept as ${aside}, and a new one is begun. What was wrong: `)]);
    }
  });

  test.each(["a newer form", "a folder in its place"])("%s: it stays as it is, what was seen waits, and it is told once", async (what) => {
    const folder = await laid("pragma user_version = 3"), file = folder.files.get(FILE)!;
    if (what === "a folder in its place") { folder.files.delete(FILE); folder.folders.add(FILE); }
    const game = await Game.start(folder);
    await game.look(other(7), 60);
    expect([game.records.db, game.records.unsaved, game.log.length, game.records.trouble]).toEqual([null, 1, 1, what === "a newer form" ? "not opened" : "refused"]);
    if (what === "a newer form") expect(game.log[0]).toContain("has the form 3");
    if (what === "a newer form") expect([folder.files.size, folder.files.get(FILE)]).toEqual([1, file]);
    else expect(folder.files.size).toBe(0);
    await game.goodbye();
    expect(game.log.at(-1)).toBe("1 shop visit could not be kept");
  });

  test("shops that were seen before it was open are written then, and one that was being stocked is opened now", async () => {
    const folder = await laid(`insert into stocked values ('${ME}', 'Scania')`, `insert into seller(name) values ('${ME}')`, `insert into visit(seller, started, seen, finished, own, title) values (1, ${START - DAY}, ${START - DAY}, 1, 1, 'Wares')`,
      "insert into item(name, category) values ('Opal', 'Etc')", "insert into offer values (1, 1, 1, 800, 1, 90, 0, 1, null)", `insert into place values (1, 1, '[[1, "Opal", 800, 1, 90, 0, 0]]')`);
    const game = await Game.start(folder, START, { at: 1, what: "over" });
    expect(game.records.db).toBeNull();
    await game.look(own(60), 30);
    await game.goodbye();
    expect([await folder.sold(), (await folder.visits()).length, await folder.asked("select * from stocked")]).toEqual([[], 2, []]);
  });
});

describe("looks at shops without a name", () => {
  const unnamed = (count: number, more: readonly (readonly [string, number])[] = []): Shown => shop(null, [["Opal", count], ...more]);
  const OFFERS = "select u.id, u.title, i.name, l.count, l.rows from unnamed u join unnamed_offer l on l.unnamed = u.id join item i on i.id = l.item order by u.id, l.n";

  test("one is written and written again in its place", async () => {
    const folder = new Folder(), game = await Game.start(folder);
    await game.look(unnamed(10), 8);
    expect(await folder.asked(OFFERS)).toEqual([[1, "Wares", "Opal", 10, 1]]);
    await game.look(unnamed(10, [["Garnet", 2]]), 30);
    await game.close(ANOTHER);
    expect([await folder.asked(OFFERS), game.records.unsaved, (await folder.visits()).length]).toEqual([[[1, "Wares", "Opal", 10, 1], [1, "Wares", "Garnet", 2, 1]], 0, 0]);
  });

  test("whole or not at all: on a full store it waits, and keeps what it had", async () => {
    const folder = new Folder(), game = await Game.start(folder);
    await game.look(unnamed(10), 8);
    game.refuses = "full";
    await game.look(unnamed(10, [["Garnet", 2]]), 30);
    expect([await folder.asked(OFFERS), game.records.unsaved, game.records.trouble]).toEqual([[[1, "Wares", "Opal", 10, 1]], 1, "full"]);
    game.refuses = null;
    await game.close(AGAIN);
    expect([(await folder.asked(OFFERS)).length, game.records.unsaved]).toEqual([2, 0]);
  });
});

describe("the visit before, by rows that are laid", () => {
  /** Visits of one seller: each with its world, its places as they are stored, and what it keeps of an opening. All are ended, and the first has the number 1. */
  async function store(visits: readonly { world?: string | null; shown?: string; opened?: number; seen?: number }[]) {
    const { db } = await opened();
    makeTables(db);
    db.run("insert into seller(name) values ('Seller A'); insert into item(name, category) values ('Opal', 'Etc'); insert into world(name) values ('Scania'), ('Bera')");
    for (const { world = "Scania", shown = '[[1, "Opal", 800, 1, 9, 0, 0]]', opened: since, seen = START } of visits) {
      const { last } = db.change("insert into visit(seller, world, started, seen, finished, title) values (1, (select id from world where name = ?), ?, ?, 1, 'Wares')", [world, seen, seen]);
      if (world !== null) db.change("insert or ignore into seller_world values (1, (select id from world where name = ?))", [world]);
      db.change("insert into place values (?, 1, ?)", [last, shown]);
      db.change("insert into offer values (1, ?, 1, 800, 1, 9, 0, 1, null)", [last]);
      if (since !== undefined) db.change("insert into counted values (?, ?, '[]')", [last, since]);
    }
    return db;
  }
  const before = (db: Awaited<ReturnType<typeof store>>, server: string | null, number: number | null = null): number | null => { const its = shopOf(db, { seller: "Seller A", server }); return its && comparedWith(db, its, number); };

  test("of the same world, and of one that is not known while the seller was seen in one alone", async () => {
    const one = await store([{}, { world: null }]), two = await store([{}, { world: "Bera" }, { world: null }]);
    expect([before(one, "Scania"), before(one, null), before(one, "Bera")]).toEqual([2, 2, null]);
    expect([before(two, "Scania"), before(two, "Bera"), before(two, null), before(two, "A new one")]).toEqual([1, 2, 3, null]);
    expect(shopOf(one, { seller: "Nobody", server: null })).toBeNull();
  });

  test("not itself, nor a later one when it is written again", async () => {
    const db = await store([{}, {}, {}]);
    expect([before(db, "Scania"), before(db, "Scania", 3), before(db, "Scania", 2), before(db, "Scania", 1)]).toEqual([3, 2, 1, null]);
  });

  test("a glimpse is passed over, but not into another opening", async () => {
    expect(before(await store([{ opened: 50 }, { shown: "[]", opened: 55 }]), "Scania")).toBe(1);
    expect(before(await store([{ opened: 56 }, { shown: "[]", opened: 50 }]), "Scania")).toBe(2); // the clock was set back
    expect(before(await store([{}, { shown: "[]" }, { shown: "[]" }]), "Scania")).toBe(1);
    expect(before(await store([{ opened: 50 }, { shown: "[]", opened: 54 }]), "Scania")).toBe(1);
    expect(before(await store([{ opened: 50 }, { shown: "[]", opened: 56 }]), "Scania")).toBe(2);
    expect(before(await store([{}, { shown: "[]", opened: 56 }]), "Scania")).toBe(2);
    expect(before(await store([{ shown: "[]" }]), "Scania")).toBe(1);
  });

  test("none, once a later visit than that one is summed up: the shop counts as new. Its number does not come again", async () => {
    const day = (number: number): number => number * DAY + 5;
    const db = await store([{ seen: day(100) }, { seen: day(50) }, { seen: day(100) }]), its = shopOf(db, { seller: "Seller A", server: "Scania" })!;
    db.change("delete from seller_world where seller <> 1"); // nothing, and the store is as a run leaves it
    sumUp(db, 50, day(200));
    expect([before(db, "Scania"), lastFinished(db, its, 3)]).toEqual([3, null]);
    const highest = await store([{ seen: day(100) }, { seen: day(50) }]);
    sumUp(highest, 50, day(200));
    expect(before(highest, "Scania")).toBeNull();
    expect(highest.change("insert into visit(seller, started, seen, finished) values (1, 1, 1, 1)").last).toBe(3);
  });
});

describe("what is done otherwise than in Rust, which had to reckon with a second LeafPeek on the file", () => {
  /** Rust finds no sale here: after a new start it takes the plugin's own visit, which was last seen after the new one began, for another LeafPeek's, and compares with the one before it, which had 2. Tried in Rust on 2 January 2027. */
  test("a sale after a new start with the computer's clock set back is counted", async () => {
    const folder = new Folder(), game = await Game.start(folder);
    await game.look(other(2), 3);
    await game.close(100);
    await game.look(other(20), 40); // put up anew
    const again = await Game.start(folder, game.kill() - 15);
    await again.look(other(15), 4);
    await again.goodbye();
    expect(await folder.sold()).toEqual([["Opal", 5]]);
  });

  /** Of an old store: two LeafPeeks saw the own shop open with 9. Both saw 2 sold. The first has stored them, and the second left them out, as `counted` says. */
  test("an evening that two LeafPeeks recorded goes on, and no sale is stored a second time", async () => {
    const opening = START - 100, place = (count: number): string => `'[[1, "Opal", 800, 1, ${count}, 0, 0]]'`, sold = `'[["Opal", 800.0, 2]]'`;
    const visit = (id: number, started: number): string => `insert into visit(id, seller, world, started, seen, finished, own, title) values (${id}, 1, 1, ${started}, ${started + 50}, 1, 1, 'Wares')`;
    const folder = await laid(`insert into seller(name) values ('${ME}'); insert into world(name) values ('Scania'); insert into seller_world values (1, 1); insert into item(name, category) values ('Opal', 'Etc')`,
      visit(1, opening), visit(2, opening + 2), `insert into counted values (1, ${opening}, ${sold}), (2, ${opening + 2}, ${sold})`, "insert into sale values (1, 5, 1, 1, 800, 2)", `insert into place values (1, 1, ${place(7)}), (2, 1, ${place(7)})`,
      "insert into offer values (1, 1, 1, 800, 1, 9, 0, 1, null), (1, 2, 1, 800, 1, 9, 0, 1, null)");
    const game = await Game.start(folder);
    await game.look(own(4), 4);
    await game.look(own(3), 4);
    await game.goodbye();
    expect([await folder.asked("select visit, pieces from sale order by visit"), await folder.asked("select sold from counted where visit > 2 order by visit")]).toEqual([[[1, 2], [3, 3], [4, 1]], [['[["Opal",800,5]]'], ['[["Opal",800,6]]']]]);
  });

  /** One of them knows of a sale that the other one never saw, and has stored it. The part after the second's record does not store it again, and counts what sold since. */
  test("one that recorded the opening and keeps nothing of it, as an older LeafPeek wrote it, is of the evening too", async () => {
    const opening = START - 100, place = `'[[1, "Opal", 800, 1, 7, 0, 0]]'`;
    const visit = (id: number, started: number): string => `insert into visit(id, seller, world, started, seen, finished, own, title) values (${id}, 1, 1, ${started}, ${started + 50}, 1, 1, 'Wares')`;
    const folder = await laid(`insert into seller(name) values ('${ME}'); insert into world(name) values ('Scania'); insert into seller_world values (1, 1); insert into item(name, category) values ('Opal', 'Etc')`,
      visit(1, opening), visit(2, opening + 5), `insert into counted values (2, ${opening + 5}, '[["Opal", 800.0, 2]]')`, "insert into sale values (1, 5, 1, 1, 800, 2)", `insert into place values (1, 1, ${place}), (2, 1, ${place})`);
    const game = await Game.start(folder);
    await game.look(own(4), 4);
    await game.goodbye();
    expect(await folder.asked("select visit, pieces from sale order by visit")).toEqual([[1, 2], [3, 3]]);
  });
});

describe("a record that is damaged", () => {
  const PLACES = `'[[1, "Opal", 800, 1, 9, 0, 0]]'`;
  const before = (offer: string, shown: string, more = ""): string[] => [`insert into seller(name) values ('${OTHER}'); insert into world(name) values ('Scania'); insert into seller_world values (1, 1); insert into item(name, category) values ('Opal', 'Etc')`,
    `insert into visit(seller, world, started, seen, finished, title) values (1, 1, ${START - 200}, ${START - 200}, 1, 'Wares')`, `insert into offer values ${offer}`, ...(shown ? [`insert into place values (1, 1, ${shown})`] : []), ...(more ? [more] : [])];
  const after = async (statements: string[]): Promise<unknown[]> => {
    const folder = await laid(...statements), game = await Game.start(folder);
    await game.look(other(6), 4);
    await game.goodbye();
    return [await folder.sold(), (await folder.visits()).length, game.records.lost];
  };

  test.each([["a number that the kit does not give", "(1, 1, 1, 9223372036854775807, 1, 9, 0, 1, null)"], ["the first number that the kit does not give", "(1, 1, 1, 9007199254740992, 1, 9, 0, 1, null)"], ["the same below 0", "(1, 1, 1, -9007199254740992, 1, 9, 0, 1, null)"], ["a text for a number", "(1, 1, 1, 'much', 1, 9, 0, 1, null)"], ["more rows than any shop has", "(1, 1, 1, 800, 1, 9, 0, 100000, null)"]])("%s: the next visit is written all the same", async (_, offer) => {
    expect(await after(before(offer, PLACES))).toEqual([[["Opal", 3]], 2, 0]);
  });

  test.each(["'[['", "'{}'", "'[1]'", `'[["one"]]'`, `'[[1, 5, 800, 1, 9, 0, 0]]'`, `'[[1, "Opal", "800", 1, 9, 0, 0]]'`, `'[[99, "Opal", 800, 1, 9, 0, 0]]'`])("places that say %s say nothing, and no sale is made up", async (shown) => {
    expect(await after(before("(1, 1, 1, 800, 1, 9, 0, 1, null)", shown))).toEqual([[], 2, 0]);
  });

  /** Each says something of Opal, and the damage lies beside it. */
  test.each([["a slot that is none", '[["one"], [1, "Opal", 800, 1, 9, 0, 0]]', []], ["an item without a name", '[[1, "Opal", 800, 1, 9, 0, 0], [2, 5, 50, 1, 3, 0, 0]]', []], ["a price that is a text", '[[1, "Opal", 800, 1, 9, 0, 0], [2, "Garnet", "50", 1, 3, 0, 0]]', []],
    ["a slot beyond every shop", '[[1, "Opal", 800, 1, 9, 0, 0], [61, "Garnet", 50, 1, 3, 0, 0]]', [["Opal", 3]]], ["no damage: a place that did not read can have been the row", '[[1, "Opal", 800, 1, 9, 0, 0], [2]]', []], ["no damage: the same without it", '[[1, "Opal", 800, 1, 9, 0, 0]]', [["Opal", 3]]],
  ] as const)("%s", async (_, shown, sold) => {
    expect(await after(before("(1, 1, 1, 800, 1, 9, 0, 1, null)", `'${shown}'`))).toEqual([sold, 2, 0]);
  });

  test("a count that did not read is no count of 0", async () => {
    const folder = await laid(...before("(1, 1, 1, 800, 1, 9, 0, 1, null)", `'[[1, "Opal", 800, 1, null, 0, 0], [2, "Garnet", 50, 1, 3, 0, 0]]'`, "insert into item(name, category) values ('Garnet', 'Etc'); insert into offer values (2, 1, 2, 50, 1, 3, 0, 1, null)")), game = await Game.start(folder);
    await game.look(shop(OTHER, [["Opal", 6], ["Garnet", 1, { price: 50 }]]), 4);
    await game.goodbye();
    expect(await folder.sold()).toEqual([["Garnet", 2]]);
  });

  test("what a record of the own shop's opening has as sold is damaged: later visits are written, and what sold since is found", async () => {
    const folder = await laid(...before("(1, 1, 1, 800, 1, 9, 0, 1, null)", PLACES, `insert into counted values (1, ${START - 200}, '{}'); update seller set name = '${ME}'; update visit set own = 1`)), game = await Game.start(folder);
    await game.look(own(6), 4);
    await game.look(own(5), 4);
    await game.goodbye();
    expect([await folder.sold(), game.records.lost, game.log]).toEqual([[["Opal", 3], ["Opal", 1]], 0, []]);
  });

  test("a record without places, as an older LeafPeek wrote it, is compared by its slots, and without those by its rows", async () => {
    expect(await after(before("(1, 1, 1, 800, 1, 9, 0, 1, null)", "", "update visit set pages = 1; insert into slot values (1, 1, 1, 1, 800, 1, 8, 0, 5, null), (1, 61, 1, 1, 800, 1, 8, 0, 5, null)"))).toEqual([[["Opal", 2]], 2, 0]);
    expect(await after(before("(1, 1, 1, 800, 1, 9, 0, 1, null)", ""))).toEqual([[["Opal", 3]], 2, 0]);
  });
});

describe("how often, and in which order", () => {
  const sellers = (folder: Folder): Promise<unknown[][]> => folder.asked("select s.name from visit v join seller s on s.id = v.seller order by v.id");
  const garnets = (count: number): Shown => shop("Seller B", [["Garnet", count]]);

  test("after over, what was not saved is written in the order of its first write, and before what waited", async () => {
    const folder = await laid(), game = await Game.start(folder);
    folder.refuses = "failed";
    await game.look(other(10), 2);
    await game.look(garnets(5), 2);
    await game.look(other(9), 24); // the first is written once more, after the second
    expect(game.records.db!.ask("select count(*) as visits from visit")).toEqual([{ visits: 2 }]);
    game.refuses = "full";
    await game.look(shop("Seller C", [["Topaz", 1]]), 2);
    expect(game.records.unsaved).toBe(3);
    [folder.refuses, game.refuses] = [null, null];
    folder.touch();
    await game.show(null, AGAIN);
    await game.show(null, AGAIN);
    await game.show(null, AGAIN);
    expect([await sellers(folder), game.records.unsaved, game.openings]).toEqual([[[OTHER], ["Seller B"], ["Seller C"]], 0, 2]);
  });

  test("a shop that was noted as being stocked has its place after all that was written since", async () => {
    const folder = await laid(), game = await Game.start(folder);
    folder.refuses = "failed";
    await game.look(own(9, "stocking"), 2);
    await game.look(other(10), 2);
    await game.look(own(9), 4);
    folder.refuses = null;
    const before = game.records.db!.ask("select s.name from visit v join seller s on s.id = v.seller order by v.id").map((row) => Object.values(row));
    folder.touch();
    await game.show(null, AGAIN);
    await game.show(null, AGAIN);
    expect([before, await sellers(folder), game.openings]).toEqual([[[OTHER], [ME]], [[OTHER], [ME]], 2]);
  });

  test("what waits is written once, however often it came", async () => {
    const game = await Game.start(new Folder());
    game.refuses = "full";
    await game.look(other(10), 15); // less than 10 seconds
    game.refuses = null;
    const { calls } = game;
    for (let n = 0; n < 8; n += 1) await game.show(other(10), 0.5);
    expect(game.records.unsaved).toBe(0);
    expect(game.calls - calls).toBeLessThan(150);
  });

  test("one that waits stands there once", async () => {
    const game = await Game.start(new Folder()), elsewhere = await Game.start(new Folder());
    await elsewhere.look(other(10), 3);
    const visit = elsewhere.visits.open!, waiting = async (times: number): Promise<number> => {
      game.refuses = "full";
      for (let n = 0; n < times; n += 1) game.records.take([[visit, false]], null, game.now);
      game.refuses = null;
      game.now += AGAIN;
      const { calls } = game;
      game.records.take([], null, game.now);
      await game.passes(1);
      expect(game.records.unsaved).toBe(0);
      return game.calls - calls;
    };
    await waiting(1);
    expect(await waiting(40)).toBe(await waiting(1));
  });

  test("a picture with nothing new asks nothing of the database", async () => {
    const game = await Game.start(new Folder());
    await game.look(other(10), 3);
    await game.close(ANOTHER);
    const { calls } = game;
    for (let n = 0; n < 30; n += 1) await game.show(null, 1);
    expect(game.calls).toBe(calls);
  });

  test("a file that cannot be used is tried every 10 seconds, and never after the goodbye", async () => {
    const folder = await laid("pragma user_version = 3"), game = await Game.start(folder);
    expect(game.tries).toBe(1);
    for (let n = 0; n < 9; n += 1) await game.show(null, 1);
    expect(game.tries).toBe(1);
    await game.show(null, 1);
    await game.show(null, 1);
    expect(game.tries).toBe(2);
    await game.goodbye();
    const { tries } = game;
    game.records.take([], null, game.now + 60);
    await game.passes(60);
    expect(game.tries).toBe(tries);
  });

  test("a database that is over again and again is not opened more often than every 10 seconds", async () => {
    const folder = new Folder(), game = await Game.start(folder);
    folder.onHandOver = (isTaken) => { if (!isTaken) folder.touch(); };
    await game.look(other(10), 8);
    expect(game.tries).toBeLessThanOrEqual(2);
    for (let n = 0; n < 30; n += 1) await game.show(other(10), 1);
    expect(game.tries).toBeGreaterThan(2);
    expect(game.tries).toBeLessThanOrEqual(6);
    folder.onHandOver = null;
    await game.look(other(10), 50);
    expect([await sellers(folder), game.records.unsaved]).toEqual([[[OTHER]], 0]);
  });
});

describe("the goodbye", () => {
  test("before the store is open: what comes is written, and nothing is open afterwards", async () => {
    const elsewhere = await Game.start(new Folder());
    await elsewhere.look(other(10), 3);
    for (const visits of [[[elsewhere.visits.open!, true]] as const, [] as const]) {
      const folder = new Folder(), game = await Game.start(folder, START, null, { waits: false });
      await game.records.close(visits, null, START);
      await game.passes(1);
      expect([game.records.db, game.records.unsaved, game.log, await sellersOf(folder)]).toEqual([null, 0, [], visits.length]);
    }
  });
  const sellersOf = async (folder: Folder): Promise<number> => (await folder.visits()).length;

  test("what LeafPeek had not taken is handed over with it, and is not told as lost", async () => {
    const folder = await laid(), game = await Game.start(folder);
    folder.refuses = "failed";
    await game.look(other(10), 3);
    await game.close(ANOTHER);
    expect([game.records.unsaved, await folder.visits()]).toEqual([1, []]);
    folder.refuses = null;
    await game.goodbye();
    expect([game.records.unsaved, game.log, await folder.visits()]).toEqual([0, [], [[OTHER, 1]]]);
  });

  test("what LeafPeek does not take then is lost, and told", async () => {
    const folder = await laid(), game = await Game.start(folder);
    folder.refuses = "failed";
    await game.look(other(10), 3);
    await game.goodbye();
    expect([game.log.length, game.log[0]!.startsWith("the newest records could not be kept"), game.log.at(-1), await folder.visits()]).toEqual([2, true, "1 shop visit could not be kept", []]);
  });

  test("it ends also where the database is over each time, and where nothing was seen no file is tried for it", async () => {
    const folder = await laid(), game = await Game.start(folder);
    await game.look(other(10), 3);
    folder.onHandOver = (isTaken) => { if (!isTaken) folder.touch(); };
    game.visits.open!.seen += 1;
    await game.goodbye();
    expect([game.log.length, game.log.at(-1)]).toEqual([2, "1 shop visit could not be kept"]);
    const idle = await Game.start(await laid("pragma user_version = 3"));
    await idle.goodbye();
    expect([idle.tries, idle.log.length]).toEqual([1, 1]);
  });

  test("nothing is written after it", async () => {
    const folder = new Folder(), game = await Game.start(folder);
    await game.look(other(10), 3);
    const visit = game.visits.open!;
    await game.records.close([[visit, true]], null, game.now);
    const before = await folder.tables(), { tries } = game;
    visit.seen += 50;
    game.records.take([[visit, true]], null, game.now + 60);
    await game.passes(60);
    expect([await folder.tables(), game.tries, game.records.db]).toEqual([before, tries, null]);
  });
});

test("a look and a channel that are refused for good: the one is told and counted, the other only told", async () => {
  const folder = await laid("create trigger no_look before insert on unnamed begin select raise(abort, 'refused on purpose'); end", "create trigger no_channel before update of channel on visit when new.channel = 7 begin select raise(abort, 'refused on purpose'); end");
  const game = await Game.start(folder);
  await game.look(shop(null, [["Opal", 3]]), 8);
  expect([game.records.lost, game.records.unsaved, game.log[0]!.startsWith("a look at a shop could not be written")]).toEqual([1, 0, true]);
  const again = await Game.start(folder, game.kill() + 60);
  await again.look(other(10), 3);
  const visit = again.visits.open!;
  visit.channel = null;
  again.records.take([[visit, false]], null, again.now);
  visit.channel = 7;
  again.records.place([visit], again.now);
  expect([again.records.lost, again.log.length, again.log[0]!.startsWith("a shop visit could not be written")]).toEqual([0, 1, true]);
});

describe("what single rows say", () => {
  const OLD = [`insert into seller(name) values ('${OTHER}'); insert into world(name) values ('Scania'); insert into seller_world values (1, 1); insert into item(name, category) values ('Opal', 'Etc')`,
    `insert into visit(seller, world, started, seen, finished, title, pages) values (1, 1, ${START - 200}, ${START - 200}, 1, 'Wares', 1)`];
  async function after(rows: readonly string[], now: Shown): Promise<Folder> {
    const folder = await laid(...OLD, ...rows), game = await Game.start(folder);
    await game.look(now, 4);
    await game.goodbye();
    expect(game.records.lost).toBe(0);
    return folder;
  }
  const WAS = "select price, was from offer where visit = 2 order by n";

  test.each([["a whole record", "900, 1, 9, 0, 1", 900], ["a price that is none", "'much', 1, 9, 0, 1", null], ["a bundle that is none", "900, 'x', 9, 0, 1", null], ["a count that is none", "900, 1, 'x', 0, 1", null], ["more rows than any shop has", "900, 1, 9, 0, 1001", null],
    ["rows that are none", "900, 1, 9, 0, 'x'", null]] as const)("the old price of an item, by %s", async (_, offer, was) => {
    expect(await (await after([`insert into offer values (1, 1, 1, ${offer}, null)`, `insert into place values (1, 1, '[[1, "Opal", 900, 1, 9, 0, 0]]')`], other(9))).asked(WAS)).toEqual([[800, was]]);
  });

  test("the old price of a stack of throwing stars is the lowest of the visit before, and none while one of its prices is still there", async () => {
    const stars = (...prices: number[]): Shown => shop(OTHER, prices.map((price) => ["Subi Throwing-Stars", 700 + price / 1000, { id: 2_070_000, category: "Use", price }] as const));
    const wasOf = async (...prices: number[]): Promise<unknown[][]> => {
      const folder = new Folder(), game = await Game.start(folder);
      await game.look(stars(9000, 8000), 4);
      await game.close(ANOTHER);
      await game.look(stars(...prices), 4);
      await game.goodbye();
      return folder.asked(WAS);
    };
    expect([await wasOf(10_000), await wasOf(10_000, 9000)]).toEqual([[[10_000, 8000]], [[10_000, null], [9000, null]]]);
  });

  test.each(["9223372036854775807", "'much'", "null"])("a price of throwing stars that is none, %s, is no old price, and stops no visit", async (price) => {
    const folder = await after(["insert into item(name, number, category) values ('Subi Throwing-Stars', 2070000, 'Use')", `insert into offer values (2, 1, 1, 9000, 1, 700, 0, 1, null), (2, 1, 2, ${price}, 1, 500, 0, 1, null)`], shop(OTHER, [["Subi Throwing-Stars", 700, { id: 2_070_000, category: "Use", price: 9500 }]]));
    expect(await folder.asked(WAS)).toEqual([[9500, 9000]]);
  });

  test("an evening's sale and opening that are damaged stop no visit", async () => {
    const opening = START - 100, visit = (id: number, started: number): string => `insert into visit(id, seller, world, started, seen, finished, own, title) values (${id}, 1, 1, ${started}, ${started + 50}, 1, 1, 'Wares')`;
    // Where nobody knows what is stored already, nothing is stored
    for (const [broken, pieces] of [["update sale set each = 9223372036854775807", []], ["update sale set pieces = 9223372036854775807", []], ["update counted set opened = 9223372036854775807", []],
      ["update sale set pieces = 9223372036854775807; insert into counted values (1, 1789999900, '[[\"Opal\", 800, 2]]')", [[1]]]] as const) {
      const folder = await laid(`insert into seller(name) values ('${ME}'); insert into world(name) values ('Scania'); insert into seller_world values (1, 1); insert into item(name, category) values ('Opal', 'Etc')`, visit(1, opening), visit(2, opening),
        `insert into counted values (2, ${opening}, '[]')`, "insert into sale values (1, 5, 1, 1, 800, 2)", `insert into place values (1, 1, '[[1, "Opal", 800, 1, 7, 0, 0]]'), (2, 1, '[[1, "Opal", 800, 1, 7, 0, 0]]')`, broken), game = await Game.start(folder);
      await game.look(own(4), 4);
      await game.goodbye();
      expect([broken, await folder.asked("select pieces from sale where visit = 3"), game.records.lost]).toEqual([broken, pieces, 0]);
    }
  });

  const SLOT = "insert into slot values", OPAL = "(1, 1, 1, 1, 800, 1, 8, 0, 5, null)";
  test.each([["both rows are whole", "50, 1, 3, 0", []], ["with a price that is none the record says nothing", "'x', 1, 3, 0", []], ["with a bundle that is none neither", "50, 'x', 3, 0", []], ["a row that did not read can be any", "null, null, null, null", [["Opal", 2]]]] as const)("the slots of an older record: %s", async (_, garnet, sold) => {
    const folder = await after(["insert into item(name, category) values ('Garnet', 'Etc')", "insert into offer values (1, 1, 1, 800, 1, 8, 0, 1, null)", `${SLOT} ${OPAL}, (1, 2, 2, 1, ${garnet}, 5, null)`], shop(OTHER, [["Opal", 6], ["Topaz", 4]]));
    expect(await folder.sold()).toEqual(sold);
  });

  test("a row that an older record has as sold is not sold again", async () => {
    const row = shop(OTHER, [["Opal", 8, { sold: true }], ["Garnet", 2, { price: 50 }]]), garnet = ["insert into item(name, category) values ('Garnet', 'Etc')", "insert into offer values (1, 1, 1, 800, 1, 8, 1, 1, null), (2, 1, 2, 50, 1, 3, 0, 1, null)"];
    expect(await (await after([...garnet, `${SLOT} (1, 1, 1, 1, 800, 1, 8, 1, 5, null), (1, 2, 2, 1, 50, 1, 3, 0, 5, null)`], row)).sold()).toEqual([["Garnet", 1]]);
  });

  test("an item stands in its table once, whether a row, a place or both name it", async () => {
    const folder = new Folder(), game = await Game.start(folder);
    await game.look(shop(OTHER, [["Opal", 9], ["Subi Throwing-Stars", 700, { id: 2_070_000, category: "Use" }]]), 8);
    await game.goodbye();
    expect([await folder.asked("select name, number, category from item order by id"), await folder.asked("select item from offer order by n"), await folder.asked("select slot, item from slot")])
      .toEqual([[["Opal", null, "Etc"], ["Subi Throwing-Stars", 2_070_000, "Use"]], [[1], [2]], [[1, 1], [2, 2]]]);
  });

  /** In both orders of their categories: SQLite goes by the index of the names, in which these stand in the order of the alphabet. */
  test("of two items with one name, a place names the first", async () => {
    for (const [first, second] of [["Cash", "Etc"], ["Etc", "Cash"]] as const) {
      const folder = await after(["delete from item where id = 1", `insert into item(id, name, category) values (9, 'Opal', '${second}'), (1, 'Opal', '${first}')`, "insert into offer values (1, 1, 1, 800, 1, 9, 0, 1, null)"], other(9));
      expect([first, await folder.asked("select item from slot where visit = 2")]).toEqual([first, [[1]]]);
    }
  });

  test("a shop that opens, or is stocked again, takes away the notes that can be of it, and no others", async () => {
    const { db } = await opened(), all = [[ME, "Scania"], [ME, "Bera"], [ME, null], [OTHER, "Scania"], [OTHER, null]] as const;
    makeTables(db);
    const left = (server: string | null): unknown[][] => {
      db.change("delete from stocked");
      for (const [seller, world] of all) db.change("insert into stocked values (?, ?)", [seller, world]);
      writeStocked(db, { seller: ME, server });
      return db.ask("select seller, world from stocked order by rowid").map((row) => Object.values(row));
    };
    expect(left("Scania")).toEqual([[ME, "Bera"], [OTHER, "Scania"], [OTHER, null], [ME, "Scania"]]);
    expect(left(null)).toEqual([[OTHER, "Scania"], [OTHER, null], [ME, null]]);
  });

  /** The first record knows of more than the second, or has more stored than both know. */
  test.each([["it knows of 4, and 2 are stored", 4, 2, [3]], ["it knows of 6, and 2 are stored", 6, 2, [4]], ["6 are stored", 2, 6, []], ["as many are stored as sold", 2, 5, []]] as const)("sales of an evening in an old store: %s", async (_, knows, stored, pieces) => {
    const opening = START - 100, visit = (id: number, started: number): string => `insert into visit(id, seller, world, started, seen, finished, own, title) values (${id}, 1, 1, ${started}, ${started + 1}, 1, 1, 'Wares')`;
    // The first is a later part: it began long after the opening, and knows that by 5 seconds otherwise
    const folder = await laid(`insert into seller(name) values ('${ME}'); insert into world(name) values ('Scania'); insert into seller_world values (1, 1); insert into item(name, category) values ('Opal', 'Etc')`, visit(1, opening + 50), visit(2, opening + 60),
      `insert into counted values (1, ${opening + 5}, '[["Opal", 800.0, ${knows}]]'), (2, ${opening}, '[["Opal", 800.0, 2]]')`, `insert into sale values (1, 5, 1, 1, 800, ${stored})`, `insert into place values (1, 1, '[[1, "Opal", 800, 1, 7, 0, 0]]'), (2, 1, '[[1, "Opal", 800, 1, 7, 0, 0]]')`);
    const game = await Game.start(folder);
    await game.look(own(4), 4);
    await game.goodbye();
    expect(await folder.asked("select pieces from sale where visit = 3")).toEqual(pieces.map((one) => [one]));
  });

  /** The first record's sale of 2 is left out where it is of the same evening. Else all that sold since the opening and that nobody has stored is found: 2 and 3. */
  test.each([["the same world", 1, 0, [3]], ["the same, and the world does not read now", 1, 0, [3]], ["a world that did not read", null, 0, [3]], ["another world", 2, 0, [5]], ["5 seconds before", 1, -5, [3]], ["5 seconds after", 1, 5, [3]], ["6 seconds before", 1, -6, [5]], ["6 seconds after", 1, 6, [5]]] as const)(
    "a second record of an evening in an old store: %s", async (name, world, later, pieces) => {
      for (const keeps of [true, false]) {
        const opening = START - 100, visit = (id: number, where: number | null, started: number): string => `insert into visit(id, seller, world, started, seen, finished, own, title) values (${id}, 1, ${where}, ${started}, ${started + 50}, 1, 1, 'Wares')`;
        const folder = await laid(`insert into seller(name) values ('${ME}'); insert into world(name) values ('Scania'), ('Bera'); insert into seller_world values (1, 1); insert into item(name, category) values ('Opal', 'Etc')`,
          visit(1, world, opening + later), visit(2, 1, opening), ...(keeps ? [`insert into counted values (1, ${opening + later}, '[["Opal", 800.0, 2]]')`] : []), `insert into counted values (2, ${opening}, '[["Opal", 800.0, 2]]')`, "insert into sale values (1, 5, 1, 1, 800, 2)",
          `insert into place values (1, 1, '[[1, "Opal", 800, 1, 7, 0, 0]]'), (2, 1, '[[1, "Opal", 800, 1, 7, 0, 0]]')`, "insert into offer values (1, 1, 1, 800, 1, 9, 0, 1, null), (1, 2, 1, 800, 1, 9, 0, 1, null)");
        const game = await Game.start(folder);
        await game.look({ ...own(4), ...(name.includes("not read now") && { world: null }) }, 4);
        await game.goodbye();
        expect([keeps, await folder.asked("select pieces from sale where visit = 3")]).toEqual([keeps, pieces.map((one) => [one])]);
      }
    });
});

describe("the store is asked", () => {
  const visitsIn = (db: Asked): number => db.ask<{ many: number }>("select count(*) as many from visit")[0]!.many;
  const fails = (what: DatabaseProblem | null, text = "made up") => (): never => { throw what ? databaseError(what, text) : new Error(text); };

  test("before it is open and after the goodbye it says so, and never that nothing is there", async () => {
    const folder = new Folder(), game = await Game.start(folder, START, null, { waits: false });
    expect(game.records.ask("visits", visitsIn)).toEqual({ asked: false, why: "not opened" });
    await game.show(null, 1);
    expect(game.records.ask("visits", visitsIn)).toEqual({ asked: true, is: 0 });
    await game.look(other(10), 4);
    expect(game.records.ask("visits", visitsIn)).toEqual({ asked: true, is: 1 });
    await game.goodbye();
    expect(game.records.ask("visits", visitsIn)).toEqual({ asked: false, why: "not opened" });
  });

  test("over, and nothing waits to be written: the question opens it again", async () => {
    const folder = new Folder(), game = await Game.start(folder);
    await game.look(other(10), 4);
    await game.close(ANOTHER);
    const before = game.records.changes.all;
    game.fault = { at: game.calls + 1, what: "over" };
    expect(game.records.ask("visits", visitsIn)).toEqual({ asked: false, why: "over" });
    expect(game.records.ask("visits", visitsIn)).toEqual({ asked: false, why: "over" });
    await game.passes(1);
    expect([game.openings, game.records.ask("visits", visitsIn), game.records.trouble]).toEqual([2, { asked: true, is: 1 }, null]);
    expect([game.records.changes.all > before, game.records.changes.since(before)]).toEqual([true, null]);
  });

  test.each(["too long", "too much"] as const)("%s: that question is not asked for 10 seconds, and others are", async (what) => {
    const game = await Game.start(new Folder());
    let asked = 0;
    const slow = (): never => { asked += 1; return fails(what)(); };
    for (let n = 0; n < 19; n += 1) {
      expect(game.records.ask("sold Opal", slow)).toEqual({ asked: false, why: what });
      expect(game.records.ask("sold Garnet", visitsIn).asked).toBe(true);
      await game.show(null, 0.5);
    }
    expect([asked, game.records.trouble]).toEqual([1, null]);
    await game.show(null, 1);
    await game.show(null, 0.5);
    expect([game.records.ask("sold Opal", visitsIn), game.log]).toEqual([{ asked: true, is: 0 }, []]);
  });

  test("any other error: the log says it once, and the question is asked again", async () => {
    const game = await Game.start(new Folder());
    for (let n = 0; n < 3; n += 1) expect(game.records.ask("sold Opal", fails("refused"))).toEqual({ asked: false, why: "refused" });
    expect(game.records.ask("sold Opal", fails(null, "another one"))).toEqual({ asked: false, why: "wrong" });
    expect([game.log.length, game.records.ask("sold Opal", visitsIn).asked]).toEqual([2, true]);
  });

  test("full, and nothing can be written: questions are answered", async () => {
    const game = await Game.start(new Folder());
    await game.look(other(10), 4);
    await game.close(ANOTHER);
    game.refuses = "full";
    await game.look(other(6), 4);
    expect([game.records.trouble, game.records.ask("visits", visitsIn)]).toEqual(["full", { asked: true, is: 1 }]);
  });

  test("the counts go up with each write, and with nothing else", async () => {
    const game = await Game.start(new Folder()), { changes } = game.records, start = changes.all, kept = (): unknown => [changes.all, changes.ofOthers(OTHER), changes.butLooks("Wares")].map((count) => count - start);
    await game.look(other(10), 0.5);
    expect(kept()).toEqual([1, 0, 1]);
    for (let n = 0; n < 5; n += 1) { game.records.take([], null, game.now); game.records.ask("visits", visitsIn); }
    expect(kept()).toEqual([1, 0, 1]);
    await game.close(ANOTHER);
    const seen = changes.all, others = changes.ofOthers(OTHER), butLooks = changes.butLooks("Wares");
    await game.look(shop(null, [["Opal", 10]]), 8);
    await game.close(ANOTHER);
    expect([changes.all > seen, changes.ofOthers(OTHER) - others, changes.butLooks("Wares") - butLooks, changes.since(seen)]).toEqual([true, 0, 0, []]);
    await game.look(shop("Seller B", [["Garnet", 5]]), 4);
    expect([changes.ofOthers(OTHER) > others, changes.since(seen)!.map(({ seller }) => seller), changes.since(start)!.map(({ seller }) => seller)]).toEqual([true, ["Seller B"], ["Seller B", OTHER]]);
  });

  test("an item is new again once a seller is written who ever had it, and where that cannot be asked", async () => {
    const game = await Game.start(new Folder()), { records } = game;
    await game.look(other(10), 4);
    await game.look(shop("Seller B", [["Garnet", 5]]), 4);
    await game.close(ANOTHER);
    const count = records.changes.all, isNew = (): boolean[] => ["Opal", "Garnet"].map((name) => records.isNewOf(name, count));
    expect(isNew()).toEqual([false, false]);
    await game.look(shop(OTHER, [["Blue Avenger", 1]]), 4); // it has no Opal any more, and that is new too
    expect(isNew()).toEqual([true, false]);
    game.fault = { at: game.calls + 1, what: "too long" };
    expect(records.isNewOf("Garnet", count)).toBe(true);
  });
});

test("a file of another form is closed again, so that it can be tried once more", async () => {
  const said: string[] = [], folder = await laid("pragma user_version = 3");
  const manifest = "name: a_database\ntitle: A database\nversion: 1.0.0\nkit: 1\nreads: []\ndatabase: true\n";
  await playInTurn(async ({ database, files }) => { for (const _ of [1, 2]) await openStore({ database, files }, () => undefined).catch((error: unknown) => { said.push(String(error)); }); }, [], { manifest, files: { [FILE]: folder.files.get(FILE)! } });
  expect(said).toHaveLength(2);
  for (const one of said) expect(one).toContain("has the form 3");
});

test("a visit has its number only once SQLite keeps it", async () => {
  const { db } = await opened(), elsewhere = await Game.start(new Folder());
  makeTables(db);
  await elsewhere.look(other(10), 3);
  const visit = elsewhere.visits.open!, whole = ((does: () => unknown) => db.whole(() => { does(); throw new Error("no room for it in the end"); })) as unknown as typeof db.whole;
  visit.number = null;
  expect(() => { writeVisit({ ask: db.ask, change: db.change, whole }, LEAFPEEK.items, visit, false); }).toThrow("no room");
  expect([visit.number, db.ask("select id from visit")]).toEqual([null, []]);
});

test("a channel goes to its own visit alone, and never in the place of one that is known", async () => {
  const folder = await laid(`insert into seller(name) values ('${OTHER}')`, "insert into visit(seller, channel, started, seen, finished) values (1, 3, 50, 50, 1), (1, null, 60, 60, 1), (1, null, 50, 50, 1)"), { db } = await opened({ file: folder.files.get(FILE)! });
  const elsewhere = await Game.start(new Folder());
  await elsewhere.look(other(10), 3);
  const its = (number: number, started: number): (typeof elsewhere.visits.open & object) => Object.assign(Object.create(elsewhere.visits.open!) as object, { number, started, channel: 7 }) as never;
  const channels = (): unknown[] => db.ask<{ channel: number | null }>("select channel from visit order by id").map(({ channel }) => channel);
  writeChannel(db, its(1, 50));
  writeChannel(db, its(2, 50)); // the number is another visit's by now
  expect(channels()).toEqual([3, null, null]);
  writeChannel(db, its(2, 60));
  expect(channels()).toEqual([3, 7, null]);
});

describe("the own shop's opening is known, and what is kept of it is damaged", () => {
  const visit = (id: number, started: number): string => `insert into visit(id, seller, world, started, seen, finished, own, title) values (${id}, 1, 1, ${started}, ${started + 20}, 1, 1, 'Wares')`;
  const BASE = `insert into seller(name) values ('${ME}'); insert into world(name) values ('Scania'); insert into seller_world values (1, 1); insert into item(name, category) values ('Opal', 'Etc')`;
  const places = (id: number, count: number): string => `insert into place values (${id}, 1, '[[1, "Opal", 800, 1, ${count}, 0, 0]]')`, YESTERDAY = START - 80_000, opening = START - 100;
  const DAMAGED = ["'{}'", "x'41'", "cast(x'ff41' as text)"];
  const later = async (rows: readonly string[], ...counts: number[]): Promise<[unknown, number]> => {
    const folder = await laid(BASE, ...rows), game = await Game.start(folder);
    for (const count of counts) await game.look(own(count), 4);
    await game.goodbye();
    return [(await folder.asked(`select t.pieces from sale t join visit v on v.id = t.visit where v.started >= ${START} order by v.id`)).flat(), game.records.lost];
  };

  test.each([...DAMAGED, "'[]'"])("today's shop was only glimpsed, %s: it is not held against yesterday's", async (sold) => {
    const rows = [visit(1, YESTERDAY), visit(2, opening), `insert into counted values (1, ${YESTERDAY}, '[]'), (2, ${opening}, ${sold})`, places(1, 100), "insert into place values (2, null, '[]')"];
    expect(await later(rows, 60)).toEqual([[], 0]);
    expect(await later(rows, 60, 55)).toEqual([[5], 0]); // and from there on all is found again
  });

  test("the time of the opening is damaged: neither is it passed over, nor does it pass over another", async () => {
    for (const [one, other] of [["'x'", opening], [YESTERDAY, "'x'"], ["9e999", "9e999"]] as const) {
      expect(await later([visit(1, YESTERDAY), visit(2, opening), `insert into counted values (1, ${one}, '[]'), (2, ${other}, '[]')`, places(1, 100), "insert into place values (2, null, '[]')"], 60)).toEqual([[], 0]);
    }
  });

  test.each(DAMAGED)("two LeafPeeks saw one evening, and the first stored 5. The second's is %s: nothing is stored again", async (sold) => {
    const rows = [visit(1, opening), visit(2, opening), `insert into counted values (1, ${opening}, '[["Opal", 800.0, 5]]'), (2, ${opening}, ${sold})`, "insert into sale values (1, 5, 1, 1, 800, 5)", places(1, 4), places(2, 7)];
    expect(await later(rows, 4)).toEqual([[], 0]);
    expect(await later(rows, 4, 3)).toEqual([[1], 0]);
  });

  test("the same where the first stored 4 and the second saw 9 to the end", async () => {
    expect(await later([visit(1, opening), visit(2, opening), `insert into counted values (1, ${opening}, '[["Opal", 800.0, 4]]'), (2, ${opening}, '{}')`, "insert into sale values (1, 5, 1, 1, 800, 4)", places(1, 5), places(2, 9)], 5)).toEqual([[], 0]);
  });

  test("the first's opening has a damaged time, and began a while after it: what it stored is not stored again", async () => {
    const rows = [visit(1, opening + 30), visit(2, opening), `insert into counted values (1, 'x', '[["Opal", 800.0, 5]]'), (2, ${opening}, '[]')`, "insert into sale values (1, 5, 1, 1, 800, 5)", places(1, 4), places(2, 9)];
    expect(await later(rows, 4, 3)).toEqual([[1], 0]);
  });

  test("one of an evening's sales is damaged, and what sold is known: the next sales count, and that one is not stored again", async () => {
    const rows = [visit(1, opening), visit(2, opening + 30), `insert into counted values (1, ${opening}, '[["Opal", 800, 3]]'), (2, ${opening}, '[["Opal", 800, 5]]')`, "insert into sale values (1, 5, 1, 1, 800, 3), (1, 6, 2, 1, 800, 'x')", places(1, 14), places(2, 9)];
    expect(await later(rows, 6, 4)).toEqual([[3, 2], 0]);
  });

  test("the evening's only part is damaged: the next one's sales count on top of those that it has stored", async () => {
    expect(await later([visit(1, opening), `insert into counted values (1, ${opening}, '{}')`, "insert into sale values (1, 5, 1, 1, 800, 5)", places(1, 9)], 7, 6)).toEqual([[2, 1], 0]);
  });

  test("one LeafPeek, whose later part is damaged: at most that part's next sale is left out, and the ones after it count", async () => {
    const rows = [visit(1, opening), visit(2, opening + 30), `insert into counted values (1, ${opening}, '[["Opal", 800, 10]]'), (2, ${opening}, '{}')`, "insert into sale values (1, 5, 1, 1, 800, 10), (1, 6, 2, 1, 800, 5)", places(1, 14), places(2, 9)];
    expect(await later(rows, 6)).toEqual([[], 0]);
    expect(await later(rows, 6, 4, 3)).toEqual([[2, 1], 0]);
  });
});

/** The character of the same name has a shop in another world too. Its world reads only later, and by then the visit was written once as of the first shop. */
test("a visit that turns out to be of another shop keeps nothing of the first one's opening", async () => {
  const folder = new Folder(), game = await Game.start(folder), mine = (count: number, world: string | null, button: Shown["own"] = "open"): Shown => shop(ME, [["Opal", count]], { own: button, world });
  await game.look(mine(100, "Scania", "stocking"), 3);
  await game.look(mine(100, "Scania"), 3);
  await game.look(mine(50, "Scania"), 4);
  await game.close(3600);
  await game.goodbye();
  const again = await Game.start(folder, game.now + 60);
  await again.look(mine(30, null), 4);
  expect(await folder.asked("select count(*) from counted where visit > 2")).toEqual([[1]]);
  await again.look(mine(30, "Bera"), 30);
  expect(await folder.asked("select count(*) from counted where visit > 2")).toEqual([[0]]);
  await again.look(mine(29, "Bera"), 4);
  await again.goodbye();
  expect(await folder.asked("select t.pieces from sale t join visit v on v.id = t.visit join world w on w.id = v.world where w.name = 'Bera'")).toEqual([[1]]);
});

test("one failure at the question for the notes does not keep the store shut", async () => {
  for (let at = 1; at <= 60; at += 1) for (const what of ["too much", "refused"] as const) {
    const game = await Game.start(await laid(), START, { at, what });
    await game.look(other(5), 3);
    await game.show(null, AGAIN);
    await game.show(null, AGAIN);
    expect([at, what, game.records.db === null]).toEqual([at, what, false]);
  }
});

test("where a damaged file cannot be set aside, the log has both reasons", async () => {
  const folder = new Folder(), damaged = new TextEncoder().encode("not a database ".repeat(200));
  folder.files.set(FILE, damaged);
  folder.failsToMove = true;
  const game = await Game.start(folder);
  expect([game.records.trouble, folder.files.get(FILE), game.log.length]).toEqual(["not opened", damaged, 1]);
  expect(game.log[0]).toContain("no database that can be read");
  expect(game.log[0]).toContain("No new file was begun");
  expect(game.log[0]).toContain("made up: it cannot be moved");
});

describe("one visit alone takes too much", () => {
  test("those behind it are written after a few tries, and it is told as lost", async () => {
    const folder = new Folder(), game = await Game.start(folder);
    await game.look(shop("Seller B", [["Garnet", 5]], { title: "x".repeat(999_990) }), 2); // the kit's own refusal: a row of more than 1 MB
    expect([game.records.trouble, game.records.unsaved]).toEqual(["too much", 1]);
    await game.look(other(10), 2);
    for (let n = 0; n < 3; n += 1) await game.show(null, AGAIN);
    await game.show(null, 1);
    expect([await folder.visits(), game.records.lost, game.records.unsaved, game.records.trouble]).toEqual([[[OTHER, 1]], 1, 0, null]);
    expect(game.log).toHaveLength(1);
  });

  /** Seller A's visit is refused and Seller B's is not. Gives how the store stands after each try. */
  async function tries(what: "too much" | "too long" | "full", many: number, behind: (game: Game) => Promise<void>): Promise<{ game: Game; folder: Folder }> {
    const folder = await laid(REFUSED), game = await Game.start(folder);
    game.refusesTitle = { title: "Large", what };
    await game.look(shop(OTHER, [["Opal", 10]], { title: "Large" }), 1); // the first try
    await behind(game);
    await game.close(1);
    for (let n = 1; n < many; n += 1) { game.now += AGAIN; game.records.take([], null, game.now); }
    await game.passes(0);
    return { game, folder };
  }
  const small = (game: Game): Promise<void> => game.look(shop("Seller C", [["Garnet", 5]]), 2);

  test("three tries are not enough, and the fourth is", async () => {
    for (const what of ["too much", "too long"] as const) {
      const three = await tries(what, 3, small), four = await tries(what, 4, small);
      expect([what, await three.folder.visits(), three.game.records.lost, three.game.records.trouble]).toEqual([what, [], 0, what]);
      expect([what, (await four.folder.visits()).length, four.game.records.lost, four.game.records.trouble]).toEqual([what, 1, 1, null]);
      // It was the computer alone that was slow: both are written, in their order
      three.game.refusesTitle = null;
      await three.game.show(null, AGAIN);
      await three.game.show(null, 1);
      expect([what, await three.folder.visits(), three.game.records.lost]).toEqual([what, [[OTHER, 1], ["Seller C", 1]], 0]);
    }
  });

  test("a shop that stays open and could be written meanwhile has its three tries again", async () => {
    const folder = new Folder(), game = await Game.start(folder), Large = shop(OTHER, [["Opal", 10]], { title: "Large" }), refuses = (): void => { game.refusesTitle = { title: "Large", what: "too much" }; };
    refuses();
    await game.look(Large, 45); // tried at once and 2 times more
    game.refusesTitle = null;
    await game.look(Large, 24); // written, and a second later it is handed over
    expect([(await folder.visits()).length, game.records.lost]).toEqual([1, 0]);
    refuses();
    await game.look(Large, 24);
    await small(game);
    await game.show(null, AGAIN);
    await game.show(null, 1);
    expect([(await folder.visits()).length, game.records.lost, game.records.trouble]).toEqual([1, 0, "too much"]);
  });

  const large = (count: number): Shown => shop("Seller D", [["Garnet", count]], { title: "Large" });

  test("two that take too much: both are given up together, and only when each was tried often enough", async () => {
    const both = async (game: Game): Promise<void> => { await game.close(1); await game.look(large(5), 2); await game.close(1); await small(game); }, after: unknown[] = [];
    for (let many = 1; many <= 9; many += 1) {
      const { game, folder } = await tries("too much", many, both);
      after.push([many, (await folder.visits()).map(([seller]) => seller), game.records.lost]);
    }
    expect(after).toEqual([1, 2, 3, 4, 5, 6, 7, 8, 9].map((many) => (many < 7 ? [many, [], 0] : [many, ["Seller C"], 2]))); // the second is tried for the first time together with the fourth of the first
  });

  test("two that take too much and nothing behind them: both wait, and go in their order once it works again", async () => {
    const { game, folder } = await tries("too much", 12, async (its) => { await its.close(ANOTHER); await its.look(large(5), 2); });
    expect([await folder.visits(), game.records.lost, game.records.unsaved]).toEqual([[], 0, 2]);
    game.refusesTitle = null;
    await game.show(null, AGAIN);
    await game.show(null, 1);
    expect([(await folder.visits()).map(([seller]) => seller), game.records.lost, game.records.unsaved]).toEqual([[OTHER, "Seller D"], 0, 0]);
  });

  test("for want of room nothing is given up, also where a smaller one behind it would fit in", async () => {
    const { game, folder } = await tries("full", 9, small);
    expect([await folder.visits(), game.records.lost, game.records.unsaved, game.records.trouble]).toEqual([[], 0, 2, "full"]);
  });

  test("one behind it that is refused for its own sake, or a channel, says nothing of it", async () => {
    const refused = await tries("too much", 9, (game) => game.look(shop("Seller B", [["Garnet", 5]]), 2));
    expect([refused.game.records.lost, refused.game.records.unsaved, refused.game.records.trouble]).toEqual([1, 1, "too much"]); // Seller B's alone is lost
    const channel = await tries("too much", 9, async (game) => { const visit = Object.assign(Object.create(game.visits.open!) as object, { channel: 7 }) as NonNullable<typeof game.visits.open>; game.records.place([visit], game.now); });
    expect([channel.game.records.lost, channel.game.records.unsaved, channel.game.records.trouble]).toEqual([0, 1, "too much"]);
  });

  test("where nothing can be written, nothing is given up, however long it lasts and whatever waits", async () => {
    const folder = new Folder(), game = await Game.start(folder);
    for (const why of ["too much", "too long"] as const) {
      game.refuses = why;
      for (const count of [10, 8]) { await game.look(other(count), 2); await game.close(ANOTHER); }
      for (let n = 0; n < 8; n += 1) await game.show(null, AGAIN);
      expect([game.records.lost, game.records.trouble]).toEqual([0, why]);
    }
    game.refuses = null;
    await game.show(null, AGAIN);
    await game.show(null, 1);
    expect([(await folder.visits()).length, game.records.unsaved]).toEqual([4, 0]);
  });
});

test("a shop that is looked into again while it waits keeps its place before the one between", async () => {
  const folder = new Folder(), game = await Game.start(folder);
  game.refuses = "full";
  await game.look(other(10), 2);
  await game.look(shop("Seller B", [["Garnet", 5]]), 2);
  await game.look(other(9), 2);
  game.refuses = null;
  await game.close(ANOTHER);
  expect(await folder.visits()).toEqual([[OTHER, 1], ["Seller B", 1]]);
});

test("a channel does not go to a visit of another seller that has its number and its start", async () => {
  const folder = await laid("insert into seller(name) values ('Seller B')", `insert into visit(seller, started, seen, finished) values (1, ${START}, ${START}, 1)`), { db } = await opened({ file: folder.files.get(FILE)! }), elsewhere = await Game.start(new Folder());
  await elsewhere.look(other(10), 3);
  const visit = elsewhere.visits.open!;
  expect([visit.number, visit.started, visit.channel]).toEqual([1, START, 1]);
  writeChannel(db, visit);
  expect(db.ask("select channel from visit")).toEqual([{ channel: null }]);
});

test("the file is replaced by another one, with other visits, sales and numbers: what was not saved is held against what lies there now", async () => {
  const folder = new Folder(), game = await Game.start(folder);
  await game.look(other(10), 3);
  await game.close(ANOTHER);
  // Somebody puts a file there from another computer: Seller A was seen there later, and had 7 then, after 3 had sold. Its numbers are others
  const elsewhere = new Folder(), there = await Game.start(elsewhere, START - 5000);
  for (const [seller, count] of [["Seller C", 3], [OTHER, 10], ["Seller C", 2], [OTHER, 7]] as const) { await there.look(shop(seller, [["Opal", count]]), 3); await there.close(ANOTHER); }
  await there.goodbye();
  folder.files.set(FILE, elsewhere.files.get(FILE)!.slice());
  await game.look(other(6), 30);
  await game.show(null, AGAIN);
  await game.show(null, AGAIN);
  await game.goodbye();
  expect(await folder.visits()).toEqual([["Seller C", 1], [OTHER, 1], ["Seller C", 1], [OTHER, 1], [OTHER, 1]]);
  expect(await folder.asked("select t.visit, t.pieces from sale t order by t.visit")).toEqual([[3, 1], [4, 3], [5, 1]]);
  expect(game.openings).toBe(2);
});

describe("an answer of a database that is over comes late, when another is open already", () => {
  test.each(["saved", "close"] as const)("%s", async (which) => {
    const folder = await laid(), game = await Game.start(folder);
    let comes = (): void => undefined;
    await game.look(other(10), 1);
    await game.passes(AGAIN);
    game.holds = { [which]: new Promise<void>((done) => { comes = done; }), ...(which === "close" && { savedLater: new Promise<void>(() => undefined) }) }; // the new one has not said yet that it has all
    game.visits.open!.seen += 1;
    if (which === "saved") {
      game.records.take([[game.visits.open!, false]], null, game.now);
      game.fault = { at: game.calls + 1, what: "over" };
      game.visits.open!.seen += 1;
      game.records.take([[game.visits.open!, false]], null, game.now);
      await game.passes(0);
      expect(game.openings).toBe(2);
      game.holds = {};
      comes();
      await game.passes(0);
      expect(game.records.db).not.toBeNull();
      await game.look(other(9), 30);
      await game.goodbye();
    } else {
      folder.touch();
      const ends = game.records.close([[game.visits.open!, true]], null, game.now);
      await game.passes(0);
      expect(game.openings).toBe(2);
      comes();
      await ends;
    }
    expect([(await folder.visits()).length, game.records.unsaved, game.log]).toEqual([1, 0, []]);
    expect(game.openings).toBe(2);
  });
});

describe("a visit is given up, or dropped for an error of its own", () => {
  const WHY = ["too much", "too long", "refused"] as const, Large = (shown: Shown): Shown => ({ ...shown, title: "Large" });
  const refused = (game: Game, what: (typeof WHY)[number] | null): void => { game.refusesTitle = what && { title: "Large", what }; };
  const waits = async (game: Game): Promise<void> => { for (let n = 0; n < 6; n += 1) await game.show(null, AGAIN); };

  test.each(WHY)("an earlier version of it is stored: the next visit is compared with that one. %s", async (what) => {
    const folder = new Folder(), game = await Game.start(folder);
    await game.look(other(10), 4);
    await game.close(ANOTHER);
    await game.look(other(6), 30); // 4 sold, and stored
    refused(game, what);
    await game.look(Large(other(6)), 30);
    await game.close(ANOTHER);
    await game.look(other(6), 4);
    await game.close(ANOTHER);
    await waits(game);
    await game.goodbye();
    expect([await folder.sold(), await folder.asked("select finished, title from visit"), game.records.lost]).toEqual([[["Opal", 4]], [[1, "Wares"], [1, "Wares"], [1, "Wares"]], 1]);
  });

  /** Yesterday 100. Today the shop opens with 60, which is refused. */
  async function evening(what: (typeof WHY)[number], ...shown: readonly Shown[]): Promise<{ game: Game; folder: Folder }> {
    const folder = new Folder(), game = await Game.start(folder);
    await game.look(own(100), 4);
    await game.close(80_000);
    await game.look(own(60, "stocking"), 4);
    game.refusesTitle = { title: game.now, what }; // its record has the time of the opening, and no other part's
    await game.look(own(60), 8);
    for (const one of shown) await game.look(one, 60);
    return { game, folder };
  }

  test.each(WHY)("it was the own shop's opening: no sale is found against yesterday's shop. %s", async (what) => {
    const { game, folder } = await evening(what, own(59), own(58));
    await game.close(ANOTHER);
    await game.goodbye();
    expect([await folder.sold(), await folder.asked("select * from stocked"), await folder.asked("select count(*) from counted"), game.records.lost]).toEqual([[["Opal", 1]], [], [[2]], 1]);
  });

  test("the same after a new start, which has only the note that the shop is being stocked", async () => {
    const { game, folder } = await evening("too much");
    await game.goodbye();
    expect(await folder.asked("select seller from stocked")).toEqual([[ME]]);
    const again = await Game.start(folder, game.now + ANOTHER);
    for (const count of [59, 58]) await again.look(own(count), 60);
    await again.goodbye();
    expect(await folder.sold()).toEqual([["Opal", 1]]);
  });

  test("the same where the note could not be written before the shop opened", async () => {
    const folder = new Folder(), game = await Game.start(folder);
    await game.look(own(100), 4);
    await game.close(80_000);
    game.refuses = "full";
    await game.look(own(60, "stocking"), 4);
    [game.refuses, game.refusesTitle] = [null, { title: game.now, what: "refused" }];
    await game.look(own(60), 30);
    await game.goodbye();
    expect([(await folder.visits()).length, await folder.asked("select seller from stocked")]).toEqual([1, [[ME]]]);
  });

  test("the part after it has no old prices of yesterday's shop, and other shops are compared as ever", async () => {
    const folder = new Folder(), game = await Game.start(folder), cheaper = { price: 700 };
    await game.look(own(100), 4);
    await game.close(ANOTHER);
    await game.look(other(10), 4);
    await game.close(80_000);
    await game.look(own(60, "stocking"), 4);
    game.refusesTitle = { title: game.now, what: "refused" };
    await game.look(own(60), 8);
    await game.look(other(6), 4);
    await game.look(shop(ME, [["Opal", 60, cheaper]], { own: "open" }), 60);
    await game.goodbye();
    expect([await folder.sold(), await folder.asked("select was from offer where price = 700")]).toEqual([[["Opal", 4]], [[null]]]);
  });

  test.each(WHY)("nothing of another player's visit is stored: the next one finds what sold since the one before. %s", async (what) => {
    const folder = new Folder(), game = await Game.start(folder);
    await game.look(other(10), 4);
    await game.close(ANOTHER);
    refused(game, what);
    await game.look(Large(other(8)), 4);
    await game.close(ANOTHER);
    await game.look(other(6), 4);
    await game.close(ANOTHER);
    await waits(game);
    await game.goodbye();
    expect([await folder.sold(), game.records.lost]).toEqual([[["Opal", 4]], 1]);
  });

  test("what is stored of it cannot be ended for an error of its own: the others are written", async () => {
    const folder = new Folder(), game = await Game.start(folder);
    await game.look(other(10), 30);
    refused(game, "refused");
    game.refusesAt = { sql: "set finished = 1", what: "refused" };
    await game.look(Large(other(10)), 30);
    await game.close(ANOTHER);
    await game.look(shop("Seller C", [["Garnet", 5]]), 4);
    await game.goodbye();
    expect([(await folder.visits()).map(([seller]) => seller), game.records.lost]).toEqual([[OTHER, "Seller C"], 1]);
  });

  test("the part after it that saw no place does not lead back to yesterday's shop either", async () => {
    const { game, folder } = await evening("refused", own(59));
    await game.close(ANOTHER);
    await game.goodbye();
    await folder.change("update place set shown = '[]' where visit = (select max(id) from visit)");
    const again = await Game.start(folder, game.now + ANOTHER);
    await again.look(own(58), 4);
    await again.goodbye();
    expect(await folder.sold()).toEqual([]);
  });

  test("it can be written in the end: the part after it is compared with it", async () => {
    const { game, folder } = await evening("too much");
    game.refusesAt = { sql: "insert into visit", what: "too much" }; // from here on no visit can be written, so none is given up
    for (const one of [own(59), own(58)]) await game.look(one, 60);
    [game.refusesAt, game.refusesTitle] = [null, null];
    await game.look(own(58), 30);
    await game.goodbye();
    expect([await folder.sold(), await folder.asked("select * from stocked"), game.records.lost]).toEqual([[["Opal", 1], ["Opal", 1]], [], 0]);
  });

  /** Seller A's 10 are saved and so are the 6 after it. Of the visit after that an earlier version is written and not saved, and then it is given up, since Seller C's behind it can be written. */
  async function givenUp(): Promise<{ game: Game; folder: Folder }> {
    const folder = new Folder(), game = await Game.start(folder);
    await game.look(other(10), 4);
    await game.close(ANOTHER);
    folder.refuses = "failed";
    await game.look(other(6), 30);
    refused(game, "too much");
    await game.look(Large(other(6)), 30);
    await game.look(shop("Seller C", [["Garnet", 5]]), 2);
    await game.close(1);
    for (let n = 0; n < 4; n += 1) { game.now += AGAIN; game.records.take([], null, game.now); }
    expect([game.records.lost, game.records.trouble]).toEqual([1, "not saved"]);
    return { game, folder };
  }
  /** Somebody else has written the file: the store is over, and opened again. */
  const isOver = async (game: Game, folder: Folder, times = 1): Promise<void> => {
    folder.refuses = null;
    folder.touch();
    const openings = game.openings + times - 1;
    if (times > 1) folder.onHandOver = (isTaken) => { if (!isTaken && game.openings < openings + 1) folder.touch(); };
    for (let n = 0; n < 20 && (game.openings === openings || n < 4); n += 1) await game.show(null, AGAIN); // the kit hands over less and less often
    for (let n = 0; n < 2; n += 1) await game.show(null, AGAIN);
    expect(game.openings).toBe(openings + 1);
  };

  test("then the database is over, and it still takes too much: nothing behind it waits, and it is lost once", async () => {
    const { game, folder } = await givenUp();
    await isOver(game, folder);
    expect([(await folder.visits()).map(([seller]) => seller), game.records.lost, game.records.unsaved, game.records.trouble]).toEqual([[OTHER, "Seller C"], 1, 0, null]);
    await game.look(other(6), 4);
    await game.goodbye();
    expect([await folder.sold(), game.log.filter((line) => line.includes("could not be kept"))]).toEqual([[["Opal", 4]], ["1 shop visit could not be kept"]]);
  });

  test("then the database is over, and it could be written now: it stays lost, and what sold is stored once", async () => {
    const { game, folder } = await givenUp();
    refused(game, null);
    await isOver(game, folder);
    await game.look(other(6), 4);
    await game.goodbye();
    expect([await folder.sold(), await folder.visits(), game.records.lost]).toEqual([[["Opal", 4]], [[OTHER, 1], ["Seller C", 1], [OTHER, 1]], 1]);
  });

  /** With a file that somebody else can write. */
  async function begun(): Promise<{ game: Game; folder: Folder }> {
    const folder = new Folder(), game = await Game.start(folder);
    await game.look(shop("Seller D", [["Garnet", 5]]), 4);
    await game.close(ANOTHER);
    return { game, folder };
  }

  test("a look that was dropped is not written again after over, and is lost once", async () => {
    const { folder, game } = await begun();
    folder.refuses = "failed";
    await game.look(shop(null, [["Opal", 10]]), 8);
    expect(game.records.unsaved).toBe(1);
    game.refusesAt = { sql: "unnamed", what: "refused" };
    await game.look(shop(null, [["Opal", 9]]), 30);
    await game.close(ANOTHER);
    expect([game.records.lost, game.records.unsaved]).toEqual([1, 0]);
    game.refusesAt = null;
    await isOver(game, folder);
    expect([await folder.asked("select id from unnamed"), game.records.lost, game.records.unsaved]).toEqual([[], 1, 0]);
  });

  /** Yesterday 100, saved. Today nothing is saved: the note fails, and the opening with 60 is refused. */
  async function openingUnsaved(): Promise<{ game: Game; folder: Folder }> {
    const folder = new Folder(), game = await Game.start(folder);
    await game.look(own(100), 4);
    await game.close(80_000);
    folder.refuses = "failed";
    game.refuses = "full";
    await game.look(own(60, "stocking"), 4);
    [game.refuses, game.refusesTitle] = [null, { title: game.now, what: "refused" }];
    await game.look(own(60), 30);
    return { game, folder };
  }

  test("the own shop's opening was never written, and the database is over before its note is saved: no sale is made up, also not by a new start", async () => {
    const { game, folder } = await openingUnsaved();
    await game.close(1);
    await isOver(game, folder, 2); // the second time before the note is saved that was made anew
    expect(await folder.asked("select seller from stocked")).toEqual([[ME]]);
    const again = await Game.start(folder, game.kill() + ANOTHER);
    for (const count of [59, 58]) await again.look(own(count), 60);
    await again.goodbye();
    expect(await folder.sold()).toEqual([["Opal", 1]]);
  });

  test("the same, and sold from before it is over", async () => {
    const { game, folder } = await openingUnsaved();
    for (const count of [59, 58]) await game.look(own(count), 60);
    folder.refuses = null;
    folder.touch();
    await game.look(own(58), 60);
    await game.close(ANOTHER);
    await game.goodbye();
    expect([game.openings, await folder.sold(), await folder.asked("select * from stocked"), game.records.lost]).toEqual([2, [["Opal", 1]], [], 1]);
  });

  test("dropped, and written after all before the database is over: it keeps its place before the one between", async () => {
    const { folder, game } = await begun();
    folder.refuses = "failed";
    await game.look(other(10), 4);
    refused(game, "refused");
    await game.look(Large(other(10)), 30);
    await game.look(shop("Seller C", [["Garnet", 5]]), 4);
    refused(game, null);
    await game.look(Large(other(9)), 30);
    expect([game.records.db!.ask("select seller from visit order by id").length, game.records.lost]).toEqual([3, 0]);
    await game.close(1);
    await isOver(game, folder);
    expect([(await folder.visits()).map(([seller]) => seller), game.records.lost]).toEqual([["Seller D", OTHER, "Seller C"], 0]);
  });

  test("dropped, and seen again while the store is being opened anew: it keeps its place too", async () => {
    const { folder, game } = await begun();
    folder.refuses = "failed";
    await game.look(other(10), 4);
    refused(game, "refused");
    await game.look(Large(other(10)), 30);
    const visit = game.visits.open!;
    await game.look(shop("Seller C", [["Garnet", 5]]), 4);
    await game.close(1);
    [folder.refuses, game.failsToOpen] = [null, true];
    folder.touch();
    for (let n = 0; n < 20 && game.records.db; n += 1) await game.show(null, AGAIN);
    expect(game.records.db).toBe(null);
    refused(game, null);
    game.records.take([[visit, true]], null, game.now);
    game.failsToOpen = false;
    await isOverNow(game);
    expect([(await folder.visits()).map(([seller]) => seller), game.records.lost]).toEqual([["Seller D", OTHER, "Seller C"], 0]);
  });
  const isOverNow = async (game: Game): Promise<void> => { for (let n = 0; n < 3; n += 1) await game.show(null, AGAIN); };

  test("dropped without a record: it comes back with all that is seen later, also after another shop", async () => {
    const folder = new Folder(), game = await Game.start(folder);
    refused(game, "refused");
    await game.look(Large(other(10)), 4);
    await game.look(shop("Seller C", [["Garnet", 5]]), 4);
    expect(game.records.lost).toBe(1);
    refused(game, null);
    await game.look(Large(other(9)), 30);
    await game.goodbye();
    expect([(await folder.visits()).map(([seller]) => seller), await folder.asked("select count from offer where price = 800 order by visit"), game.records.lost]).toEqual([["Seller C", OTHER], [[5], [10], [9]], 0]);
  });

  /** A dropped visit without a record is handed in again after a later one of the same seller, with these worlds. */
  async function comesLate(first: string | null, later: string | null, ...others: string[]): Promise<unknown> {
    const folder = new Folder(), game = await Game.start(folder);
    await game.look({ ...other(10), world: later }, 4);
    for (const world of others) { await game.close(ANOTHER); await game.look({ ...other(10), world }, 4); }
    await game.close(ANOTHER);
    refused(game, "refused");
    await game.look({ ...Large(other(6)), world: first }, 4);
    const visit = game.visits.open!;
    await game.close(ANOTHER);
    await game.look({ ...other(6), world: later }, 4);
    await game.close(ANOTHER);
    refused(game, null);
    const before = (await folder.visits()).length;
    for (let n = 0; n < 2; n += 1) { game.records.take([[visit, true]], null, game.now); await game.passes(AGAIN); }
    return [(await folder.visits()).length - before, (await folder.sold()).length, game.records.lost, game.records.unsaved];
  }

  test("dropped without a record, and a later visit of its own shop has one: it stays lost, and nothing is stored twice", async () => {
    expect(await comesLate("Scania", "Scania")).toEqual([0, 1, 1, 0]);
  });

  test("its own shop is the one that a visit is compared with, also where a world reads only later", async () => {
    expect(await comesLate(null, "Scania")).toEqual([0, 1, 1, 0]); // the seller was seen in Scania alone
    expect(await comesLate("Scania", null)).toEqual([0, 1, 1, 0]);
    expect(await comesLate(null, "Scania", "Bera")).toEqual([1, 1, 0, 0]); // in two: nobody knows of which it is, and it goes with those of none
    expect(await comesLate("Bera", "Scania", "Bera")).toEqual([1, 2, 0, 0]); // another shop
  });

  test("a channel that is learned later does not take a dropped visit off the lost ones", async () => {
    const folder = new Folder(), game = await Game.start(folder);
    refused(game, "refused");
    await game.look(Large(other(10)), 4);
    const visit = game.visits.open!;
    await game.close(ANOTHER);
    game.records.place([visit], game.now);
    await game.passes(AGAIN);
    expect([await folder.visits(), game.records.lost]).toEqual([[], 1]);
  });

  test("what was given up is not written any more, and the next visit to the shop is", async () => {
    const folder = new Folder(), game = await Game.start(folder);
    refused(game, "too much");
    await game.look(Large(other(10)), 2);
    const visit = game.visits.open!;
    await game.look(shop("Seller C", [["Garnet", 5]]), 2);
    await game.close(ANOTHER);
    await waits(game);
    expect([(await folder.visits()).map(([seller]) => seller), game.records.lost]).toEqual([["Seller C"], 1]);
    refused(game, null);
    game.records.take([[visit, true]], null, game.now);
    await game.passes(AGAIN);
    expect([(await folder.visits()).map(([seller]) => seller), game.records.lost, game.records.unsaved]).toEqual([["Seller C"], 1, 0]);
    await game.look(other(9), 4);
    await game.goodbye();
    expect((await folder.visits()).map(([seller]) => seller)).toEqual(["Seller C", OTHER]);
  });

  test("the note that the own shop is being stocked is given up: its opening is written all the same", async () => {
    const folder = new Folder(), game = await Game.start(folder);
    game.refusesAt = { sql: "insert into stocked", what: "too much" };
    await game.look(own(60, "stocking"), 2);
    await game.look(shop("Seller C", [["Garnet", 5]]), 2);
    for (let n = 0; n < 4; n += 1) await game.show(null, AGAIN); // and then the same shop goes on
    expect([(await folder.visits()).length, await folder.asked("select * from stocked")]).toEqual([1, []]);
    await game.look(own(60, "stocking"), 2);
    await game.look(own(60), 30);
    await game.goodbye();
    expect((await folder.visits()).map(([seller]) => seller)).toEqual(["Seller C", ME]);
  });

  test.each(["full", "too much"] as const)("what is stored of it cannot be ended now (%s): nothing behind it is written before", async (why) => {
    const folder = new Folder(), game = await Game.start(folder);
    await game.look(other(10), 4);
    await game.close(ANOTHER);
    await game.look(other(6), 30);
    refused(game, "refused");
    game.refusesAt = { sql: "set finished = 1", what: why };
    await game.look(Large(other(6)), 30);
    await game.close(ANOTHER);
    await game.look(other(6), 4);
    await game.close(ANOTHER);
    expect([(await folder.visits()).length, game.records.trouble, game.records.lost]).toEqual([2, why, 0]);
    game.refusesAt = null;
    await waits(game);
    await game.goodbye();
    expect([await folder.sold(), (await folder.visits()).length]).toEqual([[["Opal", 4]], 3]);
  });
});
