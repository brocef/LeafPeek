// `leafpeek.database`: what a plugin calls. SQLite runs in the plugin's own worker, so answers come at once (database-program.ts). What changed is handed over in the background (database-saving.ts).
import { opened, lookForJournals } from "./database-opening.js";
import type { DatabasePlace, Lies } from "./database-place.js";
import { databaseError, isDatabaseError } from "./database-error.js";
import { type Module, type Program, moduleOf } from "./database-program.js";
import { NO_ROOM_LEFT, Saving } from "./database-saving.js";
import { own } from "./fields.js";
import { sentenceOn, wrongName } from "./files.js";
import type { Databases, ForDatabases } from "./no-databases.js";
import type { Database, DatabaseError, DatabaseProblem, NoPromise, PluginDatabases } from "./own-database.js";
import type { FileError } from "./own-files.js";

/** Bytes that SQLite's program has beyond the size of the file, after which a new start of the plugin is worth it. */
const TOO_MUCH = 100_000_000;
/** Milliseconds without a change before LeafPeek is asked for that. A plugin that changes its tables in steps would else be ended between two of them, and what it then has to hand over at the goodbye can be more than LeafPeek takes. */
const QUIET = 5000;
/** After these SQLite may have taken back a whole by itself. */
const TAKES_BACK: readonly DatabaseProblem[] = ["full", "too long", "too much"];
const isPromise = (given: unknown): given is PromiseLike<unknown> => typeof (given as { then?: unknown } | null | undefined)?.then === "function";

/** What the author is told to do, behind what SQLite says or in its place.
 * @param from what was called */
function inWords({ kind, message }: DatabaseError, name: string, { most, isFull }: Saving, from: string, isWithin: boolean): string {
  const [back, less] = [isWithin ? " The whole was taken back." : from === "ask" ? "" : " Nothing of it was kept.", from === "ask" ? "Ask for less at once" : "Change fewer rows at once"];
  switch (kind) {
    case "full": return isFull ? `${NO_ROOM_LEFT(name)}. close() and a new open() go back to what LeafPeek has, without those changes, and there rows can be deleted` : `there is no room for this: ${name} may have ${most.toLocaleString("en-US")} bytes now.${back} Delete rows that are no longer needed: the room that this frees is used again`;
    case "too long": return `the statement took longer than 5 seconds, and was ended.${back} ${less}, or make an index for it`;
    case "too much": {
      // Where the program knows the limit it also says what helps, as a second sentence (rust/kit-store/src/answers.rs, trouble.rs)
      const [what, helps = less] = message.split(/\. (?=[A-Z])/);
      return `${what}.${back} ${helps}`;
    }
    case "over": return `${message}. What LeafPeek had taken before is kept. leafpeek.database.open opens it again`;
    default: return message;
  }
}

/** The one database that is open, or is being opened. */
interface Current {
  name: string;
  /** Closes it as its `close` does. Before it is open there is nothing to close. */
  close?: () => Promise<void>;
  opening?: Promise<unknown>;
}

export interface OfDatabases extends ForDatabases {
  /** Without it the plugin has no folder for its files, and so no databases. */
  place: DatabasePlace | undefined;
}

/** All databases of one run of a plugin. */
export class DatabasesOfPlugin implements Databases {
  readonly #of: OfDatabases;
  #module: Module | undefined;
  #current: Current | null = null;
  #ended = false;
  /** Of the whole run, also over several databases: by it LeafPeek can say which hand-over was the last. */
  #number = 0;
  /** Databases that were closed with changes for which there was no room. */
  readonly #gaveUp = new Set<string>();

  constructor(of: OfDatabases) {
    this.#of = of;
  }

