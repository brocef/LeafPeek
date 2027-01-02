// `leafpeek.database`: what a plugin calls, what opens, and what is handed over, in the memory, on a disk and with LeafPeek's own reader at the other end. Orders by chance are in database-orders.test.ts.
import * as fs from "node:fs";
import { mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { DatabaseSync } from "node:sqlite";
import { setFlagsFromString } from "node:v8";
import { runInNewContext } from "node:vm";
import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, test, vi } from "vitest";
import { filesThatLie, playCase } from "../../../tests/plugin-database.mjs";
import type { Piece } from "../src/database-place.js";
import { Program, moduleOf } from "../src/database-program.js";
import { DatabasesOfPlugin } from "../src/database.js";
import { databasesInMemory } from "../src/databases-in-memory.js";
import { inMemory } from "../src/files-in-memory.js";
import type { Database, DatabaseError, LeafPeek } from "../src/index.js";
import { Running } from "../src/kit.js";
import { type With, event, playInTurn, state } from "../src/testing.js";
import { type End, NO_CARGO, NO_STORE, buildReader, hasCargo, inTheMemory, inTheReader, kitAt, onTheDisk, store } from "./database-places.js";
import { manifest } from "./given.js";

interface Case { what: string; room?: number; clock?: "runs"; lies?: object; steps: object[] }
const { cases }: { cases: Case[] } = JSON.parse(readFileSync(new URL("../../../tests/plugin-database.json", import.meta.url), "utf8"));
const OLD = readFileSync(new URL("../../../tests/from_0_4_0/folder/plugin-data/market_analyzer/scans.sqlite3", import.meta.url));
const DB = "made-up.sqlite3";
/** A database that Node's own SQLite makes, and in which a table calls a function that the kit's does not have. */
const UNKNOWN_FUNCTION = ((): Buffer => {
  const folder = mkdtempSync(join(tmpdir(), "leafpeek-kit-database-")), file = join(folder, "made.sqlite3");
  try {
    const database = new DatabaseSync(file);
    database.exec("create table a (b text check (json_valid(b)))");
    database.close();
    return readFileSync(file);
  } finally {
    rmSync(folder, { recursive: true, force: true, maxRetries: 10 });
  }
})();

const utf8 = (text: string) => new TextEncoder().encode(text);
/** What fails, in its kind and its sentence. */
const failing = (does: () => unknown): Promise<[string, string]> => (async () => does())().then(() => { throw new Error("nothing failed"); }, (error: DatabaseError) => {
  if (error.kind === undefined) throw error;
  return [error.kind, error.message];
});
const kindOf = async (does: () => unknown): Promise<string> => (await failing(does))[0];
const numbersIn = (db: Database): unknown[] => db.ask<{ b: unknown }>("select b from a order by rowid").map(({ b }) => b);
/** What another program finds in the file: that it is whole, and the numbers in the table `a`. */
async function numbersAt(end: End, name = DB): Promise<unknown[]> {
  const db = await kitAt(end).databases.databases.open(name);
  return numbersIn(db);
}
/** Kept once all that began is done. Nothing in these tests waits for a clock. */
const settled = async (kit: ReturnType<typeof kitAt>): Promise<void> => { for (let round = 0; round < 3; round += 1) await kit.files.done(); };

/** So many turns that everything that waits for nobody has gone on. */
const settledTurns = async (): Promise<void> => { for (let turn = 0; turn < 5; turn += 1) await new Promise((goes) => setImmediate(goes)); };

let reader: ReturnType<typeof inTheReader> | undefined;
beforeAll(() => {
  if (!store || !hasCargo) return;
  buildReader();
  reader = inTheReader();
}, 900_000);
afterAll(() => reader?.stop());

const disks: { stop(): void }[] = [];
afterEach(() => { for (const disk of disks.splice(0)) disk.stop(); });
/** It is gone after the test. */
function aDisk(its?: Parameters<typeof onTheDisk>[0]): ReturnType<typeof onTheDisk> {
  const disk = onTheDisk(its);
  disks.push(disk);
  return disk;
}

const ENDS: [string, boolean, string, (room?: number) => End][] = [
  ["in the memory", true, "", inTheMemory],
  ["on a disk", true, "", () => aDisk()],
  ["with LeafPeek's reader", hasCargo, `: ${NO_CARGO}`, () => reader!],
];

if (!store) test.skip(`nothing of the database is looked at: ${NO_STORE}`, () => undefined);

