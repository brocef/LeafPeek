// Two readers of one player with a plugin that keeps files, for tests/browser/plugin-files.test.mjs: each is what a tab has. The page tells the test's server what the plugin finds in each.
import { BrowserReader } from "/lib/reader/index.js";

const tell = (where, what) => fetch(where, { method: "POST", body: JSON.stringify(what) });
const frames = [0, 0, 0];
/** @param at the number of the reader, by which its plugins' frames are counted */
function made(at, options) {
  return new BrowserReader("/reader/1-0/shut-in-worker.js", { keep: "a-made-up-part", ...options }, (address) => {
    const worker = new Worker(address, { type: "module" });
    worker.addEventListener("message", ({ data }) => { frames[at] += { start_plugin: 1, end_plugin: -1 }[data.type] ?? 0; });
    return worker;
  });
}
const until = (one, found) => new Promise((settle) => {
  const look = () => { const what = found(); if (what) { stops.forEach((stop) => stop()); settle(what); } };
  const stops = [one.subscribe(look), one.connection.subscribe(look)];
  look();
});
const data = (one, plugin = "keeps") => one.connection.current().view?.plugins.find(({ name }) => name === plugin)?.data;
function shares(one) {
  const canvas = Object.assign(document.createElement("canvas"), { width: 1280, height: 720 }), pen = canvas.getContext("2d"), track = canvas.captureStream().getVideoTracks()[0];
  const drawing = setInterval(() => { pen.fillStyle = `rgb(${Math.random() * 255} 0 0)`; pen.fillRect(0, 0, 9, 9); }, 100);
  void one.read({ pictures: new MediaStreamTrackProcessor({ track }).readable, browser: "Google Chrome 159 on MacIntel", ended: new Promise(() => {}), stop() { clearInterval(drawing); track.stop(); }, source: () => ({ surface: "window", scale: 1 }) });
}
const clicks = async (one, count) => { await one.connection.send({ type: "click", plugin: "keeps", id: "go" }); await until(one, () => data(one)?.count === count); };

try {
  const seen = {};
  void step("the first reader");
  const first = made(0);
  shares(first);
  seen.first = await until(first, () => data(first));
  for (const count of [1, 2, 3]) await clicks(first, count);
  seen.clicked = data(first).count;
  await until(first, () => data(first, "often")?.wrote === 210);
  seen.often = [data(first, "often").last];
  seen.swaps = [data(first, "swaps")];

  void step("the second beside it");
  const second = made(1, { waits: true });
  await until(second, () => second.current().loading === "leafpeek");
  seen.beside = [second.current().keeping.state, ...frames.slice(0, 2)];
  shares(second);
  second.take();
  await until(first, () => first.current().stage === "ended");
  seen.second = await until(second, () => data(second));
  seen.often.push((await until(second, () => data(second, "often"))).last);
  seen.swaps.push(await until(second, () => data(second, "swaps")));

  void step("ends the second, and looks once more");
  await clicks(second, 4);
  seen.finished = await second.finish();
  const third = made(2);
  shares(third);
  seen.third = await until(third, () => data(third));
  seen.swaps.push(await until(third, () => data(third, "swaps")));
  await third.finish();
  seen.frames = document.querySelectorAll("iframe").length;
  await tell("/told", seen);
} catch (error) {
  await tell("/failed", String(error?.stack ?? error));
}
