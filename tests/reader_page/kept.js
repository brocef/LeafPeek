// What LeafPeek's reader keeps between two visits of a page, for tests/browser/reader.test.mjs. A canvas stands in for the game's window. The first visit ends by the browser being killed.
import { BrowserReader } from "/lib/reader/index.js";
import { heldElsewhere } from "/lib/reader/hold.js";
import { Pair } from "/lib/reader/pair.js";
import { copiesOf, cut, openStore, wholeOf } from "/lib/reader/store.js";
import { chooseWindow } from "/lib/share/index.js";
import { holdTheStore } from "/held-store.js";

const tell = (address, what) => fetch(address, { method: "POST", body: JSON.stringify(what) });
const LIMIT = 60_000; // milliseconds, in which LeafPeek loads too
const { visit, versions } = await (await fetch("/visit.json")).json();
const PART = "a-made-up-part";

/** Tells the test where the page is, in case no answer comes (tells.js). Nothing waits for it, so it changes nothing here. */
let section = "";
const begins = (what) => { section = what; void step(what); };
const does = (what) => void step(`${section}: ${what}`);

/** Settles once `found` gives something, asked after each change of the reader. */
function until(reader, found) {
  does(`waits for ${found}`);
  return new Promise((done, fail) => {
    const look = () => {
      const what = found(reader.current(), reader.connection.current().view);
      if (what) finish(() => done(what));
    };
    const finish = (how) => { clearTimeout(late); stop.forEach((one) => one()); how(); };
    const late = setTimeout(() => finish(() => fail(new Error(`${found} waited in vain: ${JSON.stringify(reader.current())}`))), LIMIT);
    const stop = [reader.subscribe(look), reader.connection.subscribe(look)];
    look();
  });
}
const made = (version, file = "worker.js") => new BrowserReader(`/reader/${version}/${file}`, { keep: PART });
const ready = (reader) => until(reader, ({ stage }) => stage === "ready");
const plugin = (view, name) => view?.plugins.find((one) => one.name === name);
const days = (view) => plugin(view, "market_analyzer")?.settings.lookback_days;
function set(reader, value) {
  does(`sets the days to ${value}`);
  return reader.connection.send({ type: "setting", owner: "market_analyzer", name: "lookback_days", value });
}
function finish(reader) {
  does("finishes the reader");
  return reader.finish();
}
async function share(reader) {
  does("chooses the window");
  void reader.read(await chooseWindow());
}

async function game() {
  begins("the picture is loaded");
  const picture = new Image();
  picture.src = "/picture.png";
  await picture.decode();
  const canvas = Object.assign(document.createElement("canvas"), { width: picture.width, height: picture.height }), pen = canvas.getContext("2d", { colorSpace: "srgb" });
  const draw = () => pen.drawImage(picture, 0, 0);
  draw();
  setInterval(draw, 100);
  Object.defineProperty(navigator, "platform", { get: () => "MacIntel" }); // the picture holds a Mac's letters
  navigator.mediaDevices.getDisplayMedia = async () => canvas.captureStream();
}

/** What a copy holds: what the list says, and the names of the files. */
async function holds(copy) {
  does("looks into a copy");
  const store = await copy.find();
  if (!store) return null;
  const list = await store.list(), paths = (await store.paths()).sort();
  store.close();
  return list && { format: list.format, savedAt: list.savedAt, count: list.count, listed: [...list.files.keys()].sort(), paths };
}
/** What both copies hold, which must be the same once the reader has ended. While it runs they can differ by a save. */
async function stored() {
  const [one, two] = await Promise.all(copiesOf(PART).map(holds));
  if (JSON.stringify(one) !== JSON.stringify(two)) throw new Error(`the copies differ: ${JSON.stringify([one, two])}`);
  return one;
}
/** Changes copies behind the reader's back: both, or only the one with this number. */
async function harm(how, only) {
  does("changes the copies by hand");
  for (const [n, copy] of copiesOf(PART).entries()) {
    if (only !== undefined && n !== only) continue;
    const store = await copy.open();
    await how(store, await store.list());
    store.close();
  }
}

/** Takes a file away and leaves it in the list, which the store itself refuses to do. */
async function loses(path, only) {
  does(`takes ${path} away by hand`);
  const bucket = await navigator.storageBuckets.open("leafpeek-second");
  for (const [n, browsers] of [indexedDB, bucket.indexedDB].entries()) {
    if (only !== undefined && n !== only) continue;
    const asked = browsers.open(`leafpeek:${PART}`);
    await new Promise((done, fail) => Object.assign(asked, { onsuccess: done, onerror: fail }));
    const change = asked.result.transaction("files", "readwrite");
    change.objectStore("files").delete(path);
    await new Promise((done, fail) => Object.assign(change, { oncomplete: done, onabort: fail }));
    asked.result.close();
  }
}