describe.runIf(store).each(ENDS)("a database %s", (where, isThere, why, made) => {
  const its = test.skipIf(!isThere);
  if (!isThere) test.skip(`is looked at nowhere${why}`, () => undefined);
  let end: End;
  beforeEach(async () => { if (isThere && where === "with LeafPeek's reader") await reader!.anew(); end = made(); });

  /** Takes room away until so many bytes are left for all of the plugin's files. */
  async function roomFor(bytes: number): Promise<void> {
    const left = (await end.place.stands("none.sqlite3")).mayBecome;
    for (let taken = 0; left - taken > bytes; taken += 1_000_000) await end.write(`filling-${taken}.txt`, new Uint8Array(Math.min(1_000_000, left - taken - bytes)));
  }

  for (const { what, room, clock, lies, steps } of cases) its(what, async () => {
    if (room !== undefined) await roomFor(room);
    for (const [name, bytes] of Object.entries(filesThatLie(lies))) await end.write(name, bytes);
    let time = 0, breaks = 0, breaksProgram = false;
    const kit = kitAt(end, {
      now() {
        if (breaksProgram) { breaksProgram = false; throw new Error("the clock broke"); } // which stands for any trap in the program
        return clock === "runs" ? (time += 100) : 1_800_000_000_000;
      },
      change: (piece, hands) => ((breaks -= 1) >= 0 ? Promise.reject(new Error("it broke")) : hands()),
    });
    const outside = {
      read: (name: string) => end.look(name),
      async somebody(name: string) { const bytes = (await end.look(name))!; bytes[63] = 7; await end.write(name, bytes); },
      fills: (bytes: number) => end.write("more.txt", new Uint8Array(bytes)),
      breaks: (times: number) => { breaks = times; },
      breaksProgram: () => { breaksProgram = true; },
    };
    expect(await playCase(kit.databases.databases, structuredClone(steps), outside)).toEqual([]);
  }, 60_000); // a sort that fills the memory takes a second or two, and more beside other tests

  its("the store of version 0.4.0 opens, and gives what Node's own SQLite finds in it", async () => {
    await end.write("scans.sqlite3", OLD);
    const db = await kitAt(end).databases.databases.open("scans.sqlite3"), folder = mkdtempSync(join(tmpdir(), "leafpeek-kit-database-"));
    try {
      writeFileSync(join(folder, "scans.sqlite3"), OLD);
      const theirs = new DatabaseSync(join(folder, "scans.sqlite3"), { readOnly: true });
      try {
        const tables = "select name from sqlite_schema where type = 'table' order by name", names = db.ask<{ name: string }>(tables).map(({ name }) => name);
        expect(names).toEqual(theirs.prepare(tables).all().map(({ name }) => name));
        expect(names).toHaveLength(8);
        for (const name of names) expect(db.ask(`select * from ${name}`), name).toEqual(theirs.prepare(`select * from ${name}`).all().map((row) => ({ ...row })));
      } finally {
        theirs.close();
      }
    } finally {
      rmSync(folder, { recursive: true, force: true, maxRetries: 10 });
    }
    await db.close();
    expect(Buffer.from((await end.look("scans.sqlite3"))!).equals(OLD)).toBe(true);
  });

  const changed = (does: (file: Buffer) => void): Buffer => { const file = Buffer.from(OLD); does(file); return file; };
  const BROKEN: [string, string, Uint8Array, string?][] = [
    ["a text", "damaged", utf8("Nothing that SQLite could read. ".repeat(40))],
    ["a short text", "damaged", utf8("x")],
    ["one cut off in a page", "damaged", OLD.subarray(0, OLD.length - 1000)],
    ["one without its last page", "damaged", OLD.subarray(0, OLD.length - 4096)],
    ["one with a page too many", "damaged", Buffer.concat([OLD, Buffer.alloc(4096)])],
    ["one with a wrong page", "damaged", changed((file) => file.fill(0x5a, 4096, 8192))],
    ["one that is changed through a second file", "journal", changed((file) => file.fill(2, 18, 20))],
    ["one that says so in its first byte for it alone", "journal", changed((file) => file.fill(2, 18, 19))],
    ["one that says so in its second byte for it alone", "journal", changed((file) => file.fill(2, 19, 20))],
    ["one of a newer format", "not usable", changed((file) => file.writeUInt32BE(5, 44))],
    ["one with a function that SQLite does not have here", "not usable", UNKNOWN_FUNCTION],
    ["one with a journal", "journal", OLD, "-journal"],
    ["one with a WAL", "journal", OLD, "-wal"],
  ];
  for (const [what, kind, file, beside] of BROKEN) its(`${what} is refused, and stays as it is`, async () => {
    await end.write(DB, file);
    if (beside) await end.write(DB + beside, utf8("x"));
    const kit = kitAt(end);
    expect(await kindOf(() => kit.databases.databases.open(DB))).toBe(kind);
    await kit.databases.end();
    expect(Buffer.from((await end.look(DB))!).equals(file)).toBe(true);
    // The plugin puts it aside and begins anew
    const next = kitAt(end);
    await kindOf(() => next.databases.databases.open(DB));
    await next.files.files.move(DB, "made-up-damaged.sqlite3");
    if (beside) { // it stays under the old name, and nothing opens there as long as it does (docs/plugins.md, "A database")
      expect(await kindOf(() => next.databases.databases.open(DB))).toBe("journal");
      await next.files.files.remove(DB + beside);
    }
    await (await next.databases.databases.open(DB)).close();
  });

  its("a file from elsewhere that becomes shorter with each deletion is as short in LeafPeek", async () => {
    const folder = mkdtempSync(join(tmpdir(), "leafpeek-kit-database-")), file = join(folder, "made.sqlite3");
    try {
      const theirs = new DatabaseSync(file);
      theirs.exec("pragma auto_vacuum = full; create table a (b); insert into a values (1), (hex(zeroblob(50000)))");
      theirs.close();
      await end.write(DB, readFileSync(file));
    } finally {
      rmSync(folder, { recursive: true, force: true, maxRetries: 10 });
    }
    const before = (await end.look(DB))!.length, db = await kitAt(end).databases.databases.open(DB);
    db.change("delete from a where b != 1");
    const { size } = db;
    await db.close();
    expect([size < before - 90_000, (await end.look(DB))!.length, await numbersAt(end)]).toEqual([true, size, [1]]);
  });

  its("the first hand-over goes a second after the first change, and the next a second after it", async () => {
    const kit = kitAt(end), db = await kit.databases.databases.open(DB);
    expect(kit.waits()).toEqual([]);
    db.run("create table a (b)");
    db.change("insert into a values (1)");
    expect([kit.waits(), await end.look(DB)]).toEqual([[1000], null]);
    kit.timeIsOver();
    db.change("insert into a values (2)"); // after the copy was made
    await settled(kit);
    expect([kit.waits(), await numbersAt(end)]).toEqual([[1000], [1]]);
    kit.timeIsOver();
    await settled(kit);
    expect([kit.waits(), await numbersAt(end), kit.log]).toEqual([[], [1, 2], []]);
  });

  its("a hand-over of several pieces is of one moment, whatever changes meanwhile", async () => {
    const seen: Piece[] = [], moments: Uint8Array[] = [];
    let between = (_: number): void => undefined;
    const kit = kitAt(end, { async change(piece, hands) { seen.push(piece); between(piece.before); const came = await hands(); if (came.version !== undefined) moments.push((await end.look(DB))!); return came; } });
    const db = await kit.databases.databases.open(DB);
    db.run("create table a (b integer, c text); create index by_b on a (b)");
    db.change("with recursive m(x) as (select 1 union all select x + 1 from m limit 300) insert into a select x, hex(zeroblob(4000)) from m");
    between = (before) => {
      if (before === 0) return;
      db.change("update a set b = -b where b = 1"); // in a part that has left
      db.change("update a set b = -b where b = 300"); // and in one of the last ones, which has not
      db.change("insert into a values (?, 'after')", [1000 + before]);
    };
    await db.saved();
    expect(seen.length).toBeGreaterThan(2);
    expect(seen.every(({ bytes, number }) => bytes.length <= 1_000_000 && number === 1)).toBe(true);
    between = () => undefined;
    await end.write("first.sqlite3", moments[0]!);
    const first = await kitAt(end).databases.databases.open("first.sqlite3");
    expect(first.ask("select count(*) as n, min(b) as low, max(b) as high from a")).toEqual([{ n: 300, low: 1, high: 300 }]);
    await db.close();
    const later = await kitAt(end).databases.databases.open(DB);
    expect(later.ask("select count(*) as n, min(b) as low from a where b < 1000")).toEqual([{ n: 300, low: -300 }]);
    expect(later.ask("select count(*) as n from a where c = 'after'")).toEqual([{ n: seen.filter(({ before, number }) => number === 1 && before > 0).length }]);
  });

  /** What becomes of the answer to one hand-over. */
  const LOST: [string, (hands: () => Promise<unknown>) => Promise<unknown>, string[]][] = [
    ["after it was taken", (hands) => hands(), []],
    ["when it was not taken", async () => undefined, ["not saved"]],
  ];
  for (const [what, comes, fails] of LOST) its(`an answer that is lost ${what} loses no change`, async () => {
    let lost = false;
    const kit = kitAt(end, { async change(_, hands) { if (!lost) return hands(); lost = false; await comes(hands); throw new Error("the answer was lost"); } });
    const db = await kit.databases.databases.open(DB);
    db.run("create table a (b); insert into a values (0)");
    await db.saved();
    lost = true;
    db.change("insert into a values (1)");
    const said = await db.saved().then(() => [], (error: DatabaseError) => [error.kind]);
    expect([said, kit.log.length]).toEqual([fails, fails.length]);
    db.change("insert into a values (2)");
    await db.saved();
    expect(await numbersAt(end)).toEqual([0, 1, 2]);
  });

  its("`close` while an older hand-over is being refused fails only when the next one is refused too", async () => {
    let refuses = false, closed: Promise<void> | undefined;
    const kit = kitAt(end, { change: async (_, hands) => {
      if (!refuses) return hands();
      refuses = false;
      closed = db.close(); // it comes while this answer is on its way
      return { refused: "failed" };
    } });
    const db = await kit.databases.databases.open(DB);
    db.run("create table a (b)");
    await db.saved();
    refuses = true;
    db.change("insert into a values (1)");
    expect(await kindOf(() => db.saved())).toBe("not saved");
    await closed;
    expect(await numbersAt(end)).toEqual([1]);
  });

  its("after one that was taken a new failure stands in the log again", async () => {
    let refuses = false;
    const kit = kitAt(end, { change: async (_, hands) => (refuses ? { refused: "failed" } : hands()) }), db = await kit.databases.databases.open(DB);
    db.run("create table a (b)");
    for (let time = 1; time <= 2; time += 1) {
      refuses = true;
      db.change("insert into a values (?)", [time]);
      for (let again = 0; again < 2; again += 1) expect(await kindOf(() => db.saved())).toBe("not saved");
      expect(kit.log.length).toBe(time);
      refuses = false;
      await db.saved();
    }
  });

  its("as long as nobody says what became of a hand-over, nothing else is handed over", async () => {
    let silent = false;
    const handed: number[] = [];
    const kit = kitAt(end, {
      async change({ number }, hands) { handed.push(number); const came = await hands(); if (silent) throw new Error("the answer was lost"); return came; },
      stands: (name, wants) => (silent ? Promise.reject(new Error("no answer either")) : end.place.stands(name, wants)),
    });
    const db = await kit.databases.databases.open(DB);
    db.run("create table a (b); insert into a values (0)");
    silent = true;
    expect(await kindOf(() => db.saved())).toBe("not saved");
    db.change("insert into a values (1)");
    expect(await kindOf(() => db.saved())).toBe("not saved");
    expect(handed).toEqual([1]);
    silent = false;
    await db.saved();
    expect([handed, await numbersAt(end), kit.log.length]).toEqual([[1, 2], [0, 1], 1]);
  });

  its("a file that somebody else changed after a lost answer is not written over", async () => {
    let lost = false;
    const kit = kitAt(end, { async change(_, hands) { const came = await hands(); if (!lost) return came; await end.write(DB, OLD); throw new Error("the answer was lost"); } });
    const db = await kit.databases.databases.open(DB);
    db.run("create table a (b)");
    lost = true;
    expect(await failing(() => db.saved())).toEqual(["over", expect.stringContaining("somebody else changed the file of made-up.sqlite3, so it is not written over, and the last changes of this plugin are lost")]);
    expect([await kindOf(() => db.ask("select 1")), await kindOf(() => db.close()), kit.log.length]).toEqual(["over", "over", 1]);
    expect(Buffer.from((await end.look(DB))!).equals(OLD)).toBe(true);
    lost = false;
    expect((await kit.databases.databases.open(DB)).ask("select count(*) as n from visits")).toEqual([{ n: 8 }]);
  });

  its("a file that went or came meanwhile is somebody else's change too", async () => {
    const kit = kitAt(end), db = await kit.databases.databases.open(DB);
    db.run("create table a (b)");
    await end.write(DB, OLD); // the kit believes that there is none
    expect(await kindOf(() => db.saved())).toBe("over");
    const next = await kit.databases.databases.open(DB);
    next.run("create table a (b)");
    await end.remove(DB);
    expect(await kindOf(() => next.saved())).toBe("over");
    expect(await end.look(DB)).toBeNull();
  });

  its("a hand-over that was refused, and then a change elsewhere: nothing is missing", async () => {
    let refused = 0;
    const kit = kitAt(end, { change: async (_, hands) => ((refused -= 1) >= 0 ? { refused: "failed" } : hands()) });
    const db = await kit.databases.databases.open(DB);
    db.run("create table a (b); create table c (d)");
    db.change("with recursive m(x) as (select 1 union all select x + 1 from m limit 100) insert into c select hex(zeroblob(3000)) from m");
    await db.saved();
    refused = 2;
    db.change("insert into a values (1)");
    expect(await kindOf(() => db.saved())).toBe("not saved");
    db.change("delete from c where rowid > 3");
    expect(await kindOf(() => db.saved())).toBe("not saved");
    db.change("insert into a values (2)");
    await db.saved();
    const later = await kitAt(end).databases.databases.open(DB);
    expect([numbersIn(later), later.ask("select count(*) as n from c")]).toEqual([[1, 2], [{ n: 3 }]]);
  });

  /** The room goes between a change and its hand-over. */
  async function withoutRoom(): Promise<{ kit: ReturnType<typeof kitAt>; db: Database }> {
    await roomFor(300_000);
    const kit = kitAt(end), db = await kit.databases.databases.open(DB);
    db.run("create table a (b, c); insert into a values (1, hex(zeroblob(50000)))");
    await db.saved();
    db.change("insert into a values (2, hex(zeroblob(50000)))");
    await end.write("others.txt", new Uint8Array(150_000));
    expect(await failing(() => db.saved())).toEqual(["full", expect.stringContaining("LeafPeek had no room for the last changes of made-up.sqlite3")]);
    return { kit, db };
  }

  its("without room for a hand-over nothing more is changed, and reading goes on; then there is room, and it goes by itself", async () => {
    const { kit, db } = await withoutRoom();
    expect(await failing(() => db.change("delete from a"))).toEqual(["full", expect.stringContaining("close() and a new open() go back to what LeafPeek has")]);
    expect([await kindOf(() => db.run("create table d (e)")), await kindOf(() => db.whole(() => db.change("delete from a"))), numbersIn(db)]).toEqual(["full", "full", [1, 2]]);
    expect(db.whole(() => db.ask("select count(*) as n from a"))).toEqual([{ n: 2 }]);
    expect([kit.log.length, kit.waits().at(-1)]).toEqual([1, 10_000]);
    kit.timeIsOver();
    await settled(kit);
    expect([await kindOf(() => db.saved()), kit.waits().includes(10_000), await numbersAt(end), kit.log.length]).toEqual(["full", true, [1], 1]);
    await end.remove("others.txt");
    kit.timeIsOver();
    await settled(kit);
    expect(await numbersAt(end)).toEqual([1, 2]);
    db.change("insert into a values (3, '')");
    await db.close();
    expect(await numbersAt(end)).toEqual([1, 2, 3]);
  });

  its("somebody else who changes the file while there is no room is seen at once, and not only when there is some", async () => {
    const { kit, db } = await withoutRoom();
    await end.write(DB, OLD);
    await end.write("more.txt", new Uint8Array((await end.place.stands(DB)).mayBecome - OLD.length));
    expect([await kindOf(() => db.saved()), await kindOf(() => db.close()), kit.log.length]).toEqual(["over", "over", 2]);
    expect(Buffer.from((await end.look(DB))!).equals(OLD)).toBe(true);
  });

  its("too many files are want of room too, and LeafPeek is told how much is wanted", async () => {
    const asked: unknown[] = [];
    let refused: string | null = "too many";
    const kit = kitAt(end, { change: async (_, hands) => (refused ? { refused } : hands()), stands: async (name, wants) => { asked.push(wants); return { ...(await end.place.stands(name, wants)), ...(refused && { mayBecome: 0 }) }; } });
    const db = await kit.databases.databases.open(DB);
    db.run("create table a (b)");
    expect([await kindOf(() => db.saved()), asked]).toEqual(["full", [8192]]);
    refused = null;
    await db.saved();
    db.change("insert into a values (1)");
    await db.close();
    expect(await numbersAt(end)).toEqual([1]);
  });

  its("after a hand-over `most` is what LeafPeek says then", async () => {
    await roomFor(300_000);
    const db = await kitAt(end).databases.databases.open(DB);
    db.run("create table a (b)");
    await end.write("others.txt", new Uint8Array(100_000));
    expect(db.most).toBe(300_000);
    await db.saved();
    expect(db.most).toBe(200_000);
  });

  its("`close` called twice at once closes once, and both wait for it", async () => {
    let goes = (): void => undefined;
    const held = new Promise<void>((over) => { goes = over; }), done: string[] = [], kit = kitAt(end, { async change(_, hands) { await held; return hands(); } });
    const db = await kit.databases.databases.open(DB);
    db.run("create table a (b); insert into a values (1)");
    const both = ["first", "second"].map((which) => db.close().then(() => void done.push(which)));
    await settledTurns();
    expect(done).toEqual([]);
    goes();
    await Promise.all(both);
    expect([done.length, await numbersAt(end)]).toEqual([2, [1]]);
  });

  its("without room the plugin's own way out is to close and open: then it has what was taken last, and may delete", async () => {
    const { kit, db } = await withoutRoom(), told: string[] = [], { gaveUp } = end.place;
    end.place.gaveUp = async (name) => { told.push(name); await gaveUp(name); };
    try {
      expect(await failing(() => db.close())).toEqual(["full", "database.close: made-up.sqlite3 is closed, and its last changes are lost: there was no room for them"]);
      expect([kit.log.length, told]).toEqual([2, [DB]]); // at once, since the plugin may end now
      const next = await kit.databases.databases.open(DB);
      expect([numbersIn(next), told]).toEqual([[1], [DB]]);
      next.change("delete from a");
      next.change("insert into a values (4, hex(zeroblob(20000)))");
      await next.close();
      await (await kit.databases.databases.open(DB)).close();
      expect([await numbersAt(end), told]).toEqual([[4], [DB]]);
    } finally {
      end.place.gaveUp = gaveUp;
    }
  });

  its("where LeafPeek could not be told of it at the close, the next open tells it, and only once", async () => {
    const { kit, db } = await withoutRoom(), told: string[] = [], { gaveUp } = end.place;
    end.place.gaveUp = async () => { throw new Error("lost"); };
    try {
      expect(await kindOf(() => db.close())).toBe("full");
      end.place.gaveUp = async (name) => void told.push(name);
      await (await kit.databases.databases.open(DB)).close();
      await (await kit.databases.databases.open(DB)).close();
      expect(told).toEqual([DB]);
    } finally {
      end.place.gaveUp = gaveUp;
    }
  });

  /** Takes more than 100 MB, which stays with SQLite's program. */
  const LARGE = "with recursive m(x) as (select 1 union all select x + 1 from m limit 250000) select count(y) as n from (select hex(zeroblob(150)) || x as y from m order by y desc limit -1 offset 1)";
  /** Does what waits for some seconds without a change, and nothing that waits for anything else. Gives whether there was such a thing. */
  const quiet = async (kit: ReturnType<typeof kitAt>): Promise<boolean> => { const waits = kit.waits().includes(5000); if (waits) kit.timeIsOver(); await settled(kit); return waits; };

  its("after a question that took much memory LeafPeek is asked for a new start, once everything is kept, no `whole` is open and nothing was changed for 5 seconds", async () => {
    const { startAnew } = end.place, log: string[] = [];
    let will = true;
    end.place.startAnew = async (name) => { log.push(name); return will; };
    try {
      const kit = kitAt(end), db = await kit.databases.databases.open(DB);
      db.run("create table a (b)");
      await db.saved();
      db.ask("select count(*) as n from a");
      expect(await quiet(kit)).toBe(false); // a small one
      db.change("insert into a values (1)");
      db.whole(() => { db.ask(LARGE); });
      expect(await quiet(kit)).toBe(false); // a change is not kept yet
      await db.saved();
      await settled(kit);
      expect(log).toEqual([]); // the plugin may be about to change more
      expect([await quiet(kit), log]).toEqual([true, [DB]]);
      db.ask("select 1 as n");
      expect([await quiet(kit), log]).toEqual([false, [DB]]); // it is told already
      db.change("insert into a values (2)"); // takes the wish back
      will = false;
      await db.saved();
      expect([await quiet(kit), log]).toEqual([true, [DB, DB]]);
      db.change("insert into a values (3)");
      await db.saved();
      db.ask(LARGE);
      expect([await quiet(kit), log]).toEqual([false, [DB, DB]]); // LeafPeek has done it before, and does so once
      await db.close();
    } finally {
      end.place.startAnew = startAnew;
    }
  }, 60_000);

  its("a plugin that changes its tables in steps, each after the last is saved, is not started anew between two of them", async () => {
    const { startAnew } = end.place, log: string[] = [], kit = kitAt(end);
    end.place.startAnew = async () => { log.push("asked"); return true; };
    try {
      const db = await kit.databases.databases.open(DB);
      db.run("create table a (b)");
      db.ask(LARGE);
      await db.saved();
      for (let step = 1; step <= 3; step += 1) {
        db.change("insert into a values (?)", [step]);
        await db.saved();
        expect([await quiet(kit), log]).toEqual([true, []]); // it was changed since that began to wait
      }
      expect([await quiet(kit), log]).toEqual([true, ["asked"]]);
      await db.close();
    } finally {
      end.place.startAnew = startAnew;
    }
  }, 60_000);

  its("a wish for a new start that waits for its turn is not told any more once the plugin has changed something", async () => {
    const { startAnew } = end.place, log: string[] = [], kit = kitAt(end);
    end.place.startAnew = async () => { log.push("asked"); return true; };
    try {
      const db = await kit.databases.databases.open(DB);
      db.run("create table a (b)");
      db.ask(LARGE);
      await db.saved();
      await settled(kit);
      let goesOn = (): void => undefined;
      const before = kit.files.inTurn(() => new Promise<void>((goes) => { goesOn = goes; })); // such as a file that is being written
      expect(kit.waits()).toContain(5000);
      kit.timeIsOver();
      await settledTurns();
      db.change("insert into a values (1)");
      goesOn();
      await before;
      await db.saved();
      await settled(kit);
      expect(log).toEqual([]);
      expect([await quiet(kit), log]).toEqual([true, ["asked"]]); // once it has been quiet again
      await db.close();
    } finally {
      end.place.startAnew = startAnew;
    }
  }, 60_000);

  its("a question within a `whole` that changes nothing asks for a new start when the whole is over", async () => {
    const { startAnew } = end.place, log: string[] = [], kit = kitAt(end);
    end.place.startAnew = async () => { log.push("asked"); return true; };
    try {
      const db = await kit.databases.databases.open(DB);
      db.whole(() => { db.ask(LARGE); log.push("within"); });
      expect([await quiet(kit), log]).toEqual([true, ["within", "asked"]]);
    } finally {
      end.place.startAnew = startAnew;
    }
  }, 60_000);

  its("a failure while it is looked how much memory there is takes the place of no answer and stops no saving", async () => {
    const kit = kitAt(end), db = await kit.databases.databases.open(DB);
    db.run("create table a (b)");
    const looks = vi.spyOn(Program.prototype, "memory", "get").mockImplementation(() => { throw new Error("made up"); });
    try {
      db.change("insert into a values (1)");
      expect(numbersIn(db)).toEqual([1]);
      await db.saved();
      expect(await kindOf(() => db.ask("select nothing"))).toBe("refused");
      db.change("insert into a values (2)");
      await db.saved();
      await settled(kit);
      expect(looks).toHaveBeenCalled();
    } finally {
      looks.mockRestore();
    }
    expect([await numbersAt(end), kit.log]).toEqual([[1, 2], []]);
  });

  its("each hand-over says what there is still no room for, until the plugin has deleted something or there is more room", async () => {
    for (const how of ["deletes", "more room"]) {
      await roomFor(300_000);
      const wants: unknown[] = [], kit = kitAt(end, { change: (piece, hands) => { wants.push(piece.wants); return hands(); } }), db = await kit.databases.databases.open(DB);
      db.run("create table if not exists a (b, c); delete from a; insert into a values (1, hex(zeroblob(50000)))");
      await end.write("others.txt", new Uint8Array(150_000));
      await db.saved();
      const large = () => db.change("insert into a values (2, hex(zeroblob(50000)))");
      expect(await kindOf(large)).toBe("full");
      await settled(kit);
      db.change("insert into a values (3, '')"); // it has room
      await db.saved();
      expect(wants).toEqual([undefined, db.most + 4096]);
      if (how === "deletes") db.change("delete from a where b = 1");
      else {
        await end.remove("others.txt");
        db.change("insert into a values (4, '')");
        await db.saved(); // by its answer the kit learns of the room
        expect(wants.length).toBe(3);
        db.change("insert into a values (5, '')");
      }
      await db.saved();
      expect(wants.at(-1)).toBeUndefined();
      large();
      await db.close();
      if (how === "deletes") await end.remove("others.txt");
      await end.remove(DB);
      await end.nextRun();
    }
  });

  its("the log says why the last changes were not taken, where that is not for want of room", async () => {
    const ways: [string, string][] = [["at the end", "the plugin ended just after it had handed over as much as LeafPeek takes in 10 seconds"], ["failed", 'LeafPeek refused them ("failed")']];
    for (const [refused, why] of ways) {
      const kit = kitAt(end, { change: async () => ({ refused }) }), db = await kit.databases.databases.open(DB);
      db.run("create table a (b)");
      await kit.databases.end();
      expect(kit.log.at(-1)).toContain(`its last changes are lost: ${why}`);
    }
  });

  its("a change that has no room asks whether there is some by now", async () => {
    await roomFor(300_000);
    await end.write("others.txt", new Uint8Array(200_000));
    const asked: unknown[] = [], kit = kitAt(end, { stands: (name, wants) => { asked.push(wants); return end.place.stands(name, wants); } }), db = await kit.databases.databases.open(DB);
    expect([db.most, db.size]).toEqual([100_000, 0]);
    const large = () => db.run("create table a (b); insert into a values (hex(zeroblob(100000)))");
    await end.remove("others.txt");
    expect(await kindOf(large)).toBe("full");
    await settled(kit);
    expect([asked, db.most]).toEqual([[104_096], 300_000]);
    large();
    expect(db.size).toBeGreaterThan(200_000);
  });

  its("`close` hands over what is left, also what came while another hand-over was on its way, and takes nothing afterwards", async () => {
    let goes = (): void => undefined, held: Promise<void> | undefined;
    const kit = kitAt(end, { async change(_, hands) { await held; return hands(); } });
    const db = await kit.databases.databases.open(DB);
    db.run("create table a (b); insert into a values (1)");
    held = new Promise((over) => { goes = over; });
    const saved = db.saved();
    db.change("insert into a values (2)");
    const closed = db.close();
    expect(await kindOf(() => db.change("insert into a values (3)"))).toBe("over");
    expect(await kindOf(() => kit.databases.databases.open(DB))).toBe("refused"); // it is not closed yet
    goes();
    await Promise.all([saved, closed]);
    expect(await numbersAt(end)).toEqual([1, 2]);
  });

  its("at the plugin's end all goes over, also of a database that was still being opened", async () => {
    const kit = kitAt(end), db = await kit.databases.databases.open(DB);
    db.run("create table a (b); insert into a values (1)");
    await kit.databases.end();
    expect([await numbersAt(end), await kindOf(() => db.change("insert into a values (2)")), await kindOf(() => kit.databases.databases.open(DB))]).toEqual([[1], "over", "refused"]);
    const next = kitAt(end), opening = next.databases.databases.open(DB);
    await next.databases.end();
    expect(await kindOf(async () => (await opening).ask("select 1"))).toBe("over");
  });

  its("the hand-overs are counted through the whole run, and a new run begins anew", async () => {
    const numbers: number[] = [], change = (piece: Piece, hands: () => Promise<any>) => { numbers.push(piece.number); return hands(); }, kit = kitAt(end, { change });
    for (const sql of ["create table a (b)", "insert into a values (1)"]) {
      const db = await kit.databases.databases.open(DB);
      db.run(sql);
      await db.close();
    }
    await end.nextRun();
    const db = await kitAt(end, { change }).databases.databases.open(DB);
    db.run("insert into a values (2)");
    await db.close();
    expect([numbers, await numbersAt(end)]).toEqual([[1, 2, 1], [1, 2]]);
  });
});

