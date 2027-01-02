// The Market Analyzer's records as they are in play: pictures give visits and looks, `Records` writes them, and the kit hands the database over to a folder that a test holds. The test can refuse a hand-over, change the file as somebody
// else would, let any statement fail, and end the program at any point. Time passes only as the test says.
import type { Database, DatabaseProblem, PluginDatabases } from "@leafpeek/plugin-kit";
import { DatabasesOfPlugin } from "../../web/plugin-kit/src/database.js";
import { databaseError } from "../../web/plugin-kit/src/database-error.js";
import { databasesInMemory } from "../../web/plugin-kit/src/databases-in-memory.js";
import { inMemory } from "../../web/plugin-kit/src/files-in-memory.js";
import { filesIn } from "../../web/plugin-kit/src/files.js";
import { storeInNode } from "../../web/plugin-kit/src/store-in-node.js";
import { Looks } from "../market_analyzer/looks.js";
import { type Row, lookOf } from "../market_analyzer/rows.js";
import { Records } from "../market_analyzer/store.js";
import { knownWorlds } from "../market_analyzer/store/before.js";
import { FILE } from "../market_analyzer/store/opening.js";
import { makeTables } from "../market_analyzer/store/tables.js";
import { Visits } from "../market_analyzer/visits.js";
import { opened } from "./market-database.js";
import { LEAFPEEK } from "./market-leafpeek.js";
import { tablesOf } from "./market-written-asked.js";

export const ME = "Hero A", OTHER = "Seller A", START = 1_790_000_000;
/** Seconds after which a shop that is seen again is another visit. */
export const ANOTHER = 61;

/** One row: its item, and how many there are. */
export type Ware = readonly [name: string, count: number, more?: Partial<Pick<Row, "price" | "perBundle" | "sold" | "id" | "category">>];
/** A shop that is in sight whole. `own`: what the button of the player's own shop says. `seller` is null where it does not read. */
export interface Shown { readonly seller: string | null; readonly rows: readonly Ware[]; readonly own?: "open" | "stocking"; readonly title?: string; readonly world?: string | null }
export const shop = (seller: string | null, rows: readonly Ware[], more: Omit<Shown, "seller" | "rows"> = {}): Shown => ({ seller, rows, ...more });

/** At which call of the database something happens, and what. "end": the program is gone. The others are what the kit says, before the call is done or after it. */
export interface Fault { readonly at: number; readonly what: DatabaseProblem | "end"; readonly isDone?: boolean }

/** Waits until all that goes on by itself is done. Everything here lies in memory, so nothing is left then but what waits for a later time. */
const settled = (): Promise<void> => new Promise((done) => { setImmediate(done); });

/** Where the files lie. They outlast the program. */
export class Folder {
  files = new Map<string, Uint8Array>();
  room = 20_000_000;
  /** What a hand-over is answered with, in place of being taken. */
  refuses: string | null = null;
  /** The names at which a folder lies in a file's place. */
  folders = new Set<string>();
  /** Whether no file can be given another name. */
  failsToMove = false;
  /** Called once a file has another name. */
  onMoved: (() => void) | null = null;
  /** Called at each hand-over, with whether it is taken already. */
  onHandOver: ((isTaken: boolean) => void) | null = null;
  /** How many hand-overs there were. */
  handed = 0;

  /** Somebody else writes the file, with the same in it. */
  touch(): void { const file = this.files.get(FILE); if (file) this.files.set(FILE, file.slice()); }

  /** All tables of the store as it lies there, in the old form. */
  async tables(): Promise<ReturnType<typeof tablesOf>> {
    const { db } = await opened({ file: this.files.get(FILE)! });
    try { return tablesOf(db); } finally { await db.close(); }
  }

  /** Somebody else changes what lies there. */
  async change(sql: string): Promise<void> {
    const { db, bytes } = await opened({ file: this.files.get(FILE)! });
    db.run(sql);
    this.files.set(FILE, await bytes());
    await db.close();
  }

  /** What a question gives of the file, each row as a list. */
  async asked(question: string): Promise<unknown[][]> {
    const { db } = await opened({ file: this.files.get(FILE)! });
    try { return db.ask(question).map((row) => Object.values(row)); } finally { await db.close(); }
  }

  sold(): Promise<unknown[][]> { return this.asked("select i.name, t.pieces from sale t join item i on i.id = t.item order by t.visit, t.n"); }
  visits(): Promise<unknown[][]> { return this.asked("select s.name, v.finished from visit v join seller s on s.id = v.seller order by v.id"); }
}