const SETTINGS = "settings/plugins/market_analyzer.yaml", DEBUGGER = "settings/plugins/debugger.yaml";
async function kept(path) {
  does(`reads ${path}`);
  const store = await openStore(PART), text = new TextDecoder().decode(await wholeOf(store, path, (await store.list()).files.get(path)));
  store.close();
  return text;
}
const daysKept = async () => Number(/lookback_days: (\d+)/.exec(await kept(SETTINGS))[1]);

/** What refusing-worker.js says and is told. */
const saves = new BroadcastChannel("saves");
const hears = (word) => new Promise((done) => saves.addEventListener("message", function heard({ data }) {
  if (data !== word) return;
  saves.removeEventListener("message", heard);
  done();
}));
async function refuse(is) {
  does(`tells the worker ${is ? "to refuse saves" : "to save again"}`);
  const heard = hears("heard");
  saves.postMessage(is);
  await heard;
}

async function first() {
  await game();
  begins("a reader that keeps nothing");
  const without = new BrowserReader(`/reader/${versions[0]}/worker.js`);
  await ready(without);
  const databases = (await indexedDB.databases()).length, nothing = without.current().keeping;
  without.end();

  begins("a reader that keeps");
  const reader = made(versions[0]);
  const { empty } = (await until(reader, ({ stage, keeping }) => stage === "ready" && keeping.state === "on" && { ...keeping }));
  await share(reader);
  await until(reader, (_, view) => view?.values?.level?.value === 41 && plugin(view, "progression_tracker")?.panel?.length > 0);
  await reader.connection.send({ type: "click", plugin: "progression_tracker", id: "Start session" });
  await until(reader, (_, view) => JSON.stringify(plugin(view, "progression_tracker")).includes("Pause"));
  const taken = await set(reader, 14);
  await until(reader, (_, view) => days(view) === 14);
  const changed = Date.now();
  const saved = (after) => until(reader, ({ keeping }) => keeping.savedAt > after && keeping.savedAt);
  const waited = (await saved(changed - 1)) - changed;
  begins("the session is written");
  // The session is written by its plugin each 10 seconds only.
  const [copy] = copiesOf(PART);
  let now = await holds(copy);
  while (!now.paths.includes("plugin-data/progression_tracker/current.json")) {
    await saved(now.savedAt);
    now = await holds(copy);
  }
  begins("the answer");
  await tell("/kill", { databases, nothing, empty, taken, waited, stored: now });
}

