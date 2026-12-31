// Counts what goes to the browser's storage and comes from there, and measures how much of a file is handed over at once, for workers of the tests. Import it before anything makes a program.
/** The most bytes of a file that were handed over at once: into the program, out of it, into the browser's storage with the memory that lies behind it, and in one answer of the browser. */
export const most = { in: 0, out: 0, put: 0, answered: 0 };
const larger = (where, bytes) => { most[where] = Math.max(most[where], bytes); };

/** What was put in each database since this was emptied, but for the list: of each file its parts by their numbers, or "one" for a small one. */
export const puts = new Map();
/** What has been asked of the browser's storage since this was emptied, and how many lists were put and values with more memory behind them than they have bytes. */
export const counted = { asked: [], lists: 0, wider: 0 };
export function countAnew() {
  puts.clear();
  Object.assign(counted, { asked: [], lists: 0, wider: 0 });
}
const { put } = IDBObjectStore.prototype;
IDBObjectStore.prototype.put = function (value, key) {
  if (key === "/list") counted.lists += 1;
  else {
    larger("put", value.buffer.byteLength);
    counted.wider += value.buffer.byteLength > value.length;
    const { db } = this.transaction, there = puts.get(db) ?? {};
    puts.set(db, there);
    if (typeof key === "string") there[key] = "one";
    else (there[key[0]] ??= []).push(key[1]);
  }
  return put.call(this, value, key);
};
for (const name of ["get", "getAll", "getAllKeys", "getKey", "count", "openCursor", "openKeyCursor"]) {
  const own = IDBObjectStore.prototype[name];
  IDBObjectStore.prototype[name] = function (...given) {
    counted.asked.push(name);
    const request = own.apply(this, given);
    request.addEventListener("success", () => larger("answered", [request.result].flat().reduce((all, value) => all + (value instanceof Uint8Array ? value.length : 0), 0)));
    return request;
  };
}

/** What the program offers, which rust.js keeps to itself. */
export let offered;
const { Instance } = WebAssembly;
WebAssembly.Instance = class {
  constructor(...given) {
    const real = new Instance(...given).exports;
    let room = 0; // what was last asked for: a path, and what is given with it
    offered = this.exports = {
      ...real,
      page_room: (bytes) => real.page_room(room = bytes),
      page_take(length, size, at) {
        larger("in", room - length);
        return real.page_take(length, size, at);
      },
      page_piece(at) {
        const bytes = real.page_piece(at);
        larger("out", bytes);
        return bytes;
      },
    };
  }
};