/** A folder whose store these statements have changed. */
export async function laid(...statements: string[]): Promise<Folder> {
  const folder = new Folder(), { db, bytes } = await opened();
  makeTables(db);
  for (const one of statements) db.run(one);
  folder.files.set(FILE, await bytes());
  await db.close();
  return folder;
}

/** Of one opening. `over`: a test has ended it, and the kit has to let go of it then. */
interface State { over: Error | null; closes: Promise<void> | null }

/** The program, from its start to its end. */
export class Game {
  /** What the plugin says for the player's log, and what the kit says. */
  readonly log: string[] = [];
  readonly kitLog: string[] = [];
  readonly records: Records;
  visits = new Visits(LEAFPEEK);
  looks = new Looks();
  /** How many calls of the database there were. */
  calls = 0;
  fault: Fault | null = null;
  /** Whether no database can be opened. */
  failsToOpen = false;
  /** What every change is answered with, in place of being made. */
  refuses: DatabaseProblem | null = null;
  /** The same for the visit alone that has this title, or this start. */
  refusesTitle: { readonly title: string | number; readonly what: DatabaseProblem } | null = null;
  /** The same for every change whose SQL has this in it. */
  refusesAt: { readonly sql: string; readonly what: DatabaseProblem } | null = null;
  /** What `saved()` and `close()` of a database wait for before they say what came of them. `savedLater`: `saved()` of every one but the first. */
  holds: { readonly saved?: Promise<void>; readonly savedLater?: Promise<void>; readonly close?: Promise<void> } = {};
  /** The calls after a whole is kept: there SQLite can only be over, or the program. */
  readonly afterwards = new Set<number>();
  isGone = false;
  /** How often it was tried to open the store. */
  tries = 0;
  /** How often it was opened. */
  openings = 0;
  #later: { at: number; does: () => void }[] = [];
  /** Seconds by LeafPeek's clock. */
  #time = 100;

  private constructor(readonly folder: Folder, public now: number) {
    const { log } = this, files = filesIn(inMemory(folder.files, folder.folders));
    this.records = new Records({
      database: this.#databases(files), files: { ...files.files, move: async (from, to) => { if (folder.failsToMove) throw new Error("made up: it cannot be moved"); await files.files.move(from, to); folder.onMoved?.(); } }, items: LEAFPEEK.items, log: (line) => { log.push(line); },
      opened: (stocked, unsaved) => { this.openings += 1; this.visits.toldLate(stocked, unsaved); },
    });
  }

  static async start(folder: Folder, now = START, fault: Fault | null = null, { waits = true } = {}): Promise<Game> {
    const game = new Game(folder, now);
    game.fault = fault;
    void game.records.open(now);
    if (waits) await settled(); // until the store is open
    return game;
  }

  /** One kit for all openings, as a plugin has it: it opens nothing while a database is open still. */
  #databases(files: ReturnType<typeof filesIn>): PluginDatabases {
    const { folder } = this;
    let state: State = { over: null, closes: null };
    const after = (does: () => void, milliseconds: number): void => { const its = state; this.#later.push({ at: this.now + milliseconds / 1000, does: () => { if (!its.over && !this.isGone) does(); } }); };
    const place = databasesInMemory(folder.files, { program: storeInNode, after, room: folder.room, folders: folder.folders });
    const kit = new DatabasesOfPlugin({
      files, now: () => this.now * 1000, log: (line) => { this.kitLog.push(line); },
      place: {
        ...place,
        stands: async (name, wants) => ({ ...(await place.stands(name, wants)), ...(folder.refuses === "no room" && { mayBecome: 1 }) }),
        change: async (piece) => {
          if (state.over || this.isGone) return { refused: "failed" };
          folder.handed += 1;
          if (folder.refuses) return { refused: folder.refuses };
          folder.onHandOver?.(false);
          if (this.isGone) return { refused: "failed" };
          const came = await place.change(piece);
          folder.onHandOver?.(true);
          return came;
        },
      },
    });
    return {
      open: async (name) => {
        if (this.isGone) throw new Error("the program is gone");
        this.tries += 1;
        if (this.failsToOpen) throw databaseError("full", "made up: it cannot be opened");
        await state.closes; // the kit has let go of a real one already when it says that it is over
        const its: State = { over: null, closes: null }, db = await kit.databases.open(name);
        state = its;
        return this.#faulty(db, its);
      },
    };
  }

