// LeafPeek's whole reader with plugins that go wrong, for tests/browser/plugin-goes-wrong.test.mjs. The page tells the test's server of every change in what the views say of the plugins. What it is to do comes from the test by the
// functions of `play`.
import { BrowserReader } from "/lib/reader/index.js";

const tell = (where, what) => fetch(where, { method: "POST", body: JSON.stringify(what) });
/** The plugins that run, in the order in which their frames were made and stand in the page. */
const frames = [];
/** How often each plugin was started. */
const starts = {};
let guards = 0, reads = 0, notes = 0;
const worker = (address) => {
  const made = new Worker(address, { type: "module" });
  made.addEventListener("message", ({ data }) => {
    if (data.type === "start_plugin" && data.handed.plugin === null) guards += 1;
    if (data.type === "start_plugin" && data.handed.plugin) starts[data.handed.plugin.given.name] = (starts[data.handed.plugin.given.name] ?? 0) + 1;
    if (data.type === "start_plugin") frames.push({ id: data.id, name: data.handed.plugin?.given.name ?? "a new guard" });
    if (data.type === "end_plugin" && frames.some(({ id }) => id === data.id)) frames.splice(frames.findIndex(({ id }) => id === data.id), 1);
  });
  return made;
};
const channel = new BroadcastChannel("breaks");
const storage = new BroadcastChannel("storage");
storage.addEventListener("message", ({ data }) => { if (data.read) reads += 1; if (data.noted) notes += 1; });
const asks = (what) => new Promise((settle) => { channel.addEventListener("message", ({ data }) => settle(data), { once: true }); channel.postMessage(what); });

let reader, before = "";
const said = (view) => Object.fromEntries(view.plugins.map(({ name, on, problem, started_again: again, panel, from, no_room: noRoom, no_room_for_records: noRoomForRecords, not_kept: notKept }) => [name, { on, problem, again: again ?? 0, draws: panel.length > 0, from, noRoom: noRoom ?? false, noRoomForRecords: noRoomForRecords ?? false, notKept: notKept ?? null }]));

globalThis.play = {
  /** @param keep the name under which LeafPeek's folder is kept in the browser's storage. Without one it is kept nowhere */
  start(keep) {
    reader = new BrowserReader("/reader/1-0/shut-in-worker.js", { ...(keep && { keep }) }, worker);
    reader.connection.subscribe(() => {
      const { view } = reader.connection.current();
      if (!view) return;
      const plugins = said(view);
      const now = JSON.stringify(plugins);
      if (now !== before) void tell("/plugins", plugins);
      before = now;
    });
    const canvas = Object.assign(document.createElement("canvas"), { width: 1280, height: 720 }), pen = canvas.getContext("2d"), track = canvas.captureStream().getVideoTracks()[0];
    setInterval(() => { pen.fillStyle = `rgb(${Math.random() * 255} 0 0)`; pen.fillRect(0, 0, 9, 9); }, 100);
    void reader.read({ pictures: new MediaStreamTrackProcessor({ track }).readable, browser: "Google Chrome 159 on MacIntel", ended: new Promise(() => {}), stop() {}, source: () => ({ surface: "window", scale: 1 }) });
  },
  /** Loads a plugin as the library's page does once the player has agreed. */
  async load(text) {
    const looked = await reader.plugins.look(new Blob([text])), why = looked.why ?? (await reader.plugins.load(looked.answer, false)).why;
    if (why !== undefined) throw new Error(why);
  },
  /** What "Manage plugins" shows of those from files and of LeafPeek's own, by their names. */
  async listed() {
    const { plugins, own } = (await reader.plugins.list()).answer, by = (all) => Object.fromEntries(all.map((one) => [one.name, one]));
    return { files: by(plugins), own: by(own) };
  },
  /** Starts a kept one again, as "Start it" there does. */
  async again(name) {
    const { why } = await reader.plugins.start((await play.listed()).files[name]);
    if (why !== undefined) throw new Error(why);
  },
  turn: (plugin, on) => reader.connection.send({ type: "turn", plugin, on }),
  /** As if the browser had ended it: nobody is told. */
  kill(name) {
    const at = frames.findIndex((one) => one.name === name);
    document.querySelectorAll("iframe")[at].remove();
    frames.splice(at, 1);
  },
  click: (plugin) => reader.connection.send({ type: "click", plugin, id: "go" }),
  /** Settles once its panel has this text in it. */
  shows(name, text) {
    const does = () => JSON.stringify(reader.connection.current().view.plugins.find((one) => one.name === name).panel).includes(text);
    return new Promise((settle) => { const look = () => { if (does()) { stop(); settle(); } }, stop = reader.connection.subscribe(look); look(); });
  },
  /** Settles once this plugin has drawn so many times more. It counts its drawings in its data. */
  grows(name, by) {
    const count = () => reader.connection.current().view.plugins.find((one) => one.name === name).data?.count ?? 0, from = count();
    return new Promise((settle) => { const stop = reader.connection.subscribe(() => { if (count() >= from + by) { stop(); settle(count()); } }); });
  },
  /** What a plugin says in its data, once it has this in it. */
  says(name, what) {
    const now = () => reader.connection.current().view?.plugins.find((one) => one.name === name)?.data;
    return new Promise((settle) => { const look = () => { if (now()?.[what] !== undefined) { stop(); settle(now()); } }, stop = reader.connection.subscribe(look); look(); });
  },
  /** The same once it has this no longer, since it runs anew. */
  gone(name, what) {
    const now = () => reader.connection.current().view?.plugins.find((one) => one.name === name)?.data;
    return new Promise((settle) => { const look = () => { if (now()?.done && now()[what] === undefined) { stop(); settle(now()); } }, stop = reader.connection.subscribe(look); look(); });
  },
  /** Settles once this plugin was started so many times, and its new run has drawn. */
  comes: (name, times) => new Promise((settle) => {
    const look = () => { const its = reader.connection.current().view?.plugins.find((one) => one.name === name); if (starts[name] >= times && its?.panel.length > 0 && its.data?.count < 20) { stop(); settle(); } }, stop = reader.connection.subscribe(look);
    look();
  }),
  /** Settles once LeafPeek has given out a whole database so many times. */
  read: (times) => new Promise((settle) => { const look = () => { if (reads >= times) { storage.removeEventListener("message", look); settle(); } }; storage.addEventListener("message", look); look(); }),
  /** Settles once the browser's storage has a note of what was not kept. One of its two copies is enough: LeafPeek reads the newer one. */
  noted: () => new Promise((settle) => { const look = () => { if (notes >= 1) { storage.removeEventListener("message", look); settle(); } }; storage.addEventListener("message", look); look(); }),
  seen: (plugin) => reader.connection.send({ type: "seen", plugin }),
  starts: () => starts,
  /** LeafPeek's program breaks over the next picture. */
  breaks: () => asks({ inside: "page_picture", at: 1, how: "panic" }),
  forward: (seconds) => asks({ forward: seconds * 1000 }),
  anew: () => asks({ anew: true }),
  held: async () => (await asks({ held: true })).held,
  counts: () => ({ guards, drawings: reader.connection.current().view.plugins.find((one) => one.name === "counts").data.count }),
  plugins: () => said(reader.connection.current().view),
  hidden: () => document.hidden,
  log: () => reader.lines(),
};
await tell("/loaded", {});