async function second() {
  await game();
  const seen = {};
  begins("what the first visit left");
  let reader = made(versions[1]); // of another version, and from another address
  await ready(reader);
  await share(reader);
  await until(reader, (_, view) => view?.values?.level && plugin(view, "progression_tracker")?.panel?.length > 0);
  const view = reader.connection.current().view;
  Object.assign(seen, { days: days(view), empty: reader.current().keeping.empty, session: JSON.stringify(plugin(view, "progression_tracker")).includes("Resume") });

  begins("finishing keeps the last change");
  // Finishing keeps what was changed a moment before, and the next reader of the page has it at once.
  await set(reader, 15);
  seen.finished = [await finish(reader), reader.current().stage, reader.current().sharing];
  reader = made(versions[1]);
  await ready(reader);
  await share(reader);
  seen.after = await until(reader, (_, view) => days(view));
  seen.again = await finish(reader);

  begins("the last save fails");
  // The last save fails, and the next one has to wait. Until it is made nobody else gets the part.
  reader = made(versions[1], "refusing-worker.js");
  await ready(reader);
  await refuse(true);
  await set(reader, 16);
  seen.refused = { why: await finish(reader), stage: reader.current().stage, held: await heldElsewhere(PART), days: await daysKept() };
  does("holds the store");
  const letGo = await holdTheStore(PART);
  await refuse(false);
  let over = false;
  const begun = hears("put"), finishing = finish(reader).finally(() => { over = true; });
  does("waits for the save to begin");
  await begun;
  seen.waits = { held: await heldElsewhere(PART), over };
  letGo();
  seen.saved = { why: await finishing, stage: reader.current().stage, days: await daysKept() };

  begins("one copy is gone, and then the other");
  // One of the two copies is gone, and then the other one: nobody is asked, and it is made good though nothing changes.
  // The refused saves above can have left the second copy behind, so a reader begins and ends first.
  reader = made(versions[1]);
  await ready(reader);
  await finish(reader);
  await stored();
  seen.copies = [];
  for (const copy of copiesOf(PART)) {
    does("removes a copy");
    await copy.remove();
    const gone = await holds(copy);
    reader = made(versions[1]);
    const states = [];
    const stop = reader.subscribe(() => states.push(reader.current().keeping.state));
    await ready(reader);
    const finished = await finish(reader);
    stop();
    seen.copies.push({ gone, asked: states.includes("damaged"), finished, days: await daysKept(), whole: (await stored()).paths.includes(SETTINGS) });
  }

  begins("the Debugger's old settings");
  // The Debugger's settings are from before it was off at first. It is turned off once, and stays on when the player turns it on again.
  const old = new TextEncoder().encode("# Mine\n# Whether LeafPeek starts this plugin. (true or false; default: true)\nstarted: true\n");
  await harm(async (store, list) => store.save(new Map([[DEBUGGER, cut(old)]]), [], { ...list, files: new Map(list.files).set(DEBUGGER, old.length) }));
  seen.debugger = [];
  for (const turn of [false, true, false]) {
    reader = made(versions[1]);
    await ready(reader);
    await share(reader);
    const { on } = await until(reader, (_, view) => plugin(view, "debugger") && { on: plugin(view, "debugger").started });
    if (turn) {
      await reader.connection.send({ type: "turn", plugin: "debugger", on: true });
      await until(reader, (_, view) => plugin(view, "debugger").started);
    }
    seen.debugger.push([on, await finish(reader), await kept(DEBUGGER)]);
  }

  begins("the new copy is damaged, and the other one still as version 0.4 left it");
  await harm(async (store, list) => store.save(new Map(), [], { ...list, count: list.count + 1 }), 0);
  await loses(SETTINGS, 0);
  await harm(async (store, list) => store.save(new Map(), [], { ...list, format: 1 }), 1);
  reader = made(versions[1]);
  const passed = [], end = reader.subscribe(() => passed.push(reader.current().keeping.state));
  await ready(reader);
  seen.older = { asked: passed.includes("damaged"), finished: await finish(reader), days: await daysKept(), format: (await stored()).format };
  end();

  begins("the newest copy is damaged, and the other one is three saves older");
  // Only the newest one has a file that came since then
  const since = new TextEncoder().encode("made up"), SINCE = "plugin-data/progression_tracker/made-up-since";
  await harm(async (store, list) => store.save(new Map([[SINCE, cut(since)]]), [], { ...list, savedAt: list.savedAt + 3000, count: list.count + 3, files: new Map(list.files).set(SINCE, since.length) }), 0);
  await loses(SETTINGS, 0);
  const each = async () => JSON.stringify(await Promise.all(copiesOf(PART).map(holds))), untouched = await each();
  reader = made(versions[1]);
  const asked = await until(reader, (state) => state.keeping.state === "damaged" && state);
  const { savedAt, newest, has } = asked.keeping.other ?? {};
  seen.chosen = { lost: asked.keeping.lost, stage: asked.stage, older: newest - savedAt, has, same: untouched === await each() };
  reader.goOn("the older copy");
  await ready(reader);
  const now = reader.current().keeping;
  Object.assign(seen.chosen, { state: now.state, other: now.other, finished: await finish(reader) });
  Object.assign(seen.chosen, { since: (await stored()).paths.includes(SINCE), days: await daysKept() }); // `stored` fails when the two differ

  begins("one file is gone");
  // One file is gone, from both copies.
  await loses(SETTINGS);
  const harmed = await stored();
  reader = made(versions[1]);
  const { keeping, stage } = await until(reader, (state) => state.keeping.state === "damaged" && state);
  seen.damaged = { lost: keeping.lost, stage, same: JSON.stringify(await stored()) === JSON.stringify(harmed) };
  reader.goOn("without the lost files");
  await ready(reader);
  await share(reader);
  seen.damaged.days = await until(reader, (_, view) => days(view));
  seen.damaged.finished = await finish(reader);

  begins("a newer LeafPeek was here");
  // A newer LeafPeek was here.
  await harm(async (store, list) => store.save(new Map(), [], { ...list, format: list.format + 1 }));
  const newer = await stored();
  reader = made(versions[1]);
  seen.newer = { stage: (await until(reader, (state) => state.keeping.state === "newer" && state)).stage };
  reader.goOn("keep nothing");
  await ready(reader);
  seen.newer.state = reader.current().keeping.state;
  await set(reader, 21);
  seen.newer.finished = await finish(reader);
  seen.newer.same = JSON.stringify(await stored()) === JSON.stringify(newer);

  begins("the data are deleted");
  // The data are deleted while LeafPeek runs, which it notices though nothing changes. Nothing is written back.
  // Only the first copy is deleted, as by a script or by the developer tools. The reader takes the other one away.
  const remove = () => copiesOf(PART)[0].remove();
  for (const copy of copiesOf(PART)) await copy.remove();
  reader = made(versions[1]);
  await ready(reader);
  await set(reader, 21);
  await until(reader, ({ keeping }) => keeping.savedAt !== null);
  does("removes the first copy");
  await remove();
  const { why } = (await until(reader, ({ keeping }) => keeping.state === "off" && { keeping })).keeping;
  await set(reader, 22);
  seen.deleted = { why, finished: await finish(reader), databases: (await indexedDB.databases()).length, second: await holds(copiesOf(PART)[1]) };
  const left = await new Pair(copiesOf(PART)).find();
  seen.deleted.left = left && (await left.list()).savedAt;
  begins("the answer");
  await tell("/told", seen);
}

try {
  await (visit === 1 ? first() : second());
} catch (error) {
  await tell("/failed", String(error?.stack ?? error));
}
