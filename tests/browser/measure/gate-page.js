// The page of gate.mjs: starts the reader and tells what came of one run. It is loaded anew for each.
import { BrowserReader } from "/lib/reader/index.js";

const tell = (address, what) => fetch(address, { method: "POST", body: JSON.stringify(what) });
let seen = document.hidden ? 0 : 1; // how often the page was in sight. While somebody plays it never is
document.addEventListener("visibilitychange", () => { if (!document.hidden) seen += 1; });

const { pace, begins, names } = await (await fetch("/run.json")).json();
// A browser freezes a hidden page that works for minutes, timers and all. Not one that holds a lock, as LeafPeek's page does while it keeps the player's files, nor one that shares a window
void navigator.locks.request("gate", () => new Promise(() => {}));
const channel = new BroadcastChannel("gate"), began = performance.timeOrigin + performance.now();
const reader = new BrowserReader("/reader/1-0/gate-worker.js");
const drawn = (name) => reader.connection.current().view?.plugins.find((one) => one.name === name);
channel.onmessage = ({ data }) => {
  if (data.failed) return void tell("/failed", data.failed);
  const problems = (reader.connection.current().view?.plugins ?? []).flatMap(({ name, problem }) => (problem ? [`${name}: ${problem}`] : []));
  const goesOn = begins ? names.filter((name) => begins.goesOn.includes(drawn(name)?.data?.status)).length : null;
  void tell("/told", { ...data, began, seen, problems, goesOn, frames: document.querySelectorAll("iframe").length });
};
reader.subscribe(() => { const { stage, why } = reader.current(); if (stage === "failed") void tell("/failed", why); });
const asks = reader.subscribe(() => {
  if (reader.current().stage !== "ready") return;
  asks();
  void reader.connection.send({ type: "setting", owner: "core", name: "pictures_per_second", value: pace });
});
// Each copy begins as soon as it has drawn its button, in the first pictures, which count for the first drawing alone
const waiting = new Set(begins ? names : []);
const presses = reader.connection.subscribe(() => {
  for (const name of waiting) {
    if (!drawn(name)?.panel?.some(({ pieces }) => pieces?.some(({ button }) => button === begins.button))) continue;
    waiting.delete(name);
    void reader.connection.send({ type: "click", plugin: name, id: begins.button }).then(({ taken, reason }) => { if (!taken) void tell("/failed", `${name} did not take the click: ${reason}`); });
  }
  if (waiting.size === 0) presses();
});
void reader.read({ pictures: new ReadableStream(), browser: "Google Chrome", ended: new Promise(() => {}), stop() {}, source: () => ({ surface: "window", scale: 1 }) });
