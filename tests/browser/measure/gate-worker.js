// The reader's worker for gate.mjs: LeafPeek's whole reader as it is given out, with a clock around it. It plays recorded pictures in the place of a shared window, and notes for each picture how long LeafPeek worked and when its view was whole.
//
// Nothing in LeafPeek is made for it. What is timed are the browser's own functions by which the reader's worker gets and gives everything (messages, JSON), and the calls of LeafPeek's program. A call within another one counts once: for its own kind of work, and not for the outer one's.
const clock = performance.now.bind(performance), post = MessagePort.prototype.postMessage, parse = JSON.parse;
const beside = (name) => new URL(name, location.href), channel = new BroadcastChannel("gate");
const AHEAD = 3; // pictures that are decoded beforehand

// What the page says while this still loads would be lost
const early = [];
self.onmessage = ({ data }) => early.push(data);

const looks = [], ports = new Map(); // to each plugin, with who waits for its times
const run = await (await fetch(beside("run.json"), { cache: "no-store" })).json();
const TURN = 1000 / run.pace; // milliseconds from one picture to the next
let now = null, running = null, firstView = null, finished = null, started = 0, alone = 0;

/** The calls that hand LeafPeek a picture. In them it reads the picture, and its plugins in Rust work. */
const READS = new Set(["picture", "copied", "as_it_is"]);

/** What a plugin's answer had LeafPeek do. The one for which the view waited last has it make the view too, in the same call. */
const afterAnswer = (step) => (step && !/^\{"view": ?null/.test(step) ? "view" : "heard");

/** The same function, whose time counts as LeafPeek's own work for the picture of the moment.
 * @param kind of work (KINDS in gate-parts.mjs), or what finds it from what the function gave */
const timed = (work, kind) => function (...given) {
  const outer = running, own = running = { inner: 0 }, began = clock();
  let found;
  try {
    return found = work.apply(this, given);
  } finally {
    const took = clock() - began;
    running = outer;
    if (outer) outer.inner += took;
    if (now) {
      const its = now.kinds[typeof kind === "function" ? kind(found) : kind] ??= { took: 0, calls: 0 };
      its.took += took - own.inner;
      its.calls += 1;
      if (!outer) now.work += took;
    }
  }
};

JSON.stringify = timed(JSON.stringify, "texts");
JSON.parse = timed((...given) => {
  const found = parse(...given);
  if (found && typeof found === "object" && "per_second" in found && "view" in found) stepped(found);
  return found;
}, "texts");
// Texts are for a plugin. All else is the question whether its guard lives, once a second, which a guard without a plugin is asked too
const sends = timed(post, "sent"), questions = timed(post, "lives");
MessagePort.prototype.postMessage = function (message, ...more) {
  if (typeof message !== "string") return questions.call(this, message, ...more);
  if (!ports.has(this)) ports.set(this, null);
  const time = /^\{"type": ?"state", ?"time": ?([\d.]+)/.exec(message)?.[1];
  if (time) lastTime = Number(time);
  return sends.call(this, message, ...more);
};
// By which channel a plugin is reached: the reader keeps one end and hands out the other
const otherEnd = new Map(), Channel = MessageChannel;
self.MessageChannel = class extends Channel {
  constructor() {
    super();
    otherEnd.set(this.port1, this.port2).set(this.port2, this.port1);
  }
};
/** The channels of the plugin that runs in every run and is not measured (BEGINS in gate-parts.mjs). */
const unmeasured = new Set();
const tells = self.postMessage.bind(self);
self.postMessage = timed((message, ...more) => {
  if (message.type === "start_plugin" && message.handed.plugin && message.handed.plugin.given.name === run.beside) unmeasured.add(otherEnd.get(message.port));
  tells(message, ...more);
  if (message.type === "start_plugin" && message.handed.plugin) started += 1;
  else if (message.type === "start_plugin") alone += 1;
  if (message.type === "view" && now) now.whole = clock();
}, "page");

/** What a step of LeafPeek's gave. The view is whole when it waits for nobody any more; a late plugin brings it once more. */
function stepped({ view, waits }) {
  if (now) now.waits = Boolean(waits);
  if (now && !waits && (view !== null || now.whole === null)) now.whole = clock();
  if (now && !waits && view !== null) now.views += 1;
  if (now && firstView === null && view !== null) { // a view from before the first picture shows nothing that was read
    const drawn = new Map(parse(view).plugins.map(({ name, data, panel, shapes }) => [name, Boolean(data) || panel?.length > 0 || shapes?.length > 0]));
    if ([...run.names, ...(run.beside ? [run.beside] : [])].every((name) => drawn.get(name))) firstView = performance.timeOrigin + clock();
  }
  if (now && !waits) finished?.();
}

// What a plugin says comes by its channel. Its answer to this script's own question is not for the reader.
const heard = Object.getOwnPropertyDescriptor(MessagePort.prototype, "onmessage");
Object.defineProperty(MessagePort.prototype, "onmessage", {
  ...heard,
  set(hears) {
    if (hears === null) { // it was ended, and answers no more
      ports.get(this)?.([]);
      ports.delete(this);
    }
    const its = hears && timed(hears, "heard"), lives = hears && timed(hears, "lives");
    heard.set.call(this, its && function (event) {
      if (typeof event.data === "string" && event.data.startsWith("MEASURED")) ports.get(this)?.(parse(event.data.slice(8)));
      else (typeof event.data === "string" ? its : lives).call(this, event);
    });
  },
});

/** The time of the last state that a plugin got. */
let lastTime = 0;

/** Tells the plugins all that is picked up in a long session, at once: LeafPeek itself knows nothing of it, and a plugin draws nothing for an event. */
function aLongSession({ many, kinds }) {
  for (const port of ports.keys()) {
    for (let at = 0; at < many; at += 1) {
      const { name, category, id } = kinds[at % kinds.length];
      post.call(port, JSON.stringify({ type: "event", event: { kind: "item_gained", stint: 1, time: lastTime, sequence: 1_000_000 + at, data: { item: name, count: 1, category, id } } }));
    }
  }
}

/** Asks each measured plugin's worker for the times that it noted since the last time (gate-parts.mjs). */
async function ofPlugins() {
  const found = [];
  for (const port of [...ports.keys()]) if (ports.has(port) && !unmeasured.has(port)) found.push(await new Promise((settle) => { ports.set(port, settle); post.call(port, "MEASURE"); }));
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
      looks.push(now = { number, began: clock(), work: 0, kinds: {}, whole: null, waits: false, views: 0 });
      next?.();
    }
    return width;
  } });
  return frame;
}