describe.runIf(store)("a database on a disk", () => {
  /** A disk whose functions a test can change, and a plugin whose database has one row there. */
  async function withRow(its: Parameters<typeof onTheDisk>[0] = {}) {
    const end = aDisk(its), kit = kitAt(end), db = await kit.databases.databases.open(DB);
    db.run("create table a (b); insert into a values (1)");
    await db.saved();
    return { end, kit, db, old: (await end.look(DB))!, names: () => readdirSync(end.at).sort() };
  }
  const broken = (code: string): never => { throw Object.assign(new Error(`${code}: /a/whole/path`), { code }); };
  const isOld = async (end: End, old: Uint8Array): Promise<boolean> => Buffer.from((await end.look(DB))!).equals(old);

  test.each(["ENOSPC", "EIO"])("a write that fails (%s) leaves the old file and nothing else, more is changed meanwhile, and all of it goes with the next one", async (code) => {
    for (const name of ["copyFileSync", "openSync", "writeSync", "fsyncSync", "renameSync"] as const) {
      let breaks = false;
      const { end, kit, db, old, names } = await withRow({ fs: { [name]: (...given: unknown[]) => (breaks ? broken(code) : (fs[name] as (...given: unknown[]) => unknown)(...given)) } });
      breaks = true;
      db.change("insert into a values (2)");
      expect(await failing(() => db.saved()), name).toEqual(["not saved", expect.stringContaining("They stay in the open database, and go with the next ones")]);
      expect([await isOld(end, old), names(), kit.log.join().includes("/a/whole/path")], name).toEqual([true, [DB], false]);
      db.change("insert into a values (3)"); // also on a full disk, which is no limit of the plugin's own
      breaks = false;
      await db.saved();
      expect([await numbersAt(end), names()], name).toEqual([[1, 2, 3], [DB]]);
    }
  });

  test("a disk that says nothing of a part of the bytes gets the rest as well", async () => {
    const { end, db } = await withRow({ fs: { writeSync: (file: number, bytes: Uint8Array, from: number, length: number, at: number) => fs.writeSync(file, bytes, from, Math.min(length, 1000), at) } });
    db.change("insert into a values (?)", ["x".repeat(20_000)]);
    await db.close();
    expect(await numbersAt(end)).toEqual([1, "x".repeat(20_000)]);
  });

  test("a disk that takes no more bytes and says nothing of it is an error, and no loop without an end", async () => {
    let takes = true;
    const { end, db, old, names } = await withRow({ fs: { writeSync: (file: number, bytes: Uint8Array, from: number, length: number, at: number) => (takes ? fs.writeSync(file, bytes, from, length, at) : 0) } });
    takes = false;
    db.change("insert into a values (2)");
    expect([await kindOf(() => db.saved()), await isOld(end, old), names()]).toEqual(["not saved", true, [DB]]);
    takes = true;
    await db.close();
    expect(await numbersAt(end)).toEqual([1, 2]);
  });

  test("the file is written down before it gets its name, and the folder after it, where the system can", async () => {
    for (const windows of [false, true]) {
      const steps: string[] = [], opened = new Map<number, string>(), disk: { at?: string } = {};
      const { end, db } = await withRow({ windows, fs: {
        openSync: (at: string, how: number) => { const its = fs.openSync(at, how); opened.set(its, at); return its; },
        closeSync: (its: number) => { opened.delete(its); fs.closeSync(its); },
        fsyncSync: (its: number) => { fs.fsyncSync(its); steps.push(opened.get(its) === disk.at ? "folder" : "file"); },
        renameSync: (from: string, to: string) => { fs.renameSync(from, to); steps.push("name"); },
      } });
      disk.at = end.at;
      steps.length = 0;
      db.change("insert into a values (2)");
      await db.saved();
      expect([steps, opened.size]).toEqual([windows || process.platform === "win32" ? ["file", "name"] : ["file", "name", "folder"], 0]);
    }
  });

  test("an error after the new file has got its name loses nothing, and the kit knows its own file again", async () => {
    let lies = false;
    const { end, kit, db, names } = await withRow({ fs: { renameSync: (from: string, to: string) => { fs.renameSync(from, to); if (lies) broken("EIO"); } } });
    lies = true;
    db.change("insert into a values (2)");
    await db.saved();
    lies = false;
    db.change("insert into a values (3)");
    await db.close();
    expect([await numbersAt(end), names(), kit.log]).toEqual([[1, 2, 3], [DB], []]);
  });

  test("the same when the system says that somebody holds the file, and it has its name all the same", async () => {
    let lies = false;
    const { end, kit, db } = await withRow({ windows: true, fs: { renameSync: (from: string, to: string) => { fs.renameSync(from, to); if (lies) broken("EPERM"); } } });
    lies = true;
    db.change("insert into a values (2)");
    await db.saved();
    expect([await numbersAt(end), kit.log]).toEqual([[1, 2], []]);
  });

  test("a file that somebody holds for a moment is waited for, and looked at anew before each try", async () => {
    let held = 0, meanwhile = (): void => undefined;
    const { end, db } = await withRow({ windows: true, fs: { renameSync: (from: string, to: string) => { if ((held -= 1) >= 0) { meanwhile(); broken("EPERM"); } fs.renameSync(from, to); } } });
    held = 3;
    db.change("insert into a values (2)");
    await db.saved();
    expect(await numbersAt(end)).toEqual([1, 2]);
    held = 3;
    meanwhile = () => writeFileSync(join(end.at, DB), OLD); // whoever held it has changed it
    db.change("insert into a values (3)");
    expect(await kindOf(() => db.saved())).toBe("over");
    expect(await isOld(end, OLD)).toBe(true);
  });

  test("what somebody else writes while the new file is made is not written over, and nothing is left of the new one", async () => {
    for (const name of ["copyFileSync", "fsyncSync"] as const) {
      let somebody = false;
      const disk: { at?: string } = {}, { end, db, names } = await withRow({ fs: { [name]: (...given: unknown[]) => { if (somebody) writeFileSync(join(disk.at!, DB), OLD); (fs[name] as (...given: unknown[]) => unknown)(...given); } } });
      disk.at = end.at;
      somebody = true;
      db.change("insert into a values (2)");
      expect(await kindOf(() => db.saved()), name).toBe("over");
      expect([await isOld(end, OLD), names()], name).toEqual([true, [DB]]);
    }
  });

  /** Windows may refuse the new name while somebody has the file open. */
  test.skipIf(process.platform === "win32")("who has the old file open goes on reading the old one, whole", async () => {
    const { end, db, old } = await withRow(), file = fs.openSync(join(end.at, DB), "r");
    try {
      db.change("insert into a values (2)");
      await db.saved();
      expect([Buffer.from(fs.readFileSync(file)).equals(old), await numbersAt(end)]).toEqual([true, [1, 2]]);
    } finally {
      fs.closeSync(file);
    }
  });

  /** How often a whole file was read since it was last asked. */
  function readings(): { fs: object; since(): number } {
    let many = 0;
    return { fs: { readFileSync: (file: number) => { many += 1; return fs.readFileSync(file); } }, since: () => { const its = many; many = 0; return its; } };
  }

  test("somebody else's change shows also where the file has the same size as before, and also where it has the same time", async () => {
    for (const same of ["size", "time"]) {
      const { end, db, old } = await withRow(), at = join(end.at, DB), theirs = Buffer.concat([old, Buffer.alloc(same === "size" ? 0 : 4096)]);
      fs.utimesSync(at, 1000, 1000); // a time that can be given again just as it was
      await end.place.stands(DB);
      if (same === "size") theirs[theirs.length - 1]! ^= 1;
      writeFileSync(at, theirs);
      fs.utimesSync(at, 1000, same === "size" ? 2000 : 1000);
      db.change("insert into a values (2)");
      expect(await kindOf(() => db.saved()), same).toBe("over");
      expect(await isOld(end, theirs), same).toBe(true);
    }
  });

  test("a file whose time alone is another one goes on, and its bytes are read once for that and otherwise never", async () => {
    const reads = readings(), { end, kit, db, names } = await withRow({ fs: reads.fs }), at = join(end.at, DB);
    /** As a backup or a virus scanner can do. */
    const touches = (time: number): void => fs.utimesSync(at, new Date(time), new Date(time));
    reads.since();
    touches(1000);
    db.change("insert into a values (2)");
    await db.saved();
    expect(reads.since()).toBe(1);
    // Parts that came, changed and went since the file was opened are known too
    db.change("with recursive m(x) as (select 1 union all select x + 1 from m limit 50) insert into a select hex(zeroblob(3000)) from m");
    await db.saved();
    db.change("delete from a where typeof(b) = 'text'");
    db.change("insert into a values (3)");
    await db.saved();
    expect(reads.since()).toBe(0);
    touches(2000);
    db.change("insert into a values (4)");
    await db.close();
    expect([reads.since(), await numbersAt(end), names(), kit.log]).toEqual([1, [1, 2, 3, 4], [DB], []]);
    const next = await kit.databases.databases.open(DB);
    touches(3000);
    next.change("insert into a values (5)");
    await next.close();
    expect(await numbersAt(end)).toEqual([1, 2, 3, 4, 5]);
  });

  test("the same with a file whose last part is a short one, as another SQLite with small pages makes it", async () => {
    const { end, kit, db, names } = await withRow(), at = join(end.at, DB);
    await db.close();
    fs.rmSync(at);
    const other = new DatabaseSync(at);
    other.exec("pragma page_size = 1024; create table a (b); create table c (d); insert into a values (1)");
    other.close();
    expect(fs.statSync(at).size % 4096).toBe(3072);
    const again = await kit.databases.databases.open(DB);
    fs.utimesSync(at, 1000, 1000);
    again.change("insert into a values (2)"); // not in the last page
    await again.saved();
    fs.utimesSync(at, 2000, 2000);
    again.change("insert into c values (3)"); // in the last one
    await again.saved();
    fs.utimesSync(at, 3000, 3000);
    again.change("insert into a values (4)");
    await again.close();
    expect([await numbersAt(end), names(), kit.log]).toEqual([[1, 2, 4], [DB], []]);
    expect(fs.statSync(at).size % 4096).toBe(3072);
  });

  test("the time of the new file is taken once it is closed, since Windows may set it only then", async () => {
    const written = new Set<number>();
    let time = 0;
    const { end, db } = await withRow({ fs: { ftruncateSync: (file: number, size: number) => { fs.ftruncateSync(file, size); written.add(file); }, closeSync: (file: number) => { if (written.delete(file)) fs.futimesSync(file, (time += 1), time); fs.closeSync(file); } } });
    // The kit knows the file as its own, and so its bytes too when only its time changes
    fs.utimesSync(join(end.at, DB), 1000, 1000);
    db.change("insert into a values (2)");
    await db.close();
    expect(await numbersAt(end)).toEqual([1, 2]);
  });

  test("a file that another program changed and took back while it was copied is copied anew", async () => {
    let meanwhile = false;
    const { end, kit, db } = await withRow({ fs: { copyFileSync: (from: string, to: string, how: number) => {
      if (!meanwhile) return fs.copyFileSync(from, to, how);
      meanwhile = false;
      const old = readFileSync(from);
      writeFileSync(from, Buffer.from(old).fill(0x5a, old.length - 4096)); // what is not finished yet, in a part that the plugin does not change
      fs.copyFileSync(from, to, how);
      writeFileSync(from, old);
      fs.utimesSync(from, new Date(1000), new Date(1000));
    } } });
    db.run("create table c (d); insert into c values (hex(zeroblob(20000)))");
    await db.saved();
    meanwhile = true;
    db.change("insert into a values (2)");
    await db.saved();
    const db2 = await kitAt(end).databases.databases.open(DB);
    expect([numbersIn(db2), db2.ask("select d = hex(zeroblob(20000)) as same from c"), kit.log]).toEqual([[1, 2], [{ same: 1 }], []]);
  });

  test("while another SQLite is in the middle of a change nothing is written over, and then its change or ours goes on", async () => {
    for (const how of ["commit", "rollback"]) {
      const { end, kit, db, old, names } = await withRow(), theirs = new DatabaseSync(join(end.at, DB));
      try {
        theirs.exec("begin immediate; insert into a values (7)");
        expect(names()).toEqual([DB, `${DB}-journal`]);
        db.change("insert into a values (2)");
        expect(await failing(() => db.saved())).toEqual(["not saved", expect.stringContaining("They stay in the open database")]);
        expect([await isOld(end, old), names(), kit.waits().includes(10_000)]).toEqual([true, [DB, `${DB}-journal`], true]);
        theirs.exec(how);
      } finally {
        theirs.close();
      }
      if (how === "commit") expect(await kindOf(() => db.saved())).toBe("over");
      else await db.close();
      expect([await numbersAt(end), names()], how).toEqual([how === "commit" ? [1, 7] : [1, 2], [DB]]);
    }
  });

  test("another SQLite that begins while the new file is made is seen right before it gets its name, also where it has written in the file already", async () => {
    for (const spills of [false, true]) {
      let begins = false;
      const disk: { at?: string } = {}, { end, db, old } = await withRow({ fs: { fsyncSync: (file: number) => { fs.fsyncSync(file); if (!begins) return; begins = false; writeFileSync(join(disk.at!, `${DB}-journal`), "x"); if (spills) writeFileSync(join(disk.at!, DB), OLD); } } });
      disk.at = end.at;
      begins = true;
      db.change("insert into a values (2)");
      expect(await kindOf(() => db.saved())).toBe("not saved");
      expect(await isOld(end, spills ? OLD : old)).toBe(true);
      if (spills) writeFileSync(join(end.at, DB), old); // it takes its change back
      rmSync(join(end.at, `${DB}-journal`));
      await db.close();
      expect(await numbersAt(end)).toEqual([1, 2]);
    }
  });

  /** On Windows only some accounts may make a link to a file. */
  const links = (() => { const folder = mkdtempSync(join(tmpdir(), "leafpeek-kit-database-")); try { fs.symlinkSync(join(folder, "x"), join(folder, "y")); return true; } catch { return false; } finally { rmSync(folder, { recursive: true, force: true }); } })();
  test.skipIf(!links)("nothing is written through a link that lies where the new file is made, neither the first time nor later", async () => {
    const end = aDisk(), kit = kitAt(end), outside = join(end.at, "..", "outside.txt"), db = await kit.databases.databases.open(DB);
    fs.mkdirSync(end.at);
    writeFileSync(outside, "somebody's");
    db.run("create table a (b); insert into a values (1)");
    for (const number of [1, 3]) {
      fs.symlinkSync(outside, join(end.at, `${DB}~new-1-ours-${number}`));
      expect(await kindOf(() => db.saved())).toBe("not saved");
      await db.saved();
      db.change("insert into a values (?)", [number]);
    }
    await db.close();
    expect([await numbersAt(end), readFileSync(outside, "utf8"), readdirSync(end.at)]).toEqual([[1, 1, 3], "somebody's", [DB]]);
  });

  test.skipIf(!links)("a link in the file's place is refused, and what it leads to stays as it is", async () => {
    const end = aDisk(), outside = join(end.at, "..", "outside.sqlite3"), at = join(end.at, DB);
    fs.mkdirSync(end.at);
    writeFileSync(outside, OLD);
    fs.symlinkSync(outside, at);
    expect(await kindOf(() => kitAt(end).databases.databases.open(DB))).toBe("refused");
    // One that comes while the database is open
    rmSync(at);
    const db = await kitAt(end).databases.databases.open(DB);
    db.run("create table a (b)");
    await db.saved();
    rmSync(at);
    fs.symlinkSync(outside, at);
    db.change("insert into a values (1)");
    expect(await kindOf(() => db.saved())).toBe("not saved");
    expect([fs.lstatSync(at).isSymbolicLink(), readFileSync(outside).equals(OLD)]).toEqual([true, true]);
  });

  /** On Windows nothing can be opened without following a link. */
  test.skipIf(!links || process.platform === "win32")("nothing is read through a link that comes after the look", async () => {
    let comes = false;
    const disk: { at?: string } = {}, { end, kit, db } = await withRow({ fs: { openSync: (at: string, how: number) => { if (comes && at === join(disk.at!, DB)) { comes = false; rmSync(at); fs.symlinkSync(join(disk.at!, "..", "outside.sqlite3"), at); } return fs.openSync(at, how); } } });
    disk.at = end.at;
    writeFileSync(join(end.at, "..", "outside.sqlite3"), OLD);
    await db.close();
    comes = true;
    expect([await kindOf(() => kit.databases.databases.open(DB)), comes]).toEqual(["refused", false]);
  });

  test("beside 200 files there is no room for another one, and a database that is there still grows", async () => {
    const end = aDisk(), kit = kitAt(end);
    for (let number = 1; number <= 199; number += 1) await end.write(`${number}.txt`, utf8("x"));
    const db = await kit.databases.databases.open(DB);
    db.run("create table a (b); insert into a values (1)");
    await db.saved();
    db.change("insert into a values (2)");
    await db.close();
    const other = await kit.databases.databases.open("other.sqlite3");
    expect([other.most, await kindOf(() => other.run("create table a (b)")), await numbersAt(end), readdirSync(end.at).length]).toEqual([0, "full", [1, 2], 200]);
  });

  test("two runs on one folder never put an unfinished file of the other's in place, and neither takes the other's away", async () => {
    const one = await withRow(), theirs = join(one.end.at, `${DB}~new-2-theirs-1`);
    writeFileSync(theirs, one.old.subarray(0, 5000));
    one.db.change("insert into a values (2)");
    await one.db.close();
    await one.end.nextRun();
    expect([await numbersAt(one.end), one.names(), readFileSync(theirs).length]).toEqual([[1, 2], [DB, `${DB}~new-2-theirs-1`], 5000]);
  });

  test("a file that is being written while it is read is not opened", async () => {
    let writes = false;
    const { end, kit, db } = await withRow({ fs: { readFileSync: (file: number) => { const bytes = fs.readFileSync(file); if (writes) fs.appendFileSync(file, "more"); return bytes; }, openSync: (at: string, how: number) => fs.openSync(at, writes ? "r+" : how) } });
    await db.close();
    writes = true;
    expect(await failing(() => kit.databases.databases.open(DB))).toEqual(["refused", "leafpeek.database.open: LeafPeek could not read made-up.sqlite3. It was not opened, and stays as it is"]);
    expect((await end.look(DB))!.length).toBe(8196);
  });

  test("what a program left that was ended in the middle of a write is gone at the next start, and the old file is there", async () => {
    const { end, old, names } = await withRow();
    writeFileSync(join(end.at, `${DB}~new-7-gone-1`), old.subarray(0, 5000));
    await end.nextRun();
    expect([names(), await numbersAt(end)]).toEqual([[DB], [1]]);
  });

  test("a folder in the file's place, and a person's file whose name differs in capital letters, are left alone", async () => {
    const end = aDisk();
    fs.mkdirSync(join(end.at, DB), { recursive: true });
    await end.write("Other.sqlite3", OLD);
    for (const name of [DB, "other.sqlite3"]) expect(await kindOf(() => kitAt(end).databases.databases.open(name))).toBe("refused");
    expect([readdirSync(end.at).sort(), Buffer.from((await end.look("Other.sqlite3"))!).equals(OLD)]).toEqual([["Other.sqlite3", DB], true]);
  });

  test("the file goes by itself a second after a change, then not before 5 seconds, nor before ten times as long as the last write took; `saved` does not wait", async () => {
    let now = 1000, takes = 20;
    const end = aDisk({ now: () => now, fs: { ftruncateSync: (file: number, size: number) => { fs.ftruncateSync(file, size); now += takes; } } }), kit = kitAt(end, { every: () => end.place.every!() }), db = await kit.databases.databases.open(DB);
    db.run("create table a (b)");
    expect(kit.waits()).toEqual([1000]);
    kit.timeIsOver();
    await settled(kit);
    expect([kit.waits(), await numbersAt(end)]).toEqual([[], []]);
    now += 1500;
    db.change("insert into a values (1)");
    expect(kit.waits()).toEqual([3500]);
    takes = 2000;
    kit.timeIsOver();
    await settled(kit);
    expect(await numbersAt(end)).toEqual([1]);
    db.change("insert into a values (2)");
    expect(kit.waits()).toEqual([20_000]);
    await db.saved();
    expect(await numbersAt(end)).toEqual([1, 2]);
    now += 60_000;
    db.change("insert into a values (3)");
    expect(kit.waits().at(-1)).toBe(1000);
    await db.close();
  });

  test("a plugin from elsewhere has 5 MB for all its files, and one of LeafPeek's own a room for databases beside that of its small files", async () => {
    const more = "insert into a values (hex(zeroblob(400000)))", fills = async (room?: number): Promise<[unknown, string[]]> => {
      const end = aDisk({ room }), kit = kitAt(end), db = await kit.databases.databases.open(DB), said: string[] = [];
      db.run("create table a (b)");
      for (let time = 0; time < 7; time += 1) said.push(await Promise.resolve().then(() => void db.change(more)).then(() => "kept", (error: DatabaseError) => error.kind));
      await db.saved();
      said.push(await kit.files.files.write("small.txt", new Uint8Array(1_000_000)).then(() => "kept", (error) => error.reason));
      return [db.most, said];
    };
    expect(await fills()).toEqual([5_000_000, [...Array(6).fill("kept"), "full", "no room"]]);
    expect(await fills(180_000_000)).toEqual([180_000_000, Array(8).fill("kept")]);
  });
});

