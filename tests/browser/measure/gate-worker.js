// The reader's worker for gate.mjs: LeafPeek's whole reader as it is given out, with a clock around it. It plays recorded pictures in the place of a shared window, and notes for each picture how long LeafPeek worked and when its view was whole.
//
// Nothing in LeafPeek is made for it. What is timed are the browser's own functions by which the reader's worker gets and gives everything (messages, JSON), and the calls of LeafPeek's program. Of calls within calls only the outermost counts.
const clock = performance.now.bind(performance), post = MessagePort.prototype.postMessage, parse = JSON.parse;
const beside = (name) => new URL(name, location.href), channel = new BroadcastChannel("gate");
const AHEAD = 3; // pictures that are decoded beforehand

// What the page says while this still loads would be lost
const early = [];
self.onmessage = ({ data }) => early.push(data);

const looks = [], ports = new Set();
const run = await (await fetch(beside("run.json"), { cache: "no-store" })).json();
const TURN = 1000 / run.pace; // milliseconds from one picture to the next
let now = null, within = false, firstView = null, asks = null;

/** The calls that hand LeafPeek a picture. In them it reads the picture, and its plugins in Rust work. */
const READS = new Set(["picture", "copied", "as_it_is"]);

/** The same function, whose time counts as LeafPeek's own work for the picture of the moment. */
const timed = (work, reads = false) => function (...given) {
  if (within) return work.apply(this, given);
  within = true;
  const began = clock();
  try {
    return work.apply(this, given);
  } finally {
    within = false;
    const took = clock() - began;
    if (now) now.work += took;
    if (now && reads) now.read += took;
  }
};

JSON.stringify = timed(JSON.stringify);
JSON.parse = timed((...given) => {
  const found = parse(...given);
  if (found && typeof found === "object" && "per_second" in found && "view" in found) stepped(found);
  return found;
});
MessagePort.prototype.postMessage = timed(post);
const tells = self.postMessage.bind(self);
self.postMessage = timed((message, ...more) => {
  tells(message, ...more);
  if (message.type === "view" && now) now.whole = clock();
});

/** What a step of LeafPeek's gave. The view is whole when it waits for nobody any more; a late plugin brings it once more. */
function stepped({ view, waits }) {
  if (now && waits) now.waited = true;
  if (now && !waits && (view !== null || now.whole === null)) now.whole = clock();
  if (now && !waits && view !== null) now.views += 1;
  if (now && firstView === null && view !== null) { // a view from before the first picture shows nothing that was read
    const drawn = new Map(parse(view).plugins.map(({ name, data }) => [name, data]));
    if (run.names.every((name) => drawn.get(name))) firstView = performance.timeOrigin + clock();
  }
}

// What a plugin says comes by its channel. Its answer to this script's own question is not for the reader.
const heard = Object.getOwnPropertyDescriptor(MessagePort.prototype, "onmessage");
Object.defineProperty(MessagePort.prototype, "onmessage", {
  ...heard,
  set(hears) {
    if (hears === null) ports.delete(this);
    else ports.add(this);
    const its = hears && timed(hears);
    heard.set.call(this, its && function (event) {
      if (typeof event.data === "string" && event.data.startsWith("MEASURED")) asks?.(parse(event.data.slice(8)));
      else its.call(this, event);
    });
  },
});

/** Asks each plugin's worker for the times that it noted (gate-parts.mjs). */
async function ofPlugins() {
  const found = [];
  for (const port of [...ports]) found.push(await new Promise((settle) => { asks = settle; post.call(port, "MEASURE"); }));
  return found;
}

async function decoded({ address, number }) {
  const answer = await fetch(beside(address), { cache: "no-store" });
  if (!answer.ok) throw new Error(`picture ${number} could not be read (${answer.status})`);
  const map = await createImageBitmap(await answer.blob()), frame = new VideoFrame(map, { timestamp: number * TURN * 1000 });
  map.close();
  const width = frame.displayWidth;
  // The reader's first question about a picture is how wide it is. That is when its look begins
  Object.defineProperty(frame, "displayWidth", { get() {
    if (now?.number !== number) {
      looks.push(now = { number, began: clock(), work: 0, read: 0, whole: null, waited: false, views: 0 });
      next?.();
    }
    return width;
  } });
  return frame;
}

let next = null;
const until = (moment) => new Promise((settle) => setTimeout(settle, Math.max(0, moment - clock())));

/** Gives the pictures one after the other, each a turn after the look at the last one began, so that every run looks at the same ones. */
async function play(into) {
  const waiting = [];
  const more = () => { while (waiting.length < AHEAD && more.at < run.pictures.length) { const one = decoded({ address: run.pictures[more.at], number: more.at }); one.catch(() => {}); more.at += 1; waiting.push(one); } };
  more.at = 0;
  more();
  while (waiting.length > 0) {
    const frame = await waiting.shift(), begun = new Promise((settle) => (next = settle));
    into.enqueue(frame);
    more();
    await begun;
    await until(now.began + TURN + 5); // a little more than the reader's own turn, so that it never waits for that
  }
  const plugins = await ofPlugins();
  channel.postMessage({ looks, plugins, firstView, ways: [...ways] });
}

// LeafPeek says in its console by which way it gets the pixels. Two runs can only be compared when it is the same
const ways = new Set(), says = console.log;
console.log = (...words) => {
  const way = /pictures \((.*?)\) by "(\w+)"/.exec(String(words[0]));
  if (way) ways.add(`${way[1]}: ${way[2]}`);
  says.apply(console, words);
};

const { rust } = await import("./lib/reader/rust.js"), { work } = await import("./lib/reader/work.js");
work(async (loading) => {
  const program = await rust(loading, await Promise.all(run.plugins.map(async (name) => (await fetch(beside(name), { cache: "no-store" })).text())));
  const make = (checking) => Object.fromEntries(Object.entries(program.make(checking)).map(([name, one]) => [name, timed(one, READS.has(name))]));
  return { ...program, make };
});
// The shared window is this script's own pictures. What the page hands over only tells that the share has begun
const hears = self.onmessage;
self.onmessage = (event) => {
  if (event.data.type !== "share") return hears.call(self, event);
  const pictures = new ReadableStream({ start: (into) => void play(into).catch((error) => channel.postMessage({ failed: String(error?.stack ?? error) })) }, { highWaterMark: Infinity });
  hears.call(self, { data: { ...event.data, pictures } });
};
for (const data of early.splice(0)) self.onmessage({ data });