let next = null;
const until = (moment) => new Promise((settle) => setTimeout(settle, Math.max(0, moment - clock())));

const LAST = 700; // milliseconds. With the turn before it less than the second after which the reader looks at the last picture again
/** Until the view of the last picture is whole. When that takes too long it stays unfinished, and gate.mjs refuses the run. */
const whole = () => (now.whole !== null && !now.waits ? null : Promise.race([new Promise((settle) => (finished = settle)), until(clock() + LAST)]));

/** Gives the pictures one after the other, each a turn after the look at the last one began, so that every run looks at the same ones. */
async function play(into) {
  const waiting = [];
  const more = () => { while (waiting.length < AHEAD && more.at < run.pictures.length) { const one = decoded({ address: run.pictures[more.at], number: more.at }); one.catch(() => {}); more.at += 1; waiting.push(one); } };
  more.at = 0;
  more();
  for (let number = 0; waiting.length > 0; number += 1) {
    if (number === run.warm) { // what the plugins did for the pictures before counts as little as those do
      await whole();
      if (run.long) aLongSession(run.long);
      await ofPlugins();
    }
    const frame = await waiting.shift(), begun = new Promise((settle) => (next = settle));
    into.enqueue(frame);
    more();
    await begun;
    await until(now.began + TURN + 5); // a little more than the reader's own turn, so that it never waits for that
  }
  await whole();
  const plugins = await ofPlugins();
  channel.postMessage({ looks, plugins, started, alone, firstView, ways: [...ways] });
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
  const program = await rust(loading, await Promise.all(run.plugins.map(async (name) => (await fetch(beside(name), { cache: "no-store" })).text())), run.plugins.map((_, at) => at)); // all of them as LeafPeek's own
  const kinds = { heard: afterAnswer, view: "view", guard_answered: "lives" };
  const make = (...given) => Object.fromEntries(Object.entries(program.make(...given)).map(([name, one]) => [name, timed(one, READS.has(name) ? "reading" : kinds[name] ?? "other")]));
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
