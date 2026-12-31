// LeafPeek's reader breaks while another player's shop is open, and once more while a save is under way, with a large file beside its own ones, for tests/browser/large-files.test.mjs. Then a new reader gets what was kept.
import { Pair } from "/lib/reader/pair.js";
import { copiesOf, cut, wholeOf } from "/lib/reader/store.js";
import { holdTheStore } from "/held-store.js";
import { begun, breaks, days, goesOn, PART, set, until } from "/reader-that-breaks.js";

const tell = (address, what) => fetch(address, { method: "POST", body: JSON.stringify(what) });
const LARGE = "plugin-data/a_plugin/large.bin", RECORDS = "plugin-data/market_analyzer/scans.sqlite3", SETTINGS = "settings/plugins/market_analyzer.yaml";
const large = new Uint8Array(new Uint32Array(1_000_000).map((_, n) => Math.imul(n + 1, 2_654_435_761)).buffer).slice(0, -5);

const puts = new BroadcastChannel("puts"), most = {};
let inTheFirst = () => {};
puts.onmessage = ({ data }) => {
  for (const [where, bytes] of Object.entries(data.most)) most[where] = Math.max(most[where] ?? 0, bytes);
  if (data.first) inTheFirst();
};
const base64 = (bytes) => { let text = ""; for (const byte of bytes) text += String.fromCharCode(byte); return btoa(text); };

/** What each copy holds, which must be whole and the same. LeafPeek must have ended. */
async function kept() {
  const copies = await Promise.all(copiesOf(PART).map(async (copy) => {
    const store = await copy.find(), { files } = await store.list(), paths = await store.paths(), its = new Map();
    for (const [path, size] of files) its.set(path, await wholeOf(store, path, size));
    store.close();
    if (paths.length !== files.size || [...its.values()].includes(null)) throw new Error("a copy is not whole");
    return its;
  }));
  const [one, two] = copies.map((its) => [...its].sort(([a], [b]) => (a < b ? -1 : 1))), alike = (a, b) => a.length === b.length && a.every((byte, at) => byte === b[at]);
  const same = one.length === two.length && one.every(([path, bytes], n) => path === two[n][0] && alike(bytes, two[n][1]));
  const settings = new TextDecoder().decode(copies[0].get(SETTINGS));
  return { same, large: alike(copies[0].get(LARGE) ?? [], large), days: Number(/lookback_days: (\d+)/.exec(settings)[1]), records: base64(copies[0].get(RECORDS)), files: one.length };
}

try {
  void step("puts a large file there");
  const store = await new Pair(copiesOf(PART)).open(), seen = {};
  await store.save(new Map([[LARGE, cut(large)]]), [], { format: 2, savedAt: 1, files: new Map([[LARGE, large.length]]) });
  store.close();

  const { reader } = await begun("shop-breaks-worker.js"), saved = (after) => until(reader, ({ keeping }) => keeping.state === "on" && keeping.savedAt > after);
  await saved(1); // the shop's first rows
  await breaks({ inside: "page_picture", at: 5, times: 1 });
  seen.inTheShop = await goesOn(reader, 1);
  const before = Date.now(); // the save can begin before the page hears that the setting was taken
  await set(reader, 14);
  await saved(before);

  void step("holds the store, and has a save begin");
  const letGo = await holdTheStore(PART), begins = new Promise((done) => { inTheFirst = done; }); // only the first copy is held: a list for the second one can still come from the save before
  await set(reader, 21);
  await begins;
  await breaks({ inside: "page_call", at: 5, times: 1 }); // by now the pictures can come by another way than "page_picture"
  await reader.connection.send({ type: "click", plugin: "progression_tracker", id: "Start session" });
  seen.overASave = await goesOn(reader, 2);
  await set(reader, 28);
  await until(reader, (_, view) => days(view) === 28);
  const held = Date.now();
  letGo();
  await saved(held); // one that began after the fault
  void step("finishes the reader");
  seen.finished = [await reader.finish(), reader.current().stage];
  seen.kept = await kept();

  const { reader: next } = await begun("shop-breaks-worker.js"), { keeping } = next.current();
  seen.next = { state: keeping.state, lost: keeping.lost, empty: keeping.empty, days: days(next.connection.current().view) };
  seen.nextFinished = await next.finish();
  seen.keptAgain = await kept();
  await tell("/told", { ...seen, most });
} catch (error) {
  await tell("/failed", String(error?.stack ?? error));
}
