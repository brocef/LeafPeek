// Plays a plugin's database in orders by chance, with LeafPeek's own reader at the other end, and with a folder of the disk as in Node: what the plugin does between any two messages, answers that are lost, refusals, room that goes and comes, somebody else who changes the
// file, a program that breaks, and `close` at any moment. After each hand-over that was taken LeafPeek's file has to be the one that SQLite had at the moment of the copy, in every byte. And no change is ever lost without the plugin
// being told.
//
//     LEAFPEEK_DATABASE_SECONDS=60 npx vitest run test/database-orders.test.ts        in web/plugin-kit, for other orders and longer
//     LEAFPEEK_DATABASE_SEED=17 npx vitest run test/database-orders.test.ts           one order alone, which a failure names
import { readFileSync, utimesSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { afterAll, beforeAll, expect, test } from "vitest";
import { PART, Program, moduleOf } from "../src/database-program.js";
import type { Database, DatabaseError } from "../src/index.js";
import { type End, NO_CARGO, NO_STORE, buildReader, hasCargo, inTheReader, kitAt, onTheDisk, store } from "./database-places.js";

/** Given by who runs Node. */
const { LEAFPEEK_DATABASE_SECONDS: SECONDS, LEAFPEEK_DATABASE_SEED: SEED } = process.env;
const ORDERS = 150, DB = "made-up.sqlite3", MOST = 5_000_000;
/** The calls of the program (rust/kit-store/src/program.rs): a file comes in, a look, and all that the second copy is asked too. */
const [BEGIN, PAGES, LOOK, MIRRORED] = [3, 4, 14, [3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13]];
const NOW = 1_800_000_000_000;

/** `touch`: somebody else does something to the file. It gives whether that makes another file of it. `anew` empties it. */
type Ordered = End & { touch(name: string): Promise<boolean>; anew(): Promise<void>; stop(): void };
function aDisk(): Ordered {
  const made = () => onTheDisk({ fs: { fsyncSync: () => undefined } }); // no order has a power cut in it
  let disk = made(), touched = 0;
  const end = {
    ...disk,
    /** In turn another time alone, and another byte too: the last one of the number that a plugin gives its tables, by which the rows stay as they are. */
    touch: async (name: string) => {
      const at = join(disk.at, name), isAnother = (touched += 1) % 2 === 0;
      if (isAnother) { const file = readFileSync(at); file[63]! ^= 1; writeFileSync(at, file); }
      utimesSync(at, 0, touched);
      return isAnother;
    },
    anew: async () => { disk.stop(); disk = made(); Object.assign(end, disk, { stop: () => disk.stop() }); },
  };
  return end;
}

const ends: Record<string, Ordered | undefined> = {};
beforeAll(() => {
  if (!store) return;
  ends.disk = aDisk();
  if (!hasCargo) return;
  buildReader();
  const reader = inTheReader();
  ends.reader = { ...reader, touch: async (name) => { await reader.touch(name); return true; } };
}, 900_000);
afterAll(() => { for (const end of Object.values(ends)) end?.stop(); });

/** Numbers by chance that are the same for the same seed (mulberry32). */
function chanceOf(seed: number): { below(most: number): number; is(of: number): boolean; one<T>(of: readonly T[]): T } {
  let state = seed;
  const next = (): number => {
    state = (state + 0x6d2b79f5) | 0;
    let mixed = Math.imul(state ^ (state >>> 15), state | 1);
    mixed = (mixed + Math.imul(mixed ^ (mixed >>> 7), mixed | 61)) ^ mixed;
    return ((mixed ^ (mixed >>> 14)) >>> 0) / 2 ** 32;
  };
  const below = (most: number): number => Math.floor(next() * most);
  return { below, is: (of) => next() < of, one: (of) => of[below(of.length)]! };
}

/** A second copy of the program that is asked the very same, but for what became of a hand-over. So it can say at any moment what the whole file is, without the kit's own way of finding what changed. */
class Twin {
  readonly #program: Program;
  readonly #came: Uint8Array[] = [];
  constructor(module: object) { this.#program = new Program(module, () => NOW); }
  asked(what: number, given: Uint8Array): void {
    if (what === PAGES) this.#came.push(given.slice());
    try { this.#program.call(what, given); } catch { /* the kit's own copy says the same */ }
  }
  /** The file as it came, with all parts that are others since then. */
  file(): Uint8Array {
    const came = Buffer.concat(this.#came), look = this.#program.look();
    if (!look) return new Uint8Array(came);
    const file = new Uint8Array(look.size);
    file.set(came.subarray(0, look.size));
    for (const { bytes } of look.pieces) {
      const many = new DataView(bytes.buffer).getUint32(0, true);
      for (let at = 0; at < many; at += 1) file.set(bytes.subarray(4 + many * 4 + at * PART, 4 + many * 4 + (at + 1) * PART), new DataView(bytes.buffer).getUint32(4 + at * 4, true) * PART);
    }
    this.#program.notTaken();
    return file;
  }
}

interface Seen { taken: number; lost: number; refused: number; full: number; over: number; broke: number; pieces: number; closed: number; changes: number }
/** The database at one moment: its rows, and how many changes of them there had been. */
interface Moment { file: Uint8Array; rows: ReadonlySet<number>; made: number }

/** One order. Everything in it follows from the seed. */
async function play(reader: Ordered, seed: number, seen: Seen): Promise<void> {
  const chance = chanceOf(seed), module = moduleOf(store!);
  await reader.anew();
  let db: Database | null = null, breaks = false, isCalm = false, othersHave = false, isAnother = false;
  /** The rows of the open database, each with a number that no other ever had, and how often they changed. */
  let rows: ReadonlySet<number> = new Set(), made = 0, newest = 0;
  const moments = new Map<number, Moment>();
  let looked: Moment | null = null, kept: Moment = { file: new Uint8Array(), rows, made };
  const become = (now: ReadonlySet<number>): void => { if (now.size !== rows.size || [...now].some((id) => !rows.has(id))) { rows = now; made += 1; seen.changes += 1; } };
  const inOrder = (of: ReadonlySet<number>): number[] => [...of].sort((one, other) => one - other);

  // Whatever the kit asks of a copy of the program is asked of its twin right after it
  const { call } = Program.prototype, twins = new WeakMap<Program, Twin>();
  let isOfTwin = false;
  const twin = <Given>(does: () => Given): Given => { isOfTwin = true; try { return does(); } finally { isOfTwin = false; } };
  Program.prototype.call = function (what, given = new Uint8Array()) {
    if (isOfTwin) return call.call(this, what, given);
    if (what === BEGIN) twins.set(this, new Twin(module));
    if (what === LOOK) looked = { file: twin(() => twins.get(this)!.file()), rows, made };
    try {
      return call.call(this, what, given);
    } finally {
      if (MIRRORED.includes(what)) twin(() => twins.get(this)!.asked(what, given));
    }
  };

  function adds(to: ReadonlySet<number>, many = 1, size = chance.one([0, 10, 300, 5000, 5000, 60_000])): ReadonlySet<number> {
    const first = newest + 1;
    newest += many;
    db!.change("with recursive m(x) as (select ? union all select x + 1 from m limit ?) insert into made select x, hex(zeroblob(?)) from m", [first, many, size]);
    return new Set([...to, ...Array.from({ length: many }, (_, at) => first + at)]);
  }
  function removes(from: ReadonlySet<number>): ReadonlySet<number> {
    const first = chance.below(newest + 1), last = first + chance.below(60);
    db!.change("delete from made where id between ? and ?", [first, last]);
    return new Set([...from].filter((id) => id < first || id > last));
  }
  function whole(): void {
    const fails = chance.is(0.3);
    let within = rows;
    try {
      db!.whole(() => {
        for (let step = chance.below(4); step >= 0; step -= 1) within = chance.is(0.7) ? adds(within) : removes(within);
        if (fails) throw new RangeError("the plugin's own");
      });
      become(within);
    } catch (error) {
      if (!(error instanceof RangeError)) throw error;
    }
  }
  function brakes(): void {
    breaks = true;
    seen.broke += 1;
    try { db!.ask("select 1"); } finally { breaks = false; }
  }
  /** What the plugin does between any two messages. */
  function does(): void {
    if (isCalm) return;
    for (let many = chance.below(3); many > 0 && db; many -= 1) {
      try {
        const what = chance.below(200);
        if (what < 90) become(adds(rows));
        else if (what < 120) become(removes(rows));
        else if (what < 130) become(adds(rows, 300, 2000));
        else if (what < 160) whole();
        else if (what < 170) db.run(chance.one(["create index if not exists by_filling on made (length(filling))", "drop index if exists by_filling", "create temp table if not exists t (x); insert into t values (1)"]));
        else if (what < 190) expect(db.ask<{ id: number }>("select id from made order by id").map(({ id }) => id)).toEqual(inOrder(rows));
        else if (what < 199) void kit.files.files.write("notes.txt", "x".repeat(chance.below(2000))).catch(() => undefined); // it goes by the same way, and there may be no room
        else brakes();
      } catch (error) {
        const { kind } = error as DatabaseError;
        if (kind === "full") seen.full += 1;
        else if (kind === "over") db = null;
        else throw error;
      }
    }
  }
  /** Other files of the plugin's take nearly all of its room, or go again. */
  async function fill(bytes: number): Promise<void> {
    othersHave = bytes > 0;
    for (let at = 0; at < 5; at += 1) await reader.write(`filling-${at}.txt`, new Uint8Array(Math.max(0, Math.min(1_000_000, bytes - at * 1_000_000))));
  }
  async function othersDo(): Promise<void> {
    if (isCalm) return;
    if (chance.is(0.06)) await fill(othersHave ? 0 : MOST - chance.one([200_000, 1_000_000, 2_000_000]));
    if (kept.file.length > 0 && chance.is(0.01)) {
      isAnother = await reader.touch(DB) || isAnother;
    }
  }

  const kit = kitAt(reader, {
    now: () => { if (breaks) throw new Error("it breaks"); return NOW; },
    async change(piece, hands) {
      if (piece.before === 0) moments.set(piece.number, looked!);
      seen.pieces += 1;
      does();
      await othersDo();
      const what = isCalm ? 20 : chance.below(20);
      if (what === 0) { seen.refused += 1; return { refused: "failed" }; }
      if (what === 1) { seen.lost += 1; throw new Error("it never went"); }
      const came = await hands();
      if (came.version !== undefined) {
        kept = moments.get(piece.number)!;
        seen.taken += 1;
        if (!isAnother && !Buffer.from((await reader.look(DB))!).equals(kept.file)) throw new Error(`after hand-over ${piece.number} LeafPeek's file is not the one of the copy`);
      }
      does();
      if (!isCalm && came.version !== undefined && chance.is(0.1)) { seen.lost += 1; throw new Error("the answer was lost"); }
      return came;
    },
    stands: (name, wants) => { does(); return !isCalm && chance.is(0.1) ? Promise.reject(new Error("no answer")) : reader.place.stands(name, wants); },
  });

  /** False where there is no room even for an empty table. */
  async function opens(): Promise<void> {
    const opened = await kit.databases.databases.open(DB);
    isAnother = false;
    try {
      opened.run("create table if not exists made (id integer primary key, filling text)");
    } catch (error) {
      if ((error as DatabaseError).kind !== "full") throw error;
      return opened.close();
    }
    db = opened;
    rows = new Set(opened.ask<{ id: number }>("select id from made").map(({ id }) => id));
    expect(inOrder(rows), "what LeafPeek took last is there again").toEqual(inOrder(kept.rows));
    kept = { ...kept, made };
  }
  /** Whether it went well. Then LeafPeek has all that there was when it was called. */
  async function promised(gives: Promise<void>): Promise<boolean> {
    const until = made;
    try {
      await gives;
    } catch (error) {
      const { kind } = error as DatabaseError;
      if (!["full", "not saved", "over"].includes(kind)) throw error;
      if (kind === "over") { seen.over += 1; db = null; }
      return false;
    }
    expect(kept.made, "it was promised that LeafPeek has the changes").toBeGreaterThanOrEqual(until);
    return true;
  }
  async function closes(): Promise<void> {
    const closing = promised(db!.close());
    db = null;
    seen.closed += 1;
    await closing;
  }

  try {
    const waiting: Promise<boolean>[] = [];
    for (let step = 0; step < 14; step += 1) {
      if (!db) await opens();
      does();
      await othersDo();
      const what = chance.below(10), mine = db as Database | null;
      if (!mine) continue;
      if (what < 4) kit.timeIsOver();
      else if (what < 6) waiting.push(promised(mine.saved()));
      else if (what < 8) await promised(mine.saved());
      else if (what === 8) { await Promise.all(waiting.splice(0)); if (db) await closes(); }
      if (chance.is(0.5)) await kit.files.done();
    }
    await Promise.all(waiting);
    // At last nothing goes wrong any more, and there is room
    isCalm = true;
    await fill(0);
    const isOpen = db !== null;
    await kit.databases.end();
    if (isOpen && !isAnother) expect([kept.made, inOrder(kept.rows)], `at its end everything went over. The log: ${kit.log.join("\n")}\n`).toEqual([made, inOrder(rows)]);
    db = null;
    const last = await kitAt(reader).databases.databases.open(DB);
    if (kept.file.length > 0) expect(last.ask<{ id: number }>("select id from made order by id").map(({ id }) => id)).toEqual(inOrder(kept.rows));
  } finally {
    Program.prototype.call = call;
  }
}

for (const [where, what, why] of [["reader", "LeafPeek's reader", !store ? NO_STORE : hasCargo ? null : NO_CARGO], ["disk", "the disk", NO_STORE]] as const) test.skipIf(why !== null)(`in any order ${what} has every byte of what it took, and the plugin knows of every change that it did not take${why ? `: ${why}` : ""}`, async () => {
  const seen: Seen = { taken: 0, lost: 0, refused: 0, full: 0, over: 0, broke: 0, pieces: 0, closed: 0, changes: 0 };
  const until = SECONDS ? performance.now() + Number(SECONDS) * 1000 : null, first = SEED ? Number(SEED) : SECONDS ? Date.now() % 1_000_000_000 : 1;
  let played = 0;
  for (; SEED ? played < 1 : until ? performance.now() < until : played < ORDERS; played += 1) {
    try {
      await play(ends[where]!, first + played, seen);
    } catch (error) {
      throw new Error(`with LEAFPEEK_DATABASE_SEED=${first + played}: ${error instanceof Error ? error.stack : String(error)}`, { cause: error });
    }
  }
  if (SECONDS) process.stderr.write(`${played} orders from ${first} on: ${JSON.stringify(seen)}\n`);
  // Each kind of thing has happened, or these orders prove little
  if (!SEED) for (const [what, often] of Object.entries(seen)) expect(often, what).toBeGreaterThan(0);
}, 600_000);
