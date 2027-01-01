// Speaks with SQLite, a small program in WebAssembly (rust/kit-store). What each call means stands in rust/kit-store/src/program.rs, and the form of a question in values.rs there.
import type { DatabaseError, DatabaseProblem } from "./own-database.js";
import { kindOf } from "./words.js";

interface Exports { memory: { buffer: ArrayBuffer }; store(what: number, bytes: number): number }
/** SQLite's program, compiled. */
export type Module = object;
/** These are the browser's and Node's, and are taken before a plugin's names go. */
const { WebAssembly, TextEncoder, TextDecoder, crypto } = globalThis as unknown as {
  WebAssembly: { Module: new (bytes: Uint8Array) => Module; Instance: new (module: Module, asks: object) => { exports: Exports } };
  TextEncoder: new () => { encode(text: string): Uint8Array<ArrayBuffer> };
  TextDecoder: new () => { decode(bytes: Uint8Array): string };
  crypto: { getRandomValues(into: Uint8Array): void };
};
const utf8 = new TextEncoder(), text = new TextDecoder();

export const moduleOf = (bytes: Uint8Array): Module => new WebAssembly.Module(bytes);

/** Bytes of one part of the file, but for the last one, which can be shorter. */
export const PART = 4096;
/** Bytes of a file that go in at once: whole pages, whatever their size. */
const AT_ONCE = 1_048_576;
/** Parts in one piece of a hand-over, which with their numbers has at most 1,000,000 bytes. */
const IN_A_PIECE = 243;

/** The numbers by which the program says why a call failed. */
const KINDS = ["refused", "full", "too long", "too much", "damaged", "over"] as const;
const [BEGIN, PAGES, OPEN, CHECK, ASK, CHANGE, RUN, WHOLE, KEEP, TAKE_BACK, MAY_BECOME, LOOK, BYTES, TAKEN, NOT_TAKEN, SIZE] = [3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18];

/** An error for the plugin: the sentence for its author, and the kind for the plugin itself. */
export const databaseError = (kind: DatabaseProblem, sentence: string, cause?: unknown): DatabaseError => Object.assign(new Error(sentence, cause === undefined ? undefined : { cause }), { kind });
export const isDatabaseError = (error: unknown): error is DatabaseError => error instanceof Error && "kind" in error;

/** Numbers of four bytes, the lowest first, as every computer has them that runs a browser. */
const numbers = (...all: number[]): Uint8Array => new Uint8Array(Uint32Array.from(all).buffer);

function joined(pieces: readonly Uint8Array[]): Uint8Array<ArrayBuffer> {
  const all = new Uint8Array(pieces.reduce((size, one) => size + one.length, 0));
  let at = 0;
  for (const one of pieces) {
    all.set(one, at);
    at += one.length;
  }
  return all;
}

/** A text in UTF-8. Half a letter would become a replacement sign without a word. */
function encoded(what: string, given: string): Uint8Array {
  if (!(given as unknown as { isWellFormed(): boolean }).isWellFormed()) throw databaseError("refused", `${what} holds half a letter: a text was cut in the middle of a sign such as an emoji. \`[...text]\` cuts between whole signs`);
  return utf8.encode(given);
}

/** A statement, which is no more than a text. */
function statement(sql: unknown): Uint8Array {
  if (typeof sql !== "string") throw databaseError("refused", `the statement has to be a text, and not ${kindOf(sql)}`);
  return encoded("the statement", sql);
}

function value(given: unknown, at: number): Uint8Array[] {
  const what = `value ${at + 1}`;
  if (given === null) return [Uint8Array.of(0)];
  if (typeof given === "string") {
    const its = encoded(what, given);
    return [Uint8Array.of(2), numbers(its.length), its];
  }
  if (typeof given === "boolean" || typeof given === "number") {
    const number = Number(given);
    if (!Number.isFinite(number)) throw databaseError("refused", `${what} is ${number}, which a database cannot keep. Give null for "nothing"`);
    if (Number.isInteger(number) && !Number.isSafeInteger(number)) throw databaseError("refused", `${what} is a whole number beyond Number.MAX_SAFE_INTEGER, which JavaScript may have rounded already. Keep it as a text`);
    return [Uint8Array.of(1), new Uint8Array(Float64Array.of(number).buffer)];
  }
  const sort = Object.prototype.toString.call(given);
  if (sort === "[object Date]") throw databaseError("refused", `${what} is a Date. Keep the number that its getTime() gives, or the text of its toISOString()`);
  if (sort === "[object ArrayBuffer]" || ArrayBuffer.isView(given)) throw databaseError("refused", `${what} is bytes, which a plugin's database does not take. Keep them as a text, such as one of hexadecimal digits, or in a file of leafpeek.files`);
  throw databaseError("refused", `${what} is ${kindOf(given)}. A database takes texts, numbers, true, false and null${given === undefined ? '. Give null for "nothing"' : ""}`);
}

function question(sql: unknown, values: unknown): Uint8Array {
  const words = statement(sql);
  if (!Array.isArray(values)) throw databaseError("refused", `the values have to be a list, one for each \`?\`, and not ${kindOf(values)}`);
  return joined([numbers(words.length), words, numbers(values.length), ...Array.from(values, value).flat()]); // Array.from also shows a place of the list in which nothing stands
}

