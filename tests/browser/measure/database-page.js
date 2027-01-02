// The page of database.mjs: lays a large made-up database into the browser's storage, or in the next visit has LeafPeek's whole reader run a plugin that opens it, writes visits and changes every row. Where the test wants to count memory it waits for it.
// With `slowed` the page itself does what the plugin's SQLite does, since the browser's setting for a slower processor slows no worker.
import { BrowserReader } from "/lib/reader/index.js";
import { Pair } from "/lib/reader/pair.js";
import { copiesOf, cut } from "/lib/reader/store.js";

const PART = "a-made-up-part", NAME = "records", tell = (where, what) => fetch(where, { method: "POST", body: JSON.stringify(what) });
const { lays, waits, slowed, large, visits } = await (await fetch("/what.json")).json();
const laid = async () => new Uint8Array(await (await fetch("/laid")).arrayBuffer());

/** Tells the test how far it is, and goes on once the test says so, or at once where it counts nothing. */
let goes;
globalThis.go = () => goes();
async function at(where, what) {
  const may = new Promise((settle) => { goes = settle; });
  await tell(where, what);
  if (waits) await may;
}

/** In a browser of its own, so that nothing of it is in the memory that is counted later. */
async function laysIt() {
  const bytes = await laid(), path = `plugin-data/${NAME}/${NAME}.sqlite3`, store = await new Pair(copiesOf(PART)).open();
  await store.save(new Map([[path, cut(bytes)]]), [], { format: 2, savedAt: Date.now() - 60_000, files: new Map([[path, bytes.length]]) });
  store.close();
}

async function inReader() {
  const reader = new BrowserReader("/reader/1-0/database-worker.js", { keep: PART });
  const worker = new BroadcastChannel("steps"), steps = () => new Promise((settle) => { worker.onmessage = ({ data }) => settle(data); worker.postMessage(null); });
  const pauses = new BroadcastChannel("breaks"), asks = (what) => new Promise((settle) => { pauses.onmessage = ({ data }) => settle(data); pauses.postMessage(what); });
  const its = () => reader.connection.current().view?.plugins.find(({ name }) => name === NAME);
  /** What the plugin says, once this is true of it. */
  const until = (is) => new Promise((settle, fail) => {
    const stops = [], ends = (does, what) => { stops.forEach((stop) => stop()); does(what); };
    const look = () => {
      const { stage, why } = reader.current(), plugin = its(), wrong = (stage === "failed" && why) || plugin?.problem || plugin?.data?.failed;
      if (wrong) ends(fail, new Error(`${wrong}\n${reader.lines().slice(-20).join("\n")}`));
      else if (plugin?.data && is(plugin.data)) ends(settle, plugin.data);
    };
    stops.push(reader.subscribe(look), reader.connection.subscribe(look));
    look();
  });
  const click = async (id) => {
    const { taken, reason } = await reader.connection.send({ type: "click", plugin: NAME, id });
    if (!taken) throw new Error(`${id}: ${reason}`);
  };
  void step("the reader opens the database");
  void reader.read({ pictures: new ReadableStream(), browser: "a browser of a measurement", ended: new Promise(() => {}), stop() {}, source: () => ({ surface: "window", scale: 1 }) });
  const { open, size } = await until(({ open }) => open !== undefined);
  await at("/opened", {});
  void step("visits");
  await steps();
  await asks({ anew: true });
  await click("visits");
  const { visits: each } = await until((data) => data.visits?.length === visits), taken = await steps(), { held } = await asks({ held: true });
  await at("/visited", {});
  void step("a change of every row");
  await click("rows");
  const { rows } = await until((data) => data.rows !== undefined);
  await at("/changed", {});
  let again = null;
  if (large) {
    void step("the plugin's new start");
    again = (await until((data) => data.open !== undefined && data.rows === undefined)).open;
    await at("/anew", {});
  }
  await reader.finish();
  return { open, size, rows, again, held, visits: each.map(([from, to, change]) => ({ change, over: to - from, reader: taken.filter(([when]) => when >= from - 1 && when <= to + 1).map(([, took]) => took) })) };
}

async function inPage() {
  const { startStore } = await import("/plugin-store.mjs"), { TABLES, visit } = await import("/visits.mjs");
  const [module, file] = [await WebAssembly.compileStreaming(fetch("/plugin-store.wasm")), await laid()], timed = (does) => { const from = performance.now(); does(); return performance.now() - from; };
  await at("/ready", {}); // now the test slows the page
  const store = startStore(module), open = timed(() => { store.open(file, file.length + 1_000_000); store.check(); }), looks = [];
  store.run(TABLES);
  store.look();
  store.taken();
  for (let id = 1; id <= visits; id += 1) {
    store.begin();
    visit((sql, values) => store.change(sql, ...values), id);
    store.commit();
    looks.push(timed(() => store.look()));
    store.taken();
    await new Promise((settle) => { setTimeout(settle); }); // so that the browser can slow it down evenly, and does not take it for a page that hangs
  }
  return { open, looks };
}

try {
  await tell("/told", await (lays ? laysIt() : slowed ? inPage() : inReader()) ?? {});
} catch (error) {
  await tell("/failed", String(error?.stack ?? error));
}
