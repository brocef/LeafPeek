// Plugins with a database in LeafPeek's whole reader, in any browser, for tests/browser/plugin-database.test.mjs: once, and again after the page was loaded anew. The page tells the test's server what the plugins found in each visit, and what
// the browser's storage holds after it.
import { BrowserReader } from "/lib/reader/index.js";
import { Pair } from "/lib/reader/pair.js";
import { copiesOf, cut, wholeOf } from "/lib/reader/store.js";

const PART = "a-made-up-part", tell = (where, what) => fetch(where, { method: "POST", body: JSON.stringify(what) });
/** `laid`: files that lie there before LeafPeek starts, by their paths and where this page gets them. `waits`: the plugins that say by `done` in their data that they have done all. `sees`: those of which only the problem is told. `loses`: the one that gives up changes, which the player sees in the second visit. */
const { laid, waits, sees, loses } = await (await fetch("/what.json")).json();

/** Bytes that went into the browser's storage. */
const storage = new BroadcastChannel("storage");
let put = 0;
storage.onmessage = ({ data }) => { put += data.put ?? 0; };

/** As sum() of the plugins. */
const sum = (bytes) => { let all = 2166136261; for (const byte of bytes) all = Math.imul(all ^ byte, 16777619); return `${bytes.length} ${all >>> 0}`; };

async function lays() {
  const all = new Map(await Promise.all(Object.entries(laid).map(async ([path, address]) => [path, new Uint8Array(await (await fetch(address)).arrayBuffer())])));
  const store = await new Pair(copiesOf(PART)).open();
  await store.save(new Map([...all].map(([path, bytes]) => [path, cut(bytes)])), [], { format: 2, savedAt: Date.now() - 60_000, files: new Map([...all].map(([path, { length }]) => [path, length])) });
  store.close();
}
/** The sums of all databases in each of the two copies. */
async function kept() {
  return Promise.all(copiesOf(PART).map(async (copy) => {
    const store = await copy.find(), found = {};
    for (const [path, size] of (await store.list()).files) if (/sqlite3|not-kept/.test(path)) found[path] = sum(await wholeOf(store, path, size));
    store.close();
    return found;
  }));
}

async function visit(isLast) {
  const reader = new BrowserReader("/reader/1-0/shut-in-worker.js", { keep: PART }, (address) => {
    const worker = new Worker(address, { type: "module" }), post = worker.postMessage.bind(worker);
    worker.postMessage = (message, moves) => (message.type === "share" ? post({ ...message, pictures: null }) : post(message, moves)); // the worker makes them
    return worker;
  });
  void reader.read({ pictures: new ReadableStream(), browser: "Google Chrome 159 on MacIntel", ended: new Promise(() => {}), stop() {}, source: () => ({ surface: "window", scale: 1 }) });
  const view = await new Promise((settle, fail) => {
    const look = () => {
      const { view } = reader.connection.current(), { stage, why } = reader.current();
      if (stage === "failed") fail(new Error(why));
      const by = (name) => view?.plugins.find((one) => one.name === name);
      const wrong = waits.map(by).find((one) => one?.problem);
      if (wrong) fail(new Error(`${wrong.problem}\n${reader.lines().slice(-20).join("\n")}`));
      const failed = waits.map(by).find((one) => one?.data?.failed);
      if (failed) fail(new Error(`${failed.name}: ${failed.data.failed}`));
      if (waits.every((name) => by(name)?.data?.done) && sees.every((name) => by(name)?.problem) && (!loses || by(loses)?.not_kept)) settle(view);
    };
    reader.subscribe(look);
    reader.connection.subscribe(look);
  });
  const by = (names, one) => Object.fromEntries(view.plugins.filter(({ name }) => names.includes(name)).map((its) => [its.name, one(its)]));
  const seen = { data: by(waits, ({ data }) => data), again: by(waits, (one) => one.started_again ?? 0), problems: by(sees, ({ problem }) => problem) };
  if (loses) {
    const its = () => reader.connection.current().view.plugins.find(({ name }) => name === loses).not_kept;
    seen.notKept = its();
    if (isLast) { // as the button "OK" does
      await reader.connection.send({ type: "seen", plugin: loses });
      await new Promise((settle) => { const look = () => { if (!its()) { stop(); settle(); } }, stop = reader.connection.subscribe(look); look(); });
    }
  }
  seen.finished = await reader.finish();
  return { ...seen, put, kept: await kept() };
}

try {
  const first = sessionStorage.getItem("first");
  if (first === null) {
    await lays();
    void step("the first visit");
    sessionStorage.setItem("first", JSON.stringify(await visit(false)));
    location.reload();
  } else {
    void step("the second visit");
    await tell("/told", { first: JSON.parse(first), second: await visit(true) });
  }
} catch (error) {
  await tell("/failed", String(error?.stack ?? error));
}