describe.runIf(store)("a database", () => {
  const opened = async (more: Parameters<typeof kitAt>[1] = {}) => {
    const end = inTheMemory(), kit = kitAt(end, more), db = await kit.databases.databases.open(DB);
    db.run("create table a (b)");
    return { end, kit, db };
  };

  test("a whole gives what its function gives, takes no function that waits, and can hold an error that was caught", async () => {
    const { db } = await opened();
    expect(db.whole(() => db.change("insert into a values (1)").last)).toBe(1);
    let begun = false;
    // @ts-expect-error the types refuse it too
    expect(await failing(() => db.whole(async () => { begun = true; db.change("insert into a values (2)"); }))).toEqual(["refused", "database.whole: the function is async, and a whole waits for nothing. So it did not even begin. Wait for what you need before you call `whole`"]);
    expect(begun).toBe(false);
    // @ts-expect-error the types refuse it too
    expect(await kindOf(() => db.whole(() => { db.change("insert into a values (3)"); return Promise.reject(new Error("nobody hears it")); }))).toBe("refused");
    expect(() => db.whole(() => { db.change("insert into a values (4)"); throw new Error("the plugin's own"); })).toThrow("the plugin's own");
    db.whole(() => { db.change("insert into a values (5)"); try { db.run("insert into nothing values (1)"); } catch { /* it goes on */ } });
    expect(numbersIn(db)).toEqual([1, 5]);
    expect(await kindOf(() => db.whole(5 as never))).toBe("refused");
  });

  test("of a function that gives a promise the error says what was taken back, and what is kept change by change", async () => {
    const { db } = await opened();
    let goes = (): void => undefined;
    const waits = new Promise<void>((over) => { goes = over; });
    let over: Promise<void> | undefined;
    const save = async (): Promise<void> => { db.change("insert into a values (1)"); await waits; db.change("insert into a values (2)"); };
    // @ts-expect-error the types refuse it too
    expect(await failing(() => db.whole(() => (over = save())))).toEqual(["refused", expect.stringContaining("What it had changed by then was taken back. What it changes after an `await` is kept, each change by itself")]);
    goes();
    await over;
    expect(numbersIn(db)).toEqual([2]);
  });

  /** Only looked at by the compiler. */
  test("the types of a whole take every function that gives no promise", async () => {
    const { db } = await opened();
    const any = (): any => 1, never = (): never => { throw new Error("mine"); }, perhaps = (): number | undefined => 1;
    const given: [any, number | undefined, { n: number }] = [db.whole(any), db.whole(perhaps), db.whole(() => ({ n: 1 }))];
    expect(given).toEqual([1, 1, { n: 1 }]);
    expect(() => db.whole(never)).toThrow("mine");
    db.whole(() => undefined);
    // @ts-expect-error one that gives a promise only sometimes
    db.whole((): number | Promise<number> => 1);
  });

  test("once it is closed nobody keeps SQLite's memory, also when the plugin keeps the old object", async () => {
    const { WebAssembly } = globalThis as any, { Instance } = WebAssembly, memories: WeakRef<object>[] = [];
    WebAssembly.Instance = function (...given: unknown[]) { const made = new Instance(...given); memories.push(new WeakRef(made.exports.memory)); return made; };
    const kept: Database[] = [], ends = [
      async (db: Database) => db.close(),
      async (db: Database, end: End) => { await end.write(DB, OLD); expect(await kindOf(() => db.saved())).toBe("over"); },
    ];
    try {
      for (const closes of ends) {
        const { end, db } = await opened();
        await closes(db, end);
        kept.push(db);
      }
    } finally {
      WebAssembly.Instance = Instance;
    }
    setFlagsFromString("--expose-gc");
    const collect = runInNewContext("gc") as () => void;
    for (let round = 0; round < 5; round += 1) { await settledTurns(); collect(); }
    expect(memories.map((one) => one.deref() === undefined)).toEqual([true, true]);
    expect(await failing(() => kept[0]!.ask("select 1"))).toEqual(["over", "database.ask: made-up.sqlite3 was closed. leafpeek.database.open opens it again"]);
    expect(await kindOf(() => kept[1]!.size)).toBe("over");
  });

  test("`saved` and `close` within a whole are refused, and change nothing of it", async () => {
    const { db } = await opened(), said: Promise<string>[] = [];
    db.whole(() => { db.change("insert into a values (1)"); said.push(kindOf(() => db.saved()), kindOf(() => db.close())); });
    expect([await Promise.all(said), numbersIn(db)]).toEqual([["refused", "refused"], [1]]);
  });

  test("the clock of SQL is the kit's, and the limit of 5 seconds goes by it", async () => {
    let now = 1_798_700_000_000;
    const { db } = await opened({ now: () => now });
    expect(db.ask("select datetime('now') as at")).toEqual([{ at: "2026-12-31 06:53:20" }]);
    now += 60_000;
    expect(db.ask("select datetime('now') as at")).toEqual([{ at: "2026-12-31 06:54:20" }]);
  });

  /** An error of JavaScript's own in the middle of a call stands for any trap: both leave the program's memory half written. */
  test("once the program broke it is never called again, what LeafPeek had is kept, and a new copy opens the file", async () => {
    let breaks = false, calls = 0;
    const { end, kit, db } = await opened({ now: () => { calls += 1; if (breaks) throw new Error("the clock broke"); return 0; } });
    await db.saved();
    db.change("insert into a values (1)");
    breaks = true;
    const [kind, said] = await failing(() => db.ask("select datetime('now')"));
    expect([kind, said]).toEqual(["over", expect.stringContaining("SQLite's program broke")]);
    breaks = false;
    calls = 0;
    const handed = (await end.look(DB))!;
    for (const does of [() => db.ask("select 1"), () => db.change("insert into a values (2)"), () => db.run("select 1"), () => db.whole(() => undefined), () => db.saved(), () => db.size, () => db.close()]) expect(await kindOf(does)).toBe("over");
    kit.timeIsOver();
    await settled(kit);
    expect([calls, kit.log.length, kit.log[0]]).toEqual([0, 1, expect.stringContaining("The changes since then are lost")]);
    expect(Buffer.from((await end.look(DB))!).equals(handed)).toBe(true);
    const next = await kit.databases.databases.open(DB);
    next.change("insert into a values (3)");
    await next.close();
    expect(await numbersAt(end)).toEqual([3]);
  });

  test("a program that broke while a hand-over was on its way hands over nothing more, and the file opens as it is", async () => {
    let breaks = false, pieces = 0, between: (() => void) | undefined;
    const end = inTheMemory(), kit = kitAt(end, { now: () => { if (breaks) throw new Error("the clock broke"); return 0; }, change: (_, hands) => { pieces += 1; between?.(); return hands(); } });
    const db = await kit.databases.databases.open(DB);
    db.run("create table a (b)");
    db.change("insert into a values (1)");
    await db.saved();
    db.change("with recursive m(x) as (select 1 union all select x + 1 from m limit 300) insert into a select hex(zeroblob(4000)) from m");
    pieces = 0;
    between = () => { breaks = true; try { db.ask("select 1"); } catch { /* it is over */ } breaks = false; };
    expect(await kindOf(() => db.saved())).toBe("over");
    between = undefined;
    expect([await numbersAt(end), pieces]).toEqual([[1], 1]);
    const next = await kit.databases.databases.open(DB);
    next.change("insert into a values (2)");
    await next.close();
    expect(await numbersAt(end)).toEqual([1, 2]);
  });

  test("a clock that asks the database is refused, and breaks nothing", async () => {
    let asks: (() => void) | undefined;
    const said: string[] = [], { db } = await opened({ now: () => { asks?.(); return 0; } });
    asks = () => { try { db.ask("select 1"); } catch (error) { said.push((error as DatabaseError).kind); } };
    expect(db.ask("select 7 as n")).toEqual([{ n: 7 }]);
    asks = undefined;
    expect([new Set(said), numbersIn(db)]).toEqual([new Set(["refused"]), []]);
  });

  test("a copy of the program that broke says so to everybody who calls it, and none of it runs", () => {
    let breaks = false, asked = 0;
    const program = new Program(moduleOf(store!), () => { asked += 1; if (breaks) throw new Error("the clock broke"); return 0; });
    program.open(new Uint8Array(), 1_000_000);
    program.run("create table a (b)");
    breaks = true;
    expect(() => program.ask("select 1 as a", [])).toThrow("SQLite's program broke, and nothing more can be asked of it");
    [breaks, asked] = [false, 0];
    for (const does of [() => program.ask("select 1 as a", []), () => program.change("insert into a values (1)", []), () => program.run("select 1"), () => program.begin(), () => program.takeBack(), () => program.look(), () => program.taken(), () => program.notTaken(), () => program.size]) expect(does).toThrow("SQLite's program is gone");
    expect(asked).toBe(0);
  });

  test("a copy for which there is no memory is no end: the same parts are found again", () => {
    const program = new Program(moduleOf(store!), () => 0);
    program.open(new Uint8Array(), 1_000_000);
    program.run("create table a (b)");
    const call = program.call.bind(program);
    let fails = true;
    program.call = (what, given) => { if (what === 15 && fails) { fails = false; throw new RangeError("Array buffer allocation failed"); } return call(what, given); };
    expect(() => program.look()).toThrow(RangeError);
    expect(program.look()).toMatchObject({ size: 8192, parts: 2 });
  });

  test("the file of an open database is neither moved nor removed, and no other gets its name", async () => {
    const { end, kit, db } = await opened(), { files } = kit.files, reasonOf = (does: Promise<unknown>) => does.then(() => "done", (error) => error.reason);
    await end.write("old.sqlite3", OLD);
    expect(await Promise.all([files.remove(DB), files.move(DB, "b.sqlite3"), files.move("old.sqlite3", DB)].map(reasonOf))).toEqual(["open", "open", "open"]);
    await expect(files.remove(DB)).rejects.toThrow("leafpeek.files.remove: the plugin has this database open. Wait for its close() first");
    await db.close();
    await files.move(DB, "b.sqlite3");
    expect((await files.list()).map(({ name }) => name)).toEqual(["b.sqlite3", "old.sqlite3"]);
  });

  test("a misspelt name of the database's own is an error, and so is a value that is no list", async () => {
    const { db } = await opened();
    expect(() => (db as any).aks("select 1")).toThrow('did you mean "ask"?');
    expect(await failing(() => db.ask("select ? as a", 5 as never))).toEqual(["refused", "database.ask: the values have to be a list, one for each `?`, and not a number"]);
    expect(await failing(() => db.ask(undefined as never))).toEqual(["refused", "database.ask: the statement has to be a text, and not undefined"]);
    expect(await failing(() => db.change("insert into a values (?)", new Array(1) as never))).toEqual(["refused", expect.stringContaining("value 1 is undefined")]);
  });

  test("no error holds a value that the plugin gave", async () => {
    const { db } = await opened();
    db.run("create table one (name text unique check (length(name) < 20))");
    db.change("insert into one values (?)", ["Madeupname"]);
    for (const given of ["Madeupname", "Madeupname".repeat(3), "Madeupname \ud800"]) expect((await failing(() => db.change("insert into one values (?)", [given])))[1]).not.toContain("Madeupname");
  });
});

