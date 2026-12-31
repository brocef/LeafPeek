// A reader with a plugin that never comes to its end, for tests/browser/plugin-files.test.mjs: when what another plugin wrote is saved, and when the reader has ended.
import { BrowserReader } from "/lib/reader/index.js";

const tell = (where, what) => fetch(where, { method: "POST", body: JSON.stringify(what) });
const until = (one, found) => new Promise((settle) => {
  const look = () => { const what = found(); if (what) { stops.forEach((stop) => stop()); settle(what); } };
  const stops = [one.subscribe(look), one.connection.subscribe(look)];
  look();
});

try {
  const reader = new BrowserReader("/reader/1-0/shut-in-worker.js", { keep: "a-made-up-part" }), named = (name) => reader.connection.current().view?.plugins.find((one) => one.name === name);
  const canvas = Object.assign(document.createElement("canvas"), { width: 1280, height: 720 }), pen = canvas.getContext("2d"), track = canvas.captureStream().getVideoTracks()[0];
  const drawing = setInterval(() => { pen.fillStyle = `rgb(${Math.random() * 255} 0 0)`; pen.fillRect(0, 0, 9, 9); }, 100);
  void reader.read({ pictures: new MediaStreamTrackProcessor({ track }).readable, browser: "Google Chrome 159 on MacIntel", ended: new Promise(() => {}), stop() { clearInterval(drawing); track.stop(); }, source: () => ({ surface: "window", scale: 1 }) });
  await until(reader, () => named("keeps")?.data && named("never")?.panel.length > 0);
  // Something new, just after a save, so that the next one would come much later
  const before = await until(reader, () => reader.current().keeping?.savedAt);
  await reader.connection.send({ type: "click", plugin: "keeps", id: "go" });
  await until(reader, () => named("keeps").data.count === 1);
  void step("ends");
  const began = performance.now(), last = reader.current().keeping.savedAt ?? before, end = reader.finish();
  const saved = until(reader, () => reader.current().keeping.savedAt !== last).then(() => performance.now() - began);
  await end;
  await tell("/told", { took: performance.now() - began, saved: await saved, log: reader.lines().filter((line) => line.includes("forcibly")) });
} catch (error) {
  await tell("/failed", String(error?.stack ?? error));
}
