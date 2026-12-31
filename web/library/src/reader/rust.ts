// LeafPeek in Rust, for the reader's worker: loads leafpeek.wasm from the folder that the worker lies in. What each function of the program does is in
// rust/web/src/page_exports.rs.
import { Broke } from "./broke.js";
import type { Folder, Found } from "./keeping.js";
import type { Loading } from "./messages.js";
import { LONGEST } from "./plugins/allowed.js";
import type { Called, Program } from "./work.js";

/** What the program offers. An address or a length comes as a signed number, so one above 2 GB would be below zero without `>>> 0`. */
interface Offered {
  memory: WebAssembly.Memory;
  page_room(bytes: number): number;
  page_answer(): number;
  page_went_well(): number;
  page_call(): number;
  page_heard(channel: number): number;
  page_file_heard(channel: number, length: number): number;
  page_picture(width: number, height: number): number;
  page_picture_room(bytes: number): number;
  page_picture_copied(width: number, height: number): number;
  page_picture_as_it_is(): number;
  page_off_the_last(): number;
  page_forget_room(): void;
  page_last_picture(): number;
  page_format(): number;
  page_files(): number;
  page_changed(version: number): number;
  page_piece(at: number): number;
  page_take(length: number, size: number, at: number): number;
  page_let_go(): void;
  page_clear(): number;
  page_free_spare(): void;
  /** Where its stack stands. */
  __stack_pointer: WebAssembly.Global<"i32">;
}

const CONSOLE = ["log", "warn", "error"] as const;

/** LeafPeek's folder with the numbers of its changes. Each change has a higher one than those before it. */
export interface Files {
  /** The number of the last change. What is saved with these files has every change up to it. */
  version: number;
  /** Each with the number of its own last change. */
  files: (Found & { version: number })[];
}

/** What has changed of a file since a number of the folder. */
export interface Changed {
  /** The file is new at its path since then, and `parts` names each part that it has. */
  all: boolean;
  /** Counted from 0. Each has 4,096 bytes but the last. */
  parts: number[];
}

/** The most that goes into the program at once: its room for it stays as large. It is 15 of the program's own pieces of 64 KB, and so below 1 MB together with the path. */
const AT_ONCE = 15 * 65_536;

/** Bytes of a file that a plugin writes. LeafPeek refuses more, so they are not even copied. */
const LARGEST = 1_000_000;

/** The files in pieces, beside the whole ones that `Keeping` still asks for. */
export interface InPieces extends Folder {
  /** Which program has the files now. The numbers of the changes begin again with each. */
  readonly program: number;
  state(): Files;
  /** For a number that this program has not reached, every part. */
  changed(path: string, since: number): Changed;
  /** A copy of what the file holds from `at` to the end of its piece of 64 KB; nothing at its end. */
  piece(path: string, at: number): Uint8Array;
  /** Takes in a file of this size in order, at most 1 MB at once. It takes its place with its last piece, and an old one stays until then. An empty file has one piece without bytes. */
  take(path: string, size: number, at: number, bytes: Uint8Array): void;
  /** Gives back what came of a file that will not be finished. */
  letGo(): void;
  /** Empties the folder. */
  clear(): void;
}

/** Throws unless each is a whole number from 0 to `most`. The program would silently make another number of it: WebAssembly cuts a size or a place to 32 bits. */
function whole(most: number, ...numbers: number[]): void {
  for (const number of numbers) if (!Number.isSafeInteger(number) || number < 0 || number > most) throw new RangeError(`${number} is no whole number from 0 to ${most}`);
}
const MOST = 2 ** 32 - 1;

/** One program that runs, with a memory of its own. */
export class Running {
  private readonly offered: Offered;
  /** Why the program broke, and then nothing more is asked of the reader: what stands in its memory may be half done. Its files are whole, and can still be read. */
  private broken: Broke | null = null;
  private place = "";
  private readonly stack: number;