/** What LeafPeek does not have yet, as it was at one moment. */
export interface Look {
  /** Bytes of the whole file. */
  size: number;
  /** How many parts in all. */
  parts: number;
  /** Each is how many parts, their numbers, and then their bytes, as the reader takes them (rust/web/src/shut_in/own_files/database.rs). */
  pieces: { parts: number; bytes: Uint8Array<ArrayBuffer> }[];
}

/** One copy of the program, with one database. Every error of it is a `DatabaseError`, whose sentence does not say yet what was called. */
export class Program {
  /** Gone once the copy broke or was let go: nothing can call it again. */
  #exports: Exports | undefined;
  #busy = false;

  /** @param now milliseconds since 1970, for SQL and for how long a statement may take */
  constructor(module: Module, now: () => number) {
    const buffer = (): ArrayBuffer => this.#exports!.memory.buffer;
    const env = {
      sqlite_wasm_now_ms(to: number): number {
        new DataView(buffer()).setBigInt64(to, BigInt(Math.round(now())), true);
        return 0;
      },
      sqlite_wasm_sleep(): void {},
      sqlite_wasm_random(to: number, length: number): number {
        for (let at = 0; at < length; at += 65_536) crypto.getRandomValues(new Uint8Array(buffer(), to + at, Math.min(65_536, length - at)));
        return 0;
      },
      sqlite_wasm_tz_offset(_moment: bigint, to: number): number {
        new DataView(buffer()).setInt32(to, 0, true);
        return 0;
      },
    };
    this.#exports = new WebAssembly.Instance(module, { env }).exports;
  }

  /** Whatever breaks in the middle of a call, the program's memory may be half written. So this copy is let go, and its memory with it. */
  #store(what: number, bytes = 0): number {
    try {
      return this.#exports!.store(what, bytes) >>> 0;
    } catch (error) {
      this.#exports = undefined;
      throw databaseError("over", "SQLite's program broke, and nothing more can be asked of it", error);
    }
  }

  /** Lets the copy go, and with it its memory, which can have some 400 MB. Whoever still has this object keeps none of it. */
  letGo(): void {
    this.#exports = undefined;
  }

  /** One call, with what stands in the room. The answer holds until the next one. */
  call(what: number, given: Uint8Array = new Uint8Array()): Uint8Array {
    if (!this.#exports) throw databaseError("over", "SQLite's program is gone: it broke, or its database was closed");
    // SQLite asks for the time in the middle of a call, and the clock could be somebody's own function
    if (this.#busy) throw databaseError("refused", "a clock cannot ask the database");
    this.#busy = true;
    try {
      const room = this.#store(0, given.length);
      if (room === 0) throw databaseError("too much", "there is not enough memory for the question");
      new Uint8Array(this.#exports.memory.buffer, room, given.length).set(given);
      const ended = this.#store(what), at = this.#store(1), length = this.#store(2);
      const answer = new Uint8Array(this.#exports.memory.buffer, at, length);
      if (ended !== 0) throw databaseError(KINDS[ended - 1] ?? "refused", text.decode(answer).replace(/\.$/, "") || "there is not enough memory for this");
      return answer;
    } finally {
      this.#busy = false;
    }
  }

  /** Takes in a whole file, or none for a new database, and has SQLite look through all of it. */
  open(file: Uint8Array, most: number): void {
    this.call(BEGIN, numbers(file.length, Math.min(most, 2 ** 32 - 1)));
    for (let at = 0; at < file.length; at += AT_ONCE) this.call(PAGES, file.subarray(at, at + AT_ONCE));
    this.call(OPEN);
    this.call(CHECK);
  }

  ask(sql: unknown, values: unknown): { columns: string[]; values: (string | number | null)[] } {
    return JSON.parse(text.decode(this.call(ASK, question(sql, values))));
  }

  change(sql: unknown, values: unknown): { changed: number; last: number | null } {
    return JSON.parse(text.decode(this.call(CHANGE, question(sql, values))));
  }

  run(sql: unknown): void { this.call(RUN, statement(sql)); }
  begin(): void { this.call(WHOLE); }
  keep(): void { this.call(KEEP); }
  takeBack(): void { this.call(TAKE_BACK); }
  mayBecome(most: number): void { this.call(MAY_BECOME, numbers(Math.min(most, 2 ** 32 - 1))); }

  /** Bytes of the file now. */
  get size(): number {
    return new Uint32Array(this.call(SIZE).slice().buffer)[0]!;
  }

  /** What LeafPeek does not have, with a copy of its bytes, or null for nothing. Nothing else runs between the look and the copy. Afterwards `taken` or `notTaken` has to come. */
  look(): Look | null {
    try {
      const [size, parts, ...changed] = new Uint32Array(this.call(LOOK).slice().buffer) as unknown as [number, number, ...number[]];
      const pieces: Look["pieces"] = [];
      for (let from = 0; from < parts; from += IN_A_PIECE) {
        const its = changed.slice(from, from + IN_A_PIECE);
        pieces.push({ parts: its.length, bytes: joined([numbers(its.length, ...its), this.call(BYTES, numbers(from, its.length))]) });
      }
      return parts === 0 ? null : { size, parts, pieces };
    } catch (error) {
      if (this.#exports) this.notTaken(); // also where JavaScript itself had no memory for the copy
      throw error;
    }
  }

  taken(): void { this.call(TAKEN); }
  notTaken(): void { this.call(NOT_TAKEN); }
}
