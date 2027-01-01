// The page of looking.mjs: real readers, one after the other in one page, over what the browser keeps. `visit.json` says which of the ways below this visit goes.
import { BrowserReader } from "/lib/reader/index.js";
import { PART, plugin, until } from "/reader-that-breaks.js";

const ADDRESS = "/reader/1-0/worker.js", CHOOSES = 1500; // milliseconds in which the player looks for the window. The reader that waits loads meanwhile
const tell = (address, what) => fetch(address, { method: "POST", body: JSON.stringify(what) });
const since = (from) => Math.round(performance.now() - from);
const pause = (milliseconds) => new Promise((settle) => setTimeout(settle, milliseconds)); // the time itself is what is played, or measured

/** What stands for the game's window is made once. A new one for each share would itself take some 50 MB each time, until the browser clears up, and the numbers would be of that. */
let window_;
async function share() {
  if (!window_) {
    const picture = new Image();
    picture.src = "/picture.png";
    await picture.decode();
    const canvas = Object.assign(document.createElement("canvas"), { width: picture.width, height: picture.height }), pen = canvas.getContext("2d");
    const draw = () => pen.drawImage(picture, 0, 0);
    draw();
    setInterval(draw, 100);
    window_ = canvas.captureStream().getVideoTracks()[0];
  }
  const track = window_.clone();
  let end;
  const ended = new Promise((settle) => (end = settle));
  return { pictures: new MediaStreamTrackProcessor({ track }).readable, browser: "Google Chrome 159 on MacIntel", ended, stop: () => { track.stop(); end("page"); }, source: () => ({ surface: "window", scale: 2 }) };
}

/** The script outside counts the memory now, and says when it has. With `clears` the browser is first told to clear up all that it can. */
const counts = (what, clears = false) => new Promise((settle) => { globalThis.counted = settle; void tell("/count", { what, clears }); });
const shows = (reader) => until(reader, (_, view) => plugin(view, "market_analyzer")?.web_panel?.length > 0);

async function looks() {
  const from = performance.now(), reader = new BrowserReader(ADDRESS, { keep: PART, looking: true });
  await shows(reader);
  return { reader, took: since(from) };
}
/** From the chosen window to the first look of the check. What `reads` gives is settled once the share is over. */
async function checks(reader, chosen, its) {
  const over = reader.read(its);
  if (reader.current().keeping.state === "waiting") reader.take();
  await until(reader, ({ look }) => look !== null);
  return { took: since(chosen), over };
}
const waiting = () => new BrowserReader(ADDRESS, { checking: true, keep: PART, waits: true }), plain = () => new BrowserReader(ADDRESS, { checking: true, keep: PART });

/** Whether the browser clears up while the last reader goes on reading. */
async function goesOn() {
  await pause(60_000);
  await counts("goes on: after 60 s");
  await counts("goes on: cleared", true);
}

/** What is left once nothing runs any more, by and by, and after the browser was told to clear up. Then the next reader, which finds what the browser did not give back. */
async function afterwards() {
  await counts("nothing runs: at once");
  for (const seconds of [20, 60]) {
    await pause(seconds === 20 ? 20_000 : 40_000);
    await counts(`nothing runs: after ${seconds} s`);
  }
  await counts("nothing runs: cleared", true);
  const { reader } = await looks();
  await counts("looks once more");
  await reader.finish();
}

const WAYS = {
  /** What version 0.4.0 kept, in both copies, as its own code wrote it. */
  async fill() {
    const [{ Pair }, { copiesOf }] = await Promise.all([import("/old/pair.js"), import("/old/store.js")]), its = await new Pair(copiesOf(PART)).open(), files = new Map();
    for (const path of await (await fetch("/kept.json")).json()) files.set(path, new Uint8Array(await (await fetch(`/kept/${path}`)).arrayBuffer()));
    await its.save(files, [], { format: 1, savedAt: Date.now() - 60_000, files: new Map([...files].map(([path, { length }]) => [path, length])) });
    its.close();
  },
  async "first opening"() {
    await counts("empty page");
    const { reader, took } = await looks();
    await counts("looks");
    return { took, notices: reader.connection.current().view.notices.length, last: await reader.finish() };
  },
  async "looks, then shares"(rounds) {
    const all = [];
    for (let n = 1; n <= rounds; n += 1) {
      const { reader: looking, took: opened } = await looks();
      await counts(`looks ${n}`);
      const next = waiting();
      await pause(CHOOSES);
      await counts(`and another waits ${n}`);
      const its = await share(), { took } = await checks(next, performance.now(), its);
      if (looking.current().stage !== "ended") throw new Error("two readers run at once");
      await counts(`checks ${n}`);
      next.begin();
      await shows(next);
      await counts(`reads ${n}`);
      if (n === rounds) await goesOn();
      all.push({ opened, took, last: await next.finish() });
    }
    await afterwards();
    return all;
  },
  /** As two tabs do it today that take LeafPeek from each other, seen from one of them. */
  async "shares with another reader each time"(rounds) {
    const all = [];
    for (let n = 1; n <= rounds; n += 1) {
      const next = plain();
      await pause(CHOOSES);
      const its = await share(), { took } = await checks(next, performance.now(), its);
      await counts(`checks ${n}`);
      next.begin();
      await shows(next);
      await counts(`reads ${n}`);
      all.push({ took, last: await next.finish() });
    }
    await afterwards();
    return all;
  },
  /** As the site does it today when one share has ended and the player shares again. */
  async "shares again with the same reader"(rounds) {
    const reader = plain(), all = [];
    await pause(CHOOSES);
    for (let n = 1; n <= rounds; n += 1) {
      const its = await share(), { took, over } = await checks(reader, performance.now(), its);
      if (n === 1) reader.begin();
      await shows(reader);
      await counts(`reads ${n}`);
      if (n === rounds) await goesOn();
      its.stop();
      await over;
      await counts(`its share is over ${n}`);
      all.push({ took });
    }
    all.push({ last: await reader.finish() });
    await counts("nothing runs: at once");
    return all;
  },
};

try {
  const { way, rounds } = await (await fetch("/visit.json")).json();
  await tell("/told", (await WAYS[way](rounds)) ?? null);
} catch (error) {
  await tell("/failed", String(error?.stack ?? error));
}