  constructor(module: WebAssembly.Module) {
    this.offered = new WebAssembly.Instance(module, {
      worker: {
        now: () => performance.now(),
        date: () => Date.now(),
        ahead: (moment: number) => -new Date(moment).getTimezoneOffset(),
        say: (how: number, at: number, bytes: number) => console[CONSOLE[how] ?? "error"](this.text(at, bytes)),
        broke: (at: number, bytes: number) => void (this.place ||= this.text(at, bytes)),
      },
      env: forSqlite(() => this.offered.memory.buffer),
    }).exports as unknown as Offered;
    this.stack = this.offered.__stack_pointer.value;
  }

  get format(): number {
    return this.offered.page_format();
  }

  /** Calls a method of `BrowserReader`. */
  call(name: string, ...given: unknown[]): string {
    return this.asked(utf8(JSON.stringify([name, ...given])), () => this.offered.page_call());
  }

  /** What a plugin that runs shut in said. A text can have as many letters as LeafPeek reads bytes, and three times as many bytes. What is more is not even made: LeafPeek refuses a text that is longer. */
  heard(channel: number, text: string): string {
    if (this.broken) throw this.broken;
    return decoded(this.answer(this.unlessItBreaks(() => {
      const most = Math.min(3 * text.length, LONGEST + 4); // four more, so that one that is cut before a letter is still too long
      const { written } = new TextEncoder().encodeInto(text, this.at(this.offered.page_room(most), most));
      this.offered.page_room(written); // the room stays where it is when it needs less
      return this.offered.page_heard(channel);
    })));
  }

  /** What such a plugin wants of its files, and the bytes that it hands over for it. */
  fileHeard(channel: number, text: string, bytes: ArrayBuffer | null): string {
    const wanted = utf8(text), given = bytes && bytes.byteLength <= LARGEST ? new Uint8Array(bytes) : new Uint8Array();
    return this.asked([wanted, given], () => this.offered.page_file_heard(channel, wanted.length));
  }

  picture(pixels: Uint8ClampedArray, width: number, height: number): string {
    return this.asked(pixels, () => this.offered.page_picture(width, height));
  }

  /** Room for a picture that the browser copies. Other calls do not touch it, but one that lets the memory grow makes this view of it empty. */
  room(bytes: number): Uint8Array {
    if (this.broken) throw this.broken;
    return this.at(this.unlessItBreaks(() => this.offered.page_picture_room(bytes)), bytes);
  }

  copied(width: number, height: number): string {
    return this.asked(null, () => this.offered.page_picture_copied(width, height));
  }

  /** Text goes into the other room, so the picture stays where it is. */
  asItIs(how: string): string {
    return this.asked(utf8(how), () => this.offered.page_picture_as_it_is());
  }

  offTheLast(how: string): string {
    return this.asked(utf8(how), () => this.offered.page_off_the_last());
  }

  /** A program that broke keeps it: nothing may be asked of that one. */
  forgetRoom(): void {
    if (!this.broken) this.unlessItBreaks(() => (this.offered.page_forget_room(), 0));
  }

  /** Red, green, blue and alpha of the picture that was read last. */
  lastPicture(): Uint8ClampedArray<ArrayBuffer> {
    if (this.broken) throw this.broken;
    return new Uint8ClampedArray(this.answer(this.unlessItBreaks(() => this.offered.page_last_picture())));
  }

  /** LeafPeek's files. They can also be had after the program broke. */
  state(): Files {
    return JSON.parse(decoded(this.answer(this.unlessItBreaks(() => this.offered.page_files()))));
  }

  changed(path: string, since: number): Changed {
    whole(Number.MAX_SAFE_INTEGER, since);
    return JSON.parse(decoded(this.answer(this.given([utf8(path)], () => this.offered.page_changed(since)))));
  }

  /** Where it stands in the program. It holds until the next call. */
  piece(path: string, at: number): Uint8Array {
    whole(MOST, at);
    return this.answer(this.given([utf8(path)], () => this.offered.page_piece(at)));
  }

  take(path: string, size: number, at: number, bytes: Uint8Array): void {
    whole(MOST, size, at);
    const name = utf8(path);
    this.answer(this.given([name, bytes], () => this.offered.page_take(name.length, size, at)));
  }

