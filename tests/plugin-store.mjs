// Speaks with SQLite for the plugin kit (rust/kit-store) as the kit will: for its test and its measurement in Node. What each call means stands in rust/kit-store/src/program.rs.
export const PART = 4096;
const PIECE = 1_048_576; // bytes of a file that go in at once
const AT_ONCE = 243; // parts that come out at once: what one piece to the reader holds
export const KINDS = ["", "refused", "full", "too long", "too much", "damaged", "over"];

const utf8 = new TextEncoder(), text = new TextDecoder();

/** Numbers of four bytes, the lowest first. */
const numbers = (...all) => new Uint8Array(Uint32Array.from(all).buffer);

function joined(...pieces) {
  const all = new Uint8Array(pieces.reduce((size, one) => size + one.length, 0));
  let at = 0;
  for (const one of pieces) {
    all.set(one, at);
    at += one.length;
  }
  return all;
}

/** A statement and its values, as rust/kit-store/src/values.rs reads them. */
function question(sql, values) {
  const words = utf8.encode(sql), given = values.flatMap((value) => {
    if (value === null) return [Uint8Array.of(0)];
    if (typeof value === "number") return [Uint8Array.of(1), new Uint8Array(Float64Array.of(value).buffer)];
    const its = utf8.encode(value);
    return [Uint8Array.of(2), numbers(its.length), its];
  });
  return joined(numbers(words.length), words, numbers(values.length), ...given);
}

/** @param now the clock, for SQL and for how long a statement may take */
export function startStore(module, now = Date.now) {
  const memory = () => program.memory.buffer;
  const env = {
    sqlite_wasm_now_ms(to) {
      new DataView(memory()).setBigInt64(to, BigInt(now()), true);
      return 0;
    },
    sqlite_wasm_sleep() {},
    sqlite_wasm_random(to, length) {
      for (let at = 0; at < length; at += 65_536) crypto.getRandomValues(new Uint8Array(memory(), to + at, Math.min(65_536, length - at)));
      return 0;
    },
    sqlite_wasm_tz_offset(moment, to) {
      new DataView(memory()).setInt32(to, 0, true);
      return 0;
    },
  };
  const program = new WebAssembly.Instance(module, { env }).exports;
  /** What the program answered. It holds until the next call. */
  const answer = () => new Uint8Array(memory(), program.store(1, 0) >>> 0, program.store(2, 0) >>> 0);
  function call(what, given = new Uint8Array()) {
    const room = program.store(0, given.length) >>> 0;
    if (room === 0) throw Object.assign(new Error("There is no room for the question."), { kind: "too much" });
    new Uint8Array(memory(), room, given.length).set(given);
    const ended = program.store(what, 0);
    if (ended !== 0) throw Object.assign(new Error(text.decode(answer())), { kind: KINDS[ended] });
    return answer();
  }
  const json = (what, sql, values) => JSON.parse(text.decode(call(what, question(sql, values))));
  return {
    /** Bytes of memory that the program has. It never gives any back. */
    get memory() { return memory().byteLength; },
    room: (bytes) => program.store(0, bytes) >>> 0,
    /** The function itself. */
    store: program.store,
    open(file, most) {
      call(3, numbers(file.length, most));
      for (let at = 0; at < file.length; at += PIECE) call(4, file.subarray(at, at + PIECE));
      call(5);
    },
    check: () => void call(6),
    ask: (sql, ...values) => json(7, sql, values).values,
    change: (sql, ...values) => json(8, sql, values),
    run: (sql) => void call(9, utf8.encode(sql)),
    begin: () => void call(10),
    commit: () => void call(11),
    rollBack: () => void call(12),
    mayBecome: (most) => void call(13, numbers(most)),
    /** The size, the numbers of the parts that the reader does not have, and their bytes. */
    look() {
      const [size, count, ...parts] = new Uint32Array(call(14).slice().buffer), bytes = new Uint8Array(Math.min(count * PART, size));
      let filled = 0;
      for (let from = 0; from < count; from += AT_ONCE) {
        const its = call(15, numbers(from, Math.min(AT_ONCE, count - from)));
        bytes.set(its, filled);
        filled += its.length;
      }
      return { size, parts, bytes: bytes.subarray(0, filled) };
    },
    taken: () => void call(16),
    notTaken: () => void call(17),
  };
}

/** The reader's file after a look was taken. */
export function putIn(file, { size, parts, bytes }) {
  if (parts.length === 0) return file;
  const after = new Uint8Array(size);
  after.set(file.subarray(0, size));
  parts.forEach((number, at) => after.set(bytes.subarray(at * PART, (at + 1) * PART), number * PART));
  return after;
}