  /** The database, of which one call goes wrong. */
  #faulty(db: Database, state: State): Database {
    const call = <T>(does: () => T): T => {
      if (this.isGone) throw new Error("the program is gone");
      if (state.over) throw state.over;
      this.calls += 1;
      const { fault } = this;
      if (fault?.at !== this.calls) return does();
      this.fault = null;
      const fails = (): never => {
        if (fault.what === "end") { this.isGone = true; throw new Error("the program is gone"); }
        const error = databaseError(fault.what, `made up, at call ${fault.at}`);
        if (fault.what === "over") {
          state.over = error;
          state.closes = (async () => { await null; await db.close().catch(() => undefined); })(); // after a `whole` that it is within. Nothing of it is handed over any more: see `change`
        }
        throw error;
      };
      if (fault.isDone) void Promise.resolve(does()).catch(() => undefined); // what comes of it nobody is told
      return fails();
    };
    const later = async (does: () => Promise<void>, holds?: Promise<void>): Promise<void> => {
      const comes = call(does);
      comes.catch(() => undefined); // it is waited for below
      await holds;
      if (state.over) throw state.over;
      await comes;
      if (state.over) throw state.over;
    };
    return {
      ask: (sql, values) => call(() => db.ask(sql, values)), 
      change: (sql, values) => call(() => { if (this.refuses) throw databaseError(this.refuses, "made up, for every change"); if (this.refusesTitle && values?.includes(this.refusesTitle.title)) throw databaseError(this.refusesTitle.what, "made up, for this visit"); if (this.refusesAt && sql.includes(this.refusesAt.sql)) throw databaseError(this.refusesAt.what, "made up, for this change"); return db.change(sql, values); }), run: (sql) => { call(() => { db.run(sql); }); },
      // Its end is two calls more, just before SQLite keeps all of it and just after
      whole: (does) => {
        const gave = db.whole((() => { const its = (does as () => unknown)(); call(() => undefined); return its; }) as never);
        this.afterwards.add(this.calls + 1);
        call(() => undefined);
        return gave as never;
      },
      saved: () => later(() => db.saved(), this.openings > 1 ? this.holds.savedLater : this.holds.saved), close: () => later(() => db.close(), this.holds.close),
      get size() { return db.size; }, get most() { return db.most; },
    };
  }

  /** One picture with this shop, or with none, after which so many seconds pass. */
  async show(shown: Shown | null, seconds: number): Promise<void> {
    const picture = this.#time, { now, records, visits } = this, context = { server: shown?.world === undefined ? "Scania" : shown.world, channel: 1, map: "Market", character: ME };
    const rows = (shown?.rows ?? []).map(([name, count, more = {}]): Row => ({ name, id: null, category: "Etc", price: 800, perBundle: 1, sold: false, ...more, count }));
    const look = shown && lookOf({
      title: shown.title ?? "Wares", seller: shown.seller, rows: rows.map(({ perBundle, ...row }) => ({ ...row, per_bundle: perBundle })), first_row_visible: true, last_row_visible: true, scroll_position: 0,
      buy_item: !shown.own, own_open: shown.own ? shown.own === "open" : null,
    });
    const { db } = records, known = (seller: string): string[] => { try { return db ? knownWorlds(db, seller) : []; } catch { return []; } };
    const unnamed = this.looks.see(look, context, { now, picture });
    records.take(visits.see(look, context, { now, picture }, known), unnamed, now);
    const { open } = visits;
    if (shown && open) open.checks.see({ rows, whole: true, spots: rows.map((_, row) => ({ page: "top", row })), now, page: "top", pages: 1, number: 0, followed: true, taken: open.taken });
    this.#time += seconds;
    await this.passes(seconds);
  }

  /** Time passes, and what waits for it is done. */
  async passes(seconds: number): Promise<void> {
    await settled();
    this.now += seconds;
    const due = this.#later.filter(({ at }) => at <= this.now);
    this.#later = this.#later.filter(({ at }) => at > this.now);
    for (const { does } of due) does();
    await settled();
  }

  /** Two pictures a second. */
  async look(shown: Shown, times: number): Promise<void> { for (let n = 0; n < times; n += 1) await this.show(shown, 0.5); }

  /** The window is closed, for so long. */
  async close(seconds: number): Promise<void> {
    await this.show(null, seconds);
    await this.show(null, 0.5);
  }

  /** The program ends as it should. */
  async goodbye(): Promise<void> {
    const { open } = this.visits;
    await this.records.close(open ? [[open, true]] : [], this.looks.end(), this.now);
    this.isGone = true;
  }

  /** It is gone without a word. Gives the time. */
  kill(): number {
    this.isGone = true;
    return this.now;
  }
}