  letGo(): void {
    this.unlessItBreaks(() => (this.offered.page_let_go(), 0));
  }

  clear(): void {
    this.answer(this.unlessItBreaks(() => this.offered.page_clear()));
  }

  /** Each piece of a file in its turn, and one without bytes for an empty file. What `take` gets of them holds until the next call. */
  eachPiece(path: string, take: (at: number, bytes: Uint8Array) => void): void {
    for (let at = 0; ;) {
      const bytes = this.piece(path, at), length = bytes.length; // the next call can make this view empty
      if (length > 0 || at === 0) take(at, bytes);
      if (length === 0) return;
      at += length;
    }
  }

  /** The memory can grow with each call, and its buffer is another one then. So it is asked for anew each time. */
  private at(address: number, bytes: number): Uint8Array {
    return new Uint8Array(this.offered.memory.buffer, address >>> 0, bytes >>> 0);
  }

  private text(address: number, bytes: number): string {
    return decoded(this.at(address, bytes));
  }

  /** Puts something into the program's room and makes a call. */
  private given(parts: (Uint8Array | Uint8ClampedArray)[], call: () => number): number {
    return this.unlessItBreaks(() => {
      const bytes = parts.reduce((all, { length }) => all + length, 0), room = this.at(this.offered.page_room(bytes), bytes);
      let at = 0;
      for (const part of parts) {
        room.set(part, at);
        at += part.length;
      }
      return call();
    });
  }

  /** What the program answered, where it stands. It holds until the next call. */
  private answer(length: number): Uint8Array {
    const answer = this.at(this.offered.page_answer(), length);
    if (!this.offered.page_went_well()) throw new Error(decoded(answer));
    return answer;
  }

  /** Asks the reader. After a fault the reason stays the first one, and nothing is asked. */
  private asked(given: Uint8Array | Uint8ClampedArray | Uint8Array[] | null, call: () => number): string {
    if (this.broken) throw this.broken;
    return decoded(this.answer(given ? this.given(Array.isArray(given) ? given : [given], call) : this.unlessItBreaks(call)));
  }

  /** Every call that can break goes through this, also those for the files. */
  private unlessItBreaks(call: () => number): number {
    try {
      return call();
    } catch (error) {
      this.offered.__stack_pointer.value = this.stack; // the call left it where it was, which can be the very end of the stack
      if (!this.broken) {
        this.broken = new Broke(this.place, (error as Error).message);
        this.offered.page_free_spare();
      }
      throw this.broken;
    }
  }
}

const utf8 = (text: string): Uint8Array => new TextEncoder().encode(text);
const decoded = (bytes: Uint8Array): string => new TextDecoder().decode(bytes);

/** The four things that SQLite, which is written in C, asks of its surroundings: the names and the numbers are those of Rust's package `sqlite-wasm-rs`. The answer goes to an address in the
 * program's memory. rust/web/reader.js, which is only for the comparisons, has the same four. */
function forSqlite(memory: () => ArrayBuffer): Record<string, (...given: never[]) => unknown> {
  return {
    /** Milliseconds since 1970. */
    sqlite_wasm_now_ms(to: number) {
      new DataView(memory()).setBigInt64(to >>> 0, BigInt(Date.now()), true);
      return 0;
    },
    /** SQLite waits for a lock of another program. Here the database is in this program's own memory, so nobody else holds one. */
    sqlite_wasm_sleep() {},
    sqlite_wasm_random(to: number, length: number) {
      const most = 65_536, bytes = new Uint8Array(memory(), to >>> 0, length >>> 0); // the browser gives so many in one call
      for (let from = 0; from < bytes.length; from += most) crypto.getRandomValues(bytes.subarray(from, from + most));
      return 0;
    },
    /** Seconds that the clock here is ahead of UTC, at a moment in seconds since 1970. */
    sqlite_wasm_tz_offset(moment: bigint, to: number) {
      new DataView(memory()).setInt32(to >>> 0, -new Date(Number(moment) * 1000).getTimezoneOffset() * 60, true);
      return 0;
    },
  };
}