describe.runIf(store)("a plugin with a database", () => {
  const DECLARED = manifest("events: [died]", "reads: []", "database: true");
  async function counts({ database, on, draw }: LeafPeek): Promise<void> {
    const db = await database.open("deaths.sqlite3");
    db.run("create table if not exists deaths (at real)");
    on("died", ({ time }) => { db.change("insert into deaths values (?)", [time]); });
    draw(() => [{ type: "stat", label: "Deaths", value: { number: db.ask<{ n: number }>("select count(*) as n from deaths")[0]!.n } }]);
  }

  test("is played like any other, and finds its rows the next time", async () => {
    const first = await playInTurn(counts, [event("died"), state(), event("died", {}, 5), state(), { type: "goodbye" }], { manifest: DECLARED });
    await first.ended;
    expect([first.drawings[1]?.panel, first.drawings[3]?.panel, first.log]).toMatchObject([[{ value: { number: 1 } }], [{ value: { number: 2 } }], []]);
    expect(first.files["deaths.sqlite3"]).toBeInstanceOf(Uint8Array);
    const next = await playInTurn(counts, [state()], { manifest: DECLARED, files: first.files });
    expect(next.last!.panel).toMatchObject([{ value: { number: 2 } }]);
  });

  test("has its changes in LeafPeek after each message, and a test can take its room away", async () => {
    const { files } = await playInTurn(counts, [event("died"), state()], { manifest: DECLARED });
    expect((await playInTurn(counts, [state()], { files })).last!.panel).toMatchObject([{ value: { number: 1 } }]);
    const fills = async (leafpeek: LeafPeek) => { const db = await leafpeek.database.open("a.sqlite3"); db.run("create table a (b); insert into a values (hex(zeroblob(100000)))"); };
    await expect(playInTurn(fills, [], { room: 100_000 })).rejects.toThrow("there is no room for this: a.sqlite3 may have 100,000 bytes now");
    await playInTurn(fills, [], { room: 300_000 });
  });

  test("hands over at its end what no time was left for, also what its `end` changes, and its files after that", async () => {
    const files = new Map<string, Uint8Array>(), log: string[] = [];
    const place = databasesInMemory(files, { program: async () => store!, after: () => undefined }); // the second is never over
    const running = new Running(async ({ database, files: its, end }) => {
      const db = await database.open(DB);
      db.run("create table a (b); insert into a values (1)");
      end(async () => { db.change("insert into a values (2)"); await its.write("ended.txt", "yes"); db.change("insert into a values (3)"); });
    }, { type: "hello" }, { where: "page", clock: { seconds: () => 0, date: () => "" }, files: inMemory(files), databases: (needs) => new DatabasesOfPlugin({ ...needs, place }), log: (line) => log.push(line) });
    await running.starting;
    expect(files.size).toBe(0);
    await running.receive({ type: "goodbye" });
    expect([[...files.keys()].sort(), log]).toEqual([["ended.txt", DB], []]);
    const end = inTheMemory();
    await end.write(DB, files.get(DB)!);
    expect(await numbersAt(end)).toEqual([1, 2, 3]);
  });

  test("without the line in its manifest it is told of it, and one that has no folder of that", async () => {
    await expect(playInTurn(counts, [], { manifest: manifest("events: [died]", "reads: []") })).rejects.toThrow('leafpeek.database.open: the manifest does not say that the plugin keeps a database. Add the line "database: true" to it');
    const kit = kitAt(inTheMemory(), { place: undefined });
    expect(await failing(() => kit.databases.databases.open(DB))).toEqual(["refused", "leafpeek.database.open: the plugin has no place for files here, and so none for a database"]);
  });

  test("the time of SQL in a test is the test's", async () => {
    const shows = async ({ database, draw }: LeafPeek) => { const db = await database.open("a.sqlite3"); draw(() => [{ type: "notice", text: String(db.ask("select datetime('now') as at")[0]!.at) }]); };
    const given: With = { date: "2026-12-31T08:00:00+01:00" };
    expect((await playInTurn(shows, [state({}, { time: 60 })], given)).last!.panel).toMatchObject([{ text: "2026-12-31 07:01:00" }]);
  });
});
