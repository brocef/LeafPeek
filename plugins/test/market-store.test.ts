// What the Market Analyzer keeps of what was seen, when the database refuses, is over, or the program ends. Successor of rust/market/tests/crashes.rs, refused.rs and of what unnamed_store.rs says of writing; a program that held the file
// there is a store that is full here. That the rows themselves are right, market-written.test.ts holds against the version in Rust, and an end at every point is in market-store-ends.test.ts.
import { describe, expect, test } from "vitest";
import { comparedWith, lastFinished, shopOf } from "../market_analyzer/store/before.js";
import { sumUp } from "../market_analyzer/store/days.js";
import { FILE } from "../market_analyzer/store/opening.js";
import { makeTables } from "../market_analyzer/store/tables.js";
import { opened } from "./market-database.js";
import { ANOTHER, Folder, Game, ME, OTHER, START, type Shown, shop } from "./market-reader.js";

const DAY = 86_400, AGAIN = 10;
const own = (count: number, button: Shown["own"] = "open"): Shown => shop(ME, [["Opal", count]], { own: button });
const other = (count: number): Shown => shop(OTHER, [["Opal", count]]);

/** A folder whose store these statements have changed. */
async function laid(...statements: string[]): Promise<Folder> {
  const folder = new Folder(), { db, bytes } = await opened();
  makeTables(db);
  for (const one of statements) db.run(one);
  folder.files.set(FILE, await bytes());
  await db.close();
  return folder;
}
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

  test("over, and the file is an older one by then: a number that is another shop's is not taken for the visit's own", async () => {
    const folder = new Folder(), game = await Game.start(folder);
    await game.look(other(10), 1);
    const older = folder.files.get(FILE)!;
    await game.close(3);
    await game.look(shop("Seller B", [["Garnet", 5]]), 3);
    // Somebody puts the older file there, and another program writes a visit into it, which gets the number that Seller B's has
    const { db, bytes } = await opened({ file: older });
    db.run("insert into seller(name) values ('Seller C'); insert into visit(seller, started, seen, finished) values ((select id from seller where name = 'Seller C'), 5, 6, 1)");
    folder.files.set(FILE, await bytes());
    await db.close();
    await game.look(shop("Seller B", [["Garnet", 4]]), 30);
    await game.look(shop("Seller B", [["Garnet", 4]]), 30);
    await game.goodbye();
    expect(await folder.visits()).toEqual([[OTHER, 1], ["Seller C", 1], ["Seller B", 1]]);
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
      expect(game.log).toEqual([`${FILE} could not be read, so a new one was begun. The old one is kept as ${aside}`]);
    }
  });

  test.each(["a newer form", "a folder in its place"])("%s: it stays as it is, what was seen waits, and it is told once", async (what) => {
    const folder = await laid("pragma user_version = 3"), file = folder.files.get(FILE)!;
    if (what === "a folder in its place") { folder.files.delete(FILE); folder.folders.add(FILE); }
    const game = await Game.start(folder);
    await game.look(other(7), 60);
    expect([game.records.db, game.records.unsaved, game.log.length]).toEqual([null, 1, 1]);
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
