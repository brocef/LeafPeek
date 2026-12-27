// Calls the reader written in Rust from a worker, or from any other script. What each function of the program does is in rust/web/src/exports.rs.

/** How the bytes of a picture follow each other: blue, green, red; or red, green, blue and opacity, as a canvas gives them. */
export const BGR = 3;
export const RGBA = 4;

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
    this.#exports = new WebAssembly.Instance(this.#program, { worker: { now: () => performance.now() } }).exports;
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
