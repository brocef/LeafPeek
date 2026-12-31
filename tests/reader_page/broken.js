// LeafPeek's reader breaks while a page uses it, for tests/browser/after-a-fault.test.mjs: over a picture, over a click, and then over every picture. A canvas stands in for the game's window.
import { BROKE_AT_ITS_END, BrowserReader, heldElsewhere } from "/lib/reader/index.js";
import { openStore, wholeOf } from "/lib/reader/store.js";

const tell = (address, what) => fetch(address, { method: "POST", body: JSON.stringify(what) });
const PART = "a-made-up-part", SETTINGS = "settings/plugins/market_analyzer.yaml";

/** Settles once `found` gives something, asked after each change of the reader. The test has a limit of time for all of it (tests/browser/page.mjs). */
function until(reader, found) {
  void step(`waits for ${found}`);
  return new Promise((done) => {
    const look = () => {
      const what = found(reader.current(), reader.connection.current().view);
      if (!what) return;
      stop.forEach((one) => one());
      done(what);
    };
    const stop = [reader.subscribe(look), reader.connection.subscribe(look)];
    look();
  });
}
const plugin = (view, name) => view?.plugins.find((one) => one.name === name);
const days = (view) => plugin(view, "market_analyzer")?.settings.lookback_days;
const faults = (reader) => reader.lines().filter((line) => line.includes("LeafPeek broke")).length;
const set = (reader, value) => reader.connection.send({ type: "setting", owner: "market_analyzer", name: "lookback_days", value });

const channel = new BroadcastChannel("breaks");
async function breaks(what) {
  void step(`has it break ${JSON.stringify(what)}`);
  const heard = new Promise((done) => channel.addEventListener("message", done, { once: true }));
  channel.postMessage(what);
  await heard;
}

async function shareOf(address) {
  const picture = new Image();
  picture.src = address;
  await picture.decode();
  const canvas = Object.assign(document.createElement("canvas"), { width: picture.width, height: picture.height }), pen = canvas.getContext("2d", { colorSpace: "srgb" });
  const draw = () => pen.drawImage(picture, 0, 0);
  draw();
  const drawing = setInterval(draw, 100), track = canvas.captureStream().getVideoTracks()[0];
  let end;
  const ended = new Promise((settle) => (end = settle));
  const stop = () => { clearInterval(drawing); track.stop(); end("page"); };
  return { pictures: new MediaStreamTrackProcessor({ track }).readable, browser: "Google Chrome 159 on MacIntel", ended, stop, source: () => ({ surface: "window", scale: 2 }) };
}

async function daysKept() {
  const store = await openStore(PART), text = new TextDecoder().decode(await wholeOf(store, SETTINGS, (await store.list()).files.get(SETTINGS)));
  store.close();
  return Number(/lookback_days: (\d+)/.exec(text)[1]);
}

async function begun() {
  const reader = new BrowserReader("/reader/1-0/breaking-worker.js", { keep: PART });
  await until(reader, ({ stage }) => stage === "ready");
  const over = reader.read(await shareOf("/picture.png"));
  await until(reader, (_, view) => view?.values?.level?.value === 41 && plugin(view, "market_analyzer")?.on);
  return { reader, over };
}
const goesOn = async (reader, broken) => {
  await until(reader, ({ look }, view) => faults(reader) === broken && view?.values?.level?.value === 41 && look.problem === null && plugin(view, "market_analyzer")?.on);
  const { stage, sharing, restarted, keeping } = reader.current(), { view, state } = reader.connection.current();
  return { stage, sharing, restarted, keeping: keeping.state, state, notices: view.notices, days: days(view) };
};

try {
  const seen = {}, { reader } = await begun();
  await set(reader, 14);
  await until(reader, (_, view) => days(view) === 14);
  await breaks({ inside: "page_picture", at: 5, times: 1 });
  seen.picture = await goesOn(reader, 1);
  await breaks({ inside: "page_call", at: 5, times: 1 });
  seen.answer = await reader.connection.send({ type: "click", plugin: "progression_tracker", id: "Start session" });
  seen.click = await goesOn(reader, 2);
  void step("finishes the reader");
  seen.finished = [await reader.finish(), reader.current().stage, await daysKept()];
  seen.lines = reader.lines();

  const { reader: next, over } = await begun();
  seen.after = days(next.connection.current().view);
  await set(next, 21); // a moment before it breaks for good, so only the last save has it
  await breaks({ inside: "page_picture", at: 5, times: 100 });
  seen.over = await over;
  const failed = await until(next, (state) => state.stage === "failed" && state);
  seen.failed = { stage: failed.stage, why: failed.why, faults: next.lines().filter((line) => line.startsWith("Error: LeafPeek broke")).length, days: await daysKept() };

  const { reader: third } = await begun();
  await breaks({ inside: "page_files", at: 0, times: 1, how: "stack" }); // over the next save
  seen.save = await goesOn(third, 1);
  await breaks({ inside: "page_piece", at: 0, times: 1, how: "stack" });
  await set(third, 28);
  seen.saveOfAFile = await goesOn(third, 2);
  await breaks({ inside: "page_call", at: 1, times: 1, atItsEnd: true });
  void step("finishes the reader that breaks over it");
  const why = await third.finish();
  seen.atItsEnd = { told: why === BROKE_AT_ITS_END, stage: third.current().stage, held: await heldElsewhere(PART), days: await daysKept(), faults: faults(third) };
  seen.afterwards = [await third.finish(), third.current().stage];
  await tell("/told", seen);
} catch (error) {
  await tell("/failed", String(error?.stack ?? error));
}
