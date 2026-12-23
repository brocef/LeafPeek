// What LeafPeek's reader keeps between two visits of a page, for tests/test_kept_in_browser.py. A canvas stands in for the game's window. The first visit ends by the browser being killed.
import { BrowserReader } from "/lib/reader/index.js";
import { openStore } from "/lib/reader/store.js";
import { chooseWindow } from "/lib/share/index.js";

const tell = (address, what) => fetch(address, { method: "POST", body: JSON.stringify(what) });
const LIMIT = 60_000; // milliseconds, in which Python loads too
const { visit, versions } = await (await fetch("/visit.json")).json();
const PART = "a-made-up-part";

/** Settles once `found` gives something, asked after each change of the reader. */
function until(reader, found) {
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
const made = (version, keep = PART) => new BrowserReader(`/reader/${version}/worker.js`, { keep });
const ready = (reader) => until(reader, ({ stage }) => stage === "ready");
const plugin = (view, name) => view?.plugins.find((one) => one.name === name);
const days = (view) => plugin(view, "market_analyzer")?.settings.lookback_days;
const set = (reader, value) => reader.connection.send({ type: "setting", owner: "market_analyzer", name: "lookback_days", value });

async function game() {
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

/** What the database holds: what the list says, and the names of the files. */
async function stored() {
  const store = await openStore(PART), list = await store.list(), paths = (await store.paths()).sort();
  store.close();
  return { format: list.format, savedAt: list.savedAt, listed: [...list.files.keys()].sort(), paths };
}
/** Changes the database behind the reader's back. */
async function harm(how) {
  const store = await openStore(PART);
  const list = await store.list();
  await how(store, list);
  store.close();
}

async function first() {
  await game();
  const without = new BrowserReader(`/reader/${versions[0]}/worker.js`);
  await ready(without);
  const databases = (await indexedDB.databases()).length, nothing = without.current().keeping;
  without.end();

  const reader = made(versions[0]);
  const { empty } = (await until(reader, ({ stage, keeping }) => stage === "ready" && keeping.state === "on" && { ...keeping }));
  void reader.read(await chooseWindow());
  await until(reader, (_, view) => view?.values?.level?.value === 41 && plugin(view, "progression_tracker")?.on);
  await reader.connection.send({ type: "click", plugin: "progression_tracker", id: "Start session" });
  await until(reader, (_, view) => JSON.stringify(plugin(view, "progression_tracker")).includes("Pause"));
  const taken = await set(reader, 14);
  await until(reader, (_, view) => days(view) === 14);
  const changed = Date.now();
  const saved = (after) => until(reader, ({ keeping }) => keeping.savedAt > after && keeping.savedAt);
  const waited = (await saved(changed - 1)) - changed;
  // The session is written by its plugin each 10 seconds only.
  let now = await stored();
  while (!now.paths.includes("plugin-data/progression_tracker/current.json")) {
    await saved(now.savedAt);
    now = await stored();
  }
  await tell("/kill", { databases, nothing, empty, taken, waited, stored: now });
}

async function second() {
  await game();
  const seen = {};
  let reader = made(versions[1]); // of another version, and from another address
  await ready(reader);
  void reader.read(await chooseWindow());
  await until(reader, (_, view) => view?.values?.level && plugin(view, "progression_tracker")?.on);
  const view = reader.connection.current().view;
  Object.assign(seen, { days: days(view), empty: reader.current().keeping.empty, session: JSON.stringify(plugin(view, "progression_tracker")).includes("Resume") });

  // Finishing keeps what was changed a moment before, and the next reader of the page has it at once.
  await set(reader, 15);
  seen.finished = [await reader.finish(), reader.current().stage, reader.current().sharing];
  reader = made(versions[1]);
  await ready(reader);
  void reader.read(await chooseWindow());
  seen.after = await until(reader, (_, view) => days(view));
  seen.again = await reader.finish();

  // One file is gone.
  const settings = "settings/plugins/market_analyzer.yaml";
  await harm(async (store, list) => store.save(new Map(), [settings], list));
  const harmed = await stored();
  reader = made(versions[1]);
  const { keeping, stage } = await until(reader, (state) => state.keeping.state === "damaged" && state);
  seen.damaged = { lost: keeping.lost, stage, same: JSON.stringify(await stored()) === JSON.stringify(harmed) };
  reader.goOn("without the lost files");
  await ready(reader);
  void reader.read(await chooseWindow());
  seen.damaged.days = await until(reader, (_, view) => days(view));
  seen.damaged.finished = await reader.finish();

  // A newer LeafPeek was here.
  await harm(async (store, list) => store.save(new Map(), [], { ...list, format: list.format + 1 }));
  const newer = await stored();
  reader = made(versions[1]);
  seen.newer = { stage: (await until(reader, (state) => state.keeping.state === "newer" && state)).stage };
  reader.goOn("keep nothing");
  await ready(reader);
  seen.newer.state = reader.current().keeping.state;
  await set(reader, 21);
  seen.newer.finished = await reader.finish();
  seen.newer.same = JSON.stringify(await stored()) === JSON.stringify(newer);
  await tell("/told", seen);
}

try {
  await (visit === 1 ? first() : second());
} catch (error) {
  await tell("/failed", String(error?.stack ?? error));
}
