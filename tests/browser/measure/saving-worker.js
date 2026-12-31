// LeafPeek's reader for saving.mjs, with a clock around what it keeps in the browser. Nothing of the reader is changed.
import "./worker.js";
import { writeWhole } from "./whole-files.mjs";

const PART = 4096, now = () => performance.timeOrigin + performance.now(), channel = new BroadcastChannel("saving");
const seen = { lock: null, loaded: null, began: null }; // when the reader got the lock, had LeafPeek's program, and first called LeafPeek
let program = null, walked = 0, database = null, path = "", saves = [], open = null, left = 0, each = 0, looks = [];

const { Instance } = WebAssembly;
WebAssembly.Instance = class {
  constructor(...given) {
    const real = new Instance(...given).exports;
    seen.loaded ??= now();
    program = real;
    this.exports = { ...real,
      page_files() { walked = now(); return real.page_files(); }, // with this a save begins
      page_call() { seen.began ??= now(); return real.page_call(); } };
    for (const name of ["page_picture", "page_picture_copied", "page_picture_as_it_is"]) this.exports[name] = (...of) => { const from = now(), answer = real[name](...of); looks.push(now() - from); return answer; };
  }
};
const { request } = LockManager.prototype;
LockManager.prototype.request = function (name, ...rest) {
  const does = rest.pop();
  return request.call(this, name, ...rest, (lock) => { if (lock) seen.lock ??= now(); return does(lock); });
};

/** What a save writes into one copy: from when, how long the reader stood still for it, and when the browser had written it. */
const writes = new WeakMap(), { transaction } = IDBDatabase.prototype, { put } = IDBObjectStore.prototype, { commit } = IDBTransaction.prototype;
IDBDatabase.prototype.transaction = function (names, mode, how) {
  const from = now(), its = transaction.call(this, names, mode, how);
  if (mode !== "readwrite" || !path) return its;
  const write = { walked, from, still: 0, end: 0, bytes: 0, parts: 0 };
  writes.set(its, write);
  its.addEventListener("complete", () => { write.end = now(); written(write); });
  its.addEventListener("abort", () => channel.postMessage({ failed: `a save was refused: ${its.error}` }));
  return its;
};
IDBObjectStore.prototype.put = function (value, key) {
  const write = writes.get(this.transaction);
  if (write) {
    write.bytes += value instanceof Uint8Array ? value.buffer.byteLength : JSON.stringify([...value.files]).length; // all the memory behind a part is stored with it
    write.parts += Array.isArray(key) && key[0] === path;
  }
  return put.call(this, value, key);
};
IDBTransaction.prototype.commit = function () {
  commit.call(this);
  const write = writes.get(this);
  if (write) write.still = now() - write.from;
};

/** Both copies of a save have the same walk before them. The next change comes only once both are written, so that it holds up no save. */
function written(write) {
  if (write.parts === 0) return; // one of LeafPeek's own small files alone
  if (open === null) return void (open = write);
  const [one, two] = [open, write];
  open = null;
  if (one.walked !== two.walked || one.parts !== each || two.parts !== each) return void channel.postMessage({ failed: `a save put ${one.parts} and ${two.parts} parts in place of ${each}. So many more mean that one copy was written whole, since it was behind` });
  saves.push({ took: two.end - one.walked, still: one.from + one.still - one.walked + two.still, bytes: [one.bytes, two.bytes] });
  left -= 1;
  setTimeout(left > 0 ? change : () => channel.postMessage({ saves, looks }));
}

/** The folder of LeafPeek's program, as far as `writeWhole` needs it. */
const folder = {
  take(name, size, at, bytes) {
    const named = new TextEncoder().encode(name), room = program.page_room(named.length + bytes.length) >>> 0, all = new Uint8Array(program.memory.buffer, room, named.length + bytes.length);
    all.set(named);
    all.set(bytes, named.length);
    program.page_take(named.length, size, at);
    if (!program.page_went_well()) throw new Error(`LeafPeek's folder did not take ${name}`);
  },
};
/** Changes one byte in each of so many parts, all over the file, which is the slowest way: side by side they took about a third less time to save. Then it writes the whole file again, as the Market Analyzer does. The next look of LeafPeek saves it. */
function change() {
  const parts = Math.floor(database.length / PART), apart = Math.floor(parts / each);
  for (let n = 0; n < each; n += 1) database[(n * apart + (left * 7919 + n * 104_729) % apart) * PART + 100 + left] ^= 1;
  writeWhole(folder, path, database);
}

channel.onmessage = async ({ data }) => {
  try {
    if (data.asks === "opening") return void channel.postMessage({ opening: seen });
    database = new Uint8Array(await (await fetch("./database")).arrayBuffer());
    [path, each, left, looks] = [data.path, data.parts, data.saves, []];
    change();
  } catch (error) {
    channel.postMessage({ failed: String(error?.stack ?? error) });
  }
};
