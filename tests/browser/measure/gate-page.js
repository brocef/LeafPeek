// The page of gate.mjs: starts the reader and tells what came of one run. It is loaded anew for each.
import { BrowserReader } from "/lib/reader/index.js";

const tell = (address, what) => fetch(address, { method: "POST", body: JSON.stringify(what) });
let seen = document.hidden ? 0 : 1; // how often the page was in sight. While somebody plays it never is
document.addEventListener("visibilitychange", () => { if (!document.hidden) seen += 1; });

const { pace } = await (await fetch("/run.json")).json();
// A browser freezes a hidden page that works for minutes, timers and all. Not one that holds a lock, as LeafPeek's page does while it keeps the player's files, nor one that shares a window
void navigator.locks.request("gate", () => new Promise(() => {}));
const channel = new BroadcastChannel("gate"), began = performance.timeOrigin + performance.now();
const reader = new BrowserReader("/reader/1-0/gate-worker.js");
channel.onmessage = ({ data }) => {
  if (data.failed) return void tell("/failed", data.failed);
  const problems = (reader.connection.current().view?.plugins ?? []).flatMap(({ name, problem }) => (problem ? [`${name}: ${problem}`] : []));
  void tell("/told", { ...data, began, seen, problems, frames: document.querySelectorAll("iframe").length });
};
reader.subscribe(() => { const { stage, why } = reader.current(); if (stage === "failed") void tell("/failed", why); });
const asks = reader.subscribe(() => {
  if (reader.current().stage !== "ready") return;
  asks();
  void reader.connection.send({ type: "setting", owner: "core", name: "pictures_per_second", value: pace });
});
void reader.read({ pictures: new ReadableStream(), browser: "Google Chrome", ended: new Promise(() => {}), stop() {}, source: () => ({ surface: "window", scale: 1 }) });
