// Calls the reader written in Rust from a worker, or from any other script. What each function of the program does is in rust/web/src/exports.rs.

/** How the bytes of a picture follow each other: blue, green, red; or red, green, blue and opacity, as a canvas gives them. */
export const BGR = 3;
export const RGBA = 4;

/**
 * The four things that SQLite, which is written in C, asks of its surroundings: the names and the numbers are those of Rust's package `sqlite-wasm-rs`. The
 * answer goes to an address in the program's memory. A program without SQLite asks for none of them.
 */
function forSqlite(memory) {
  return {
    /** Milliseconds since 1970. */
    sqlite_wasm_now_ms(to) {
      new DataView(memory()).setBigInt64(to >>> 0, BigInt(Date.now()), true);
      return 0;
    },
    /** SQLite waits for a lock of another program. In a page the database is in this program's own memory, so nobody else holds one. */
    sqlite_wasm_sleep() {},
    sqlite_wasm_random(to, length) {
      const most = 65536; // for one call
      const bytes = new Uint8Array(memory(), to >>> 0, length >>> 0);
      for (let from = 0; from < bytes.length; from += most) crypto.getRandomValues(bytes.subarray(from, from + most));
      return 0;
    },
    /** Seconds between UTC and the time here, at a moment in seconds since 1970. */
    sqlite_wasm_tz_offset(moment, to) {
      const minutes = new Date(Number(moment) * 1000).getTimezoneOffset();
      new DataView(memory()).setInt32(to >>> 0, -minutes * 60, true);
      return 0;
    },
  };
}

/** Reads pictures that follow each other. `program` is the WebAssembly.Module; one can serve several readers, each with a memory of its own. */
export class Reader {
  #program;
  #exports;
  #forget = true;

  constructor(program) {
    this.#program = program;
    this.#start();
  }

  /** The functions and the memory of the program, for whoever calls one that `read` does not. */
  get exports() {
    return this.#exports;
  }

  #start() {
    const env = forSqlite(() => this.#exports.memory.buffer);
    this.#exports = new WebAssembly.Instance(this.#program, { worker: { now: () => performance.now() }, env }).exports;
  }

  /** The answer as text: JSON in the form of an answer book, with the time that each step took. */
  read(bytes, height, width, form, { browser, letters, remember = false }) {
    if (letters !== "windows" && letters !== "crossover") throw new Error(`unknown letters: ${letters}`);
    try {
      // The memory can grow with each call, and its buffer is another one then. So it is asked for again each time.
      const { memory, leafpeek_room: room, leafpeek_read: read, leafpeek_answer: answer } = this.#exports;
      // An address comes as a signed number, so one above 2 GB would be below zero.
      const at = room(bytes.length) >>> 0;
      new Uint8Array(memory.buffer, at, bytes.length).set(bytes);
      const how = remember ? (this.#forget ? 2 : 1) : 0;
      const length = read(height, width, form, browser ? 1 : 0, letters === "windows" ? 1 : 0, how) >>> 0;
      if (remember) this.#forget = false;
      return new TextDecoder().decode(new Uint8Array(memory.buffer, answer() >>> 0, length));
    } catch (error) {
      // After a fault inside, what stands in the program's memory may be half done. The next picture gets a new one.
      this.#start();
      this.#forget = true;
      throw error;
    }
  }

  /** The next picture that is read with `remember` begins with an empty memory. */
  forget() {
    this.#forget = true;
  }
}
