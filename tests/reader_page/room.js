// A player whose browser is nearly full, for tests/browser/room.test.mjs: what version 0.4.0 had kept, and LeafPeek's whole reader over it. What it is to do comes from the test, as a list of steps (what.json).
import { copiesOf, wholeOf } from "/lib/reader/store.js";
import { BrowserReader, heldBackWords } from "/lib/reader/index.js";

const PART = "a-made-up-player";
const tell = (where, what) => fetch(where, { method: "POST", body: JSON.stringify(what) });
const bytesAt = async (address) => new Uint8Array(await (await fetch(address)).arrayBuffer());
const sum = async (bytes) => [...new Uint8Array(await crypto.subtle.digest("SHA-256", bytes))].map((one) => one.toString(16).padStart(2, "0")).join("");

let reader;
const until = (found) => {
  void step(`waits for ${found}`);
  return new Promise((settle) => {
    const look = () => { const what = found(); if (what) { stops.forEach((stop) => stop()); settle(what); } };
    const stops = [reader.subscribe(look), reader.connection.subscribe(look)];
    look();
  });
};
const plugin = (name) => reader.connection.current().view?.plugins.find((one) => one.name === name);
const channel = new BroadcastChannel("room");
const asks = (what) => new Promise((settle) => { channel.addEventListener("message", ({ data }) => settle(data), { once: true }); channel.postMessage(what); });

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

/** What a test asks, by its name. */
const DOES = {
  /** Keeps these files as version 0.4.0 did: `[path, where the server has it]`, or `[path, bytes]` for a small file of so many. */
  async keeps(files) {
    const [{ Pair }, old] = await Promise.all([import("/old/pair.js"), import("/old/store.js")]), store = await new Pair(old.copiesOf(PART)).open(), all = new Map();
    for (const [path, from] of files) all.set(path, typeof from === "number" ? new Uint8Array(from).fill(65) : await bytesAt(from));
    if (new Set([...all.keys()]).size !== files.length) throw new Error("two files have one name");
    await store.save(all, [], { format: 1, savedAt: Date.now() - 60_000, files: new Map([...all].map(([path, { length }]) => [path, length])) });
    store.close();
  },
  async starts() {
    reader = new BrowserReader("/reader/1-0/room-worker.js", { keep: PART });
    await until(() => reader.current().stage === "ready");
    void reader.read(await shareOf("/shop.png"));
    await until(() => plugin("progression_tracker")?.on && plugin("market_analyzer")?.on);
    return reader.current().keeping;
  },
  finish: () => reader.finish(),
  /** Loads a plugin as the library's page does once the player has agreed. */
  async loads(address) {
    const looked = await reader.plugins.look(await (await fetch(address)).blob()), why = looked.why ?? (await reader.plugins.load(looked.answer, false)).why;
    if (why !== undefined) throw new Error(`${address} was not let in: ${why}`);
  },
  /** The words for why this plugin is not let in, or null. */
  refuses: async (address) => (await reader.plugins.look(await (await fetch(address)).blob())).why ?? null,
  /** As LeafPeek does: each with so many bytes, or null to remove it. */
  write: async (files) => void (await asks({ write: files })),
  longest: async () => (await asks({})).longest,
  anew: async () => void (await asks({ anew: true })),
  send: (message) => reader.connection.send(message),
  /** Settles once what the plugin draws has this text in it. */
  shows: (name, text) => until(() => JSON.stringify([plugin(name)?.panel, plugin(name)?.shapes]).includes(text)).then(() => true),
  data: (name, field) => until(() => plugin(name)?.data?.[field]).then(() => plugin(name).data),
  noRoom: (name) => until(() => plugin(name)?.no_room).then(() => true),
  setting: (name, field) => plugin(name).settings[field],
  /** Settles once these are held back, by what they are. */
  heldBack: (what) => until(() => JSON.stringify(reader.current().keeping.heldBack) === JSON.stringify(what)).then(() => { const { keeping } = reader.current(); return { state: keeping.state, words: heldBackWords(keeping.heldBack) }; }),
  /** Settles once a save has these files, and says with which sizes. */
  async kept(paths) {
    const looks = async () => {
      const [copy] = copiesOf(PART), store = await copy.find(), { files } = await store.list();
      store.close();
      return paths.map((path) => files.get(path) ?? null);
    };
    let sizes = await looks();
    while (sizes.includes(null)) {
      const { savedAt } = reader.current().keeping;
      sizes = await looks();
      if (sizes.includes(null)) await until(() => reader.current().keeping.savedAt !== savedAt);
      sizes = await looks();
    }
    return sizes;
  },
  /** Settles once a save has this file with more bytes than so many. */
  async grown(path, size) {
    for (;;) {
      const { savedAt } = reader.current().keeping, [now] = await DOES.kept([path]);
      if (now > size) return now;
      await until(() => reader.current().keeping.savedAt !== savedAt);
    }
  },
  /** The last line of a text file, from each copy. */
  last: (path) => Promise.all(copiesOf(PART).map(async (copy) => {
    const store = await copy.find(), { files } = await store.list(), text = new TextDecoder().decode(await wholeOf(store, path, files.get(path)));
    store.close();
    return text.trimEnd().split("\n").at(-1);
  })),
  /** Of each copy how many files it has, and of these the size and the sum over their bytes. */
  copies: (paths) => Promise.all(copiesOf(PART).map(async (copy) => {
    const store = await copy.find(), { files } = await store.list(), found = {};
    for (const path of paths) found[path] = files.has(path) ? [files.get(path), await sum(await wholeOf(store, path, files.get(path)))] : null;
    store.close();
    return { count: files.size, found };
  })),
};

try {
  const said = [];
  for (const [what, ...given] of await (await fetch("/what.json")).json()) {
    void step(`${what} ${JSON.stringify(given).slice(0, 200)}`);
    said.push((await DOES[what](...given)) ?? null);
  }
  await tell("/told", said);
} catch (error) {
  await tell("/failed", String(error?.stack ?? error));
}