  readonly databases: PluginDatabases = own<PluginDatabases>("leafpeek.database", { open: (name) => this.#open(name) });

  /** Whether the kit has this file open, or is about to. */
  isOpen(name: string): boolean {
    return this.#current?.name === name;
  }

  /** The plugin ends: hands over what is left. What fails then stands in the log. */
  async end(): Promise<void> {
    this.#ended = true;
    await this.#current?.opening?.catch(() => undefined);
    await this.#current?.close?.().catch(() => undefined);
  }

  async #open(name: string): Promise<Database> {
    const { place } = this.#of;
    const refuses = (why: string): DatabaseError => databaseError("refused", `leafpeek.database.open: ${why}`);
    if (!place) throw refuses("the plugin has no place for files here, and so none for a database");
    const wrong = wrongName(name);
    if (wrong) throw refuses(sentenceOn(wrong));
    if (!name.endsWith(".sqlite3")) throw refuses('the name of a database ends in ".sqlite3", as in "scans.sqlite3"');
    if (this.#ended) throw refuses("the plugin ends, and nothing is opened any more");
    if (this.#current) throw refuses(`${this.#current.name} is open, and a plugin has one open at a time. Wait for its close() first`);
    const current: Current = this.#current = { name };
    const opening = this.#opens(current, place);
    current.opening = opening;
    try {
      return await opening;
    } catch (error) {
      if (this.#current === current) this.#current = null;
      if (isDatabaseError(error)) throw databaseError(error.kind, `leafpeek.database.open: ${error.message}`, error.cause);
      throw databaseError("refused", `leafpeek.database.open: LeafPeek could not read ${name}. It was not opened, and stays as it is`, error);
    }
  }

  async #opens(current: Current, place: DatabasePlace): Promise<Database> {
    const { name } = current, { files: { files, inTurn }, now } = this.#of;
    if (this.#gaveUp.has(name)) await this.#tellsGaveUp(name, place);
    lookForJournals(name, await files.list());
    const lies = await inTurn(() => place.read(name));
    this.#module ??= moduleOf(await place.program());
    return this.#database(current, place, lies, opened(this.#module, lies, now));
  }

  /** Only the player's notice hangs on it, and not the database. Where it fails, the next `open` tells it. */
  async #tellsGaveUp(name: string, place: DatabasePlace): Promise<void> {
    this.#gaveUp.add(name);
    await this.#of.files.inTurn(() => place.gaveUp(name)).then(() => this.#gaveUp.delete(name), () => undefined);
  }

  #database(current: Current, place: DatabasePlace, { version, mayBecome }: Lies, program: Program): Database {
    const { name } = current, { files: { inTurn }, log } = this.#of;
    /** Why no statement is taken any more. */
    let over: DatabaseError | null = null;
    /** Within `whole`. `back`: why all of it is taken back, whatever the function does then. */
    let whole: { back: DatabaseError | null; changes: boolean; lacks: boolean } | null = null;
    let closing: Promise<void> | undefined;
    const ends = (error: DatabaseError): void => {
      over = error;
      program.letGo(); // the plugin may keep what `open` gave it
      if (this.#current === current) this.#current = null;
    };
    const saving = new Saving({
      name, program, version, mayBecome, next: () => (this.#number += 1), log, over: ends, allKept: () => looksAtMemory(),
      place: { after: (call, milliseconds) => place.after(call, milliseconds), every: place.every?.bind(place), change: (piece) => inTurn(() => place.change(piece)), stands: (its, wants) => inTurn(() => place.stands(its, wants)) },
    });

    /** Whether LeafPeek was told that the plugin has too much memory, since the last change: each hand-over takes that back. "never": it has started it anew before, and does so once. */
    let told: "no" | "yes" | "never" = "no";
    /** Whether it is waited for that the plugin changes nothing for a while. */
    let waits = false;
    /** Whether the plugin has too much memory, and LeafPeek has everything. Nothing hangs on it but a new start, so a failure of the program's here is no answer to anybody. */
    function hasTooMuch(): boolean {
      try {
        return told === "no" && !over && !whole && program.memory > TOO_MUCH && !saving.hasUnsaved && program.memory - program.size > TOO_MUCH;
      } catch {
        return false;
      }
    }
    /** What a large change or question took stays with SQLite's program for as long as the plugin runs. So LeafPeek is asked to start it anew, once everything is kept and nothing was changed for a while. */
    function looksAtMemory(): void {
      if (waits || !hasTooMuch()) return;
      waits = true;
      const { made } = saving;
      place.after(() => {
        waits = false;
        if (saving.made !== made) return looksAtMemory();
        if (!hasTooMuch()) return;
        told = "yes";
        // Something else may have its turn first, and the plugin change something meanwhile. Then it is waited for anew
        inTurn(async () => over !== null || saving.made !== made || place.startAnew(name)).then((will) => { if (!will) told = "never"; }, () => { if (told === "yes") told = "no"; });
      }, QUIET);
    }

    /** An error anew each time, so that its trace leads to the call that failed. */
    const fails = (from: string, { kind, message, cause }: DatabaseError): DatabaseError => databaseError(kind, `database.${from}: ${message}`, cause);

    /** Calls the program for the plugin. */
    function does<Given>(from: string, call: () => Given): Given {
      if (over) throw fails(from, over);
      if (whole?.back) throw fails(from, databaseError("refused", `the whole was taken back already, after an error of the kind "${whole.back.kind}". Nothing more can be done within it`));
      try {
        return call();
      } catch (error) {
        if (!isDatabaseError(error)) throw error;
        const said = databaseError(error.kind, inWords(error, name, saving, from, whole !== null), error.cause);
        if (said.kind === "over") {
          log(`leafpeek.database: ${name}: ${said.message}${saving.hasUnsaved ? ". The changes since then are lost" : ""}`);
          saving.end(said);
          ends(said);
        }
        if (said.kind === "full" && !saving.isFull) {
          if (whole) whole.lacks = true;
          else void saving.lacksRoom();
        }
        if (whole && TAKES_BACK.includes(said.kind)) whole.back = said;
        throw fails(from, said);
      } finally {
        looksAtMemory();
      }
    }

    const changed = (): void => {
      if (told === "yes") told = "no";
      saving.changed();
    };

    /** The same for what changes something. */
    const changes = <Given>(from: string, call: () => Given): Given => does(from, () => {
      if (saving.isFull) throw databaseError("full", "");
      const given = call();
      if (whole) whole.changes = true;
      else changed();
      return given;
    });
    const notWithin = (from: string): void => {
      if (whole) throw fails(from, databaseError("refused", "this cannot be called within `whole`, whose changes are not kept yet. Call it afterwards"));
    };

    function inWhole<Given>(given: (() => Given) & NoPromise<Given>): Given {
      const from = "whole";
      notWithin(from);
      if (typeof given !== "function") throw fails(from, databaseError("refused", "it takes a function: db.whole(() => { … })"));
      const waits = "Wait for what you need before you call `whole`";
      // What such a function does after its first `await` would be kept change by change. So it does not even begin
      if (Object.prototype.toString.call(given) === "[object AsyncFunction]") throw fails(from, databaseError("refused", `the function is async, and a whole waits for nothing. So it did not even begin. ${waits}`));
      does(from, () => program.begin());
      const its: NonNullable<typeof whole> = whole = { back: null, changes: false, lacks: false };
      /** All of it is taken back. Only now it can be told how much room there is without it. */
      const takesBack = (): void => {
        if (over) return;
        does(from, () => program.takeBack());
        if (its.lacks) void saving.lacksRoom();
      };
      let gave: Given;
      try {
        gave = given();
        if (isPromise(gave)) {
          void gave.then(undefined, () => undefined);
          throw fails(from, databaseError("refused", `the function gives a promise, and a whole waits for nothing: it is over already. What it had changed by then was taken back. What it changes after an \`await\` is kept, each change by itself. ${waits}`));
        }
        if (its.back) throw fails(from, its.back);
      } catch (error) {
        whole = null;
        takesBack();
        throw error;
      }
      whole = null;
      if (over) throw fails(from, over);
      try {
        does(from, () => program.keep());
      } catch (error) {
        its.lacks ||= isDatabaseError(error) && error.kind === "full";
        takesBack();
        throw error;
      }
      if (its.changes) changed();
      else looksAtMemory();
      return gave;
    }

    async function close(): Promise<void> {
      const error = over;
      if (error) { // it ended by itself before
        if (saving.hasUnsaved) throw fails("close", error);
        return;
      }
      over = databaseError("over", `${name} was closed. leafpeek.database.open opens it again`);
      try {
        await saving.saved();
      } catch (error) {
        const why = error as DatabaseError;
        if (why.kind !== "over") log(`leafpeek.database: ${name} was closed, and its last changes are lost: ${saving.why}`);
        if (why.kind === "full") await tellsGaveUp();
        throw fails("close", databaseError(why.kind, why.kind === "over" ? why.message : `${name} is closed, and its last changes are lost: ${saving.why}`, why.cause));
      } finally {
        saving.end(over);
        ends(over);
      }
    }
    const tellsGaveUp = (): Promise<void> => this.#tellsGaveUp(name, place);
    const closes = (): Promise<void> => (closing ??= close());
    current.close = closes;

    return own<Database>("the database", {
      ask<Row extends object>(sql: string, values: readonly unknown[] = []): Row[] {
        return does("ask", () => rowsOf(program.ask(sql, values))) as Row[];
      },
      change: (sql, values = []) => changes("change", () => program.change(sql, values)),
      run: (sql) => changes("run", () => program.run(sql)),
      whole: inWhole,
      async saved() {
        notWithin("saved");
        if (over) throw fails("saved", over);
        await saving.saved().catch((error: DatabaseError) => { throw fails("saved", error); });
      },
      async close() {
        notWithin("close");
        await closes();
      },
      get size() { return does("size", () => program.size); },
      get most() { return does("most", () => saving.most); },
    });
  }
}

/** An object for each row. */
function rowsOf({ columns, values }: ReturnType<Program["ask"]>): object[] {
  const rows: object[] = [];
  for (let at = 0; at < values.length;) {
    const row: Record<string, unknown> = {};
    for (const column of columns) {
      // To any object of JavaScript's this name is no field but what stands behind it
      if (column === "__proto__") Object.defineProperty(row, column, { value: values[at++], enumerable: true, configurable: true, writable: true });
      else row[column] = values[at++];
    }
    rows.push(row);
  }
  return rows;
}