/** @param plugins the files of the plugins that are not in the program. They run shut in
 * @param ours the numbers of those among them that come with LeafPeek. All others count as strangers' */
export async function rust(loading: (part: Loading) => void, plugins: readonly string[] = [], ours: readonly number[] = []): Promise<Program> {
  loading("leafpeek");
  const here = new URL(".", location.href).href;
  const answer = await fetch(`${here}leafpeek.wasm`);
  if (!answer.ok) throw new Error(`leafpeek.wasm could not be loaded (${answer.status}).`);
  return programOf(await WebAssembly.compileStreaming(answer), plugins, ours);
}

/** A whole file, for as long as `Keeping` asks for whole ones: its pieces joined, and cut. */
function readWhole(running: Running, path: string): Uint8Array {
  const pieces: Uint8Array[] = [];
  let size = 0;
  running.eachPiece(path, (at, bytes) => {
    pieces.push(bytes.slice());
    size = at + bytes.length;
  });
  const whole = new Uint8Array(size);
  let at = 0;
  for (const piece of pieces) {
    whole.set(piece, at);
    at += piece.length;
  }
  return whole;
}
function writeWhole(running: Running, path: string, bytes: Uint8Array): void {
  let at = 0;
  do {
    running.take(path, bytes.length, at, bytes.subarray(at, at + AT_ONCE));
    at += AT_ONCE;
  } while (at < bytes.length);
}

export function programOf(module: WebAssembly.Module, plugins: readonly string[] = [], ours: readonly number[] = []): Program & { folder: InPieces } {
  let running = new Running(module), program = 1;
  return {
    format: running.format,
    folder: {
      get program() { return program; },
      walk: () => running.state().files,
      read: (path) => readWhole(running, path),
      write: (path, bytes) => writeWhole(running, path, bytes),
      state: () => running.state(),
      changed: (path, since) => running.changed(path, since),
      piece: (path, at) => running.piece(path, at).slice(),
      take: (path, size, at, bytes) => running.take(path, size, at, bytes),
      letGo: () => running.letGo(),
      clear: () => running.clear(),
    },
    plugins,
    make: (checking, anew = false) => made(running, checking, plugins, ours, anew),
    anew() {
      const next = new Running(module);
      for (const { path, size } of running.state().files) running.eachPiece(path, (at, bytes) => next.take(path, size, at, bytes)); // no file stands here whole
      running = next; // only once it has all of them
      program += 1;
    },
  };
}

function made(running: Running, checking: boolean, plugins: readonly string[], ours: readonly number[], anew: boolean): Called {
  running.call("start", "a web page", checking, ...(plugins.length > 0 ? [plugins, ours, anew] : []));
  return {
    shared_from: (browser, surface) => void running.call("shared_from", browser, surface ?? null),
    picture: (pixels, width, height) => running.picture(pixels, width, height),
    room: (bytes) => running.room(bytes),
    copied: (width, height) => running.copied(width, height),
    as_it_is: (how) => running.asItIs(how),
    off_the_last: (how) => running.offTheLast(how),
    forget_room: () => running.forgetRoom(),
    last_picture: () => running.lastPicture(),
    again: () => running.call("again"),
    step: () => running.call("step"),
    handle: () => running.call("handle"),
    share_over: () => void running.call("share_over"),
    showable: () => running.call("showable"),
    begin: () => running.call("begin"),
    send: (message) => running.call("send", message),
    hand: (plugin, data) => running.call("hand", plugin, data) === "true",
    view: () => running.call("view"),
    heard: (channel, text) => running.heard(channel, text),
    file_heard: (channel, text, bytes) => running.fileHeard(channel, text, bytes),
    file(path, size) {
      const whole = new Uint8Array(size);
      running.eachPiece(path, (at, bytes) => whole.set(bytes, at));
      return whole.buffer;
    },
    goodbye: () => running.call("goodbye"),
    guard_answered: (channel) => void running.call("guard_answered", channel),
    plugin_gone: (channel, how, why, log, seconds) => running.call("plugin_gone", channel, how, why, log, seconds),
    close: () => void running.call("close"),
  };
}
