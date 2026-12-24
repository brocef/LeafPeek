// One reader of LeafPeek takes a player's data over from another, for tests/test_kept_in_browser.py. The readers are whole, each with Python in a worker of its own.
import { BrowserReader } from "/lib/reader/index.js";

const LIMIT = 60_000; // milliseconds, in which Python loads too
const { version } = await (await fetch("/visit.json")).json();
const notes = [], heard = new Set();
const channel = new BroadcastChannel("notes");
channel.onmessage = ({ data }) => { notes.push(data); heard.forEach((listener) => listener(data)); };
/** Settles at the next note of this kind. */
const noted = (what) => new Promise((done) => heard.add(function listener(note) { if (note.what === what) { heard.delete(listener); done(); } }));

/** Settles once `found` gives something, asked after each change of the reader. */
function until(reader, found) {
  return new Promise((done, fail) => {
    const look = () => { const what = found(reader.current()); if (what) { stop(); clearTimeout(late); done(what); } };
    const stop = reader.subscribe(look);
    const late = setTimeout(() => { stop(); fail(new Error(`${found} waited in vain: ${JSON.stringify(reader.current())}`)); }, LIMIT);
    look();
  });
}
const made = (options) => new BrowserReader(`/reader/${version}/noting-worker.js`, { keep: "a-made-up-part", ...options });
const ready = (reader) => until(reader, ({ stage }) => stage === "ready");
const ended = (reader) => until(reader, ({ stage }) => stage === "ended");
const loaded = (reader) => until(reader, ({ loading }) => loading === "leafpeek");
const set = (reader, value) => reader.connection.send({ type: "setting", owner: "market_analyzer", name: "lookback_days", value });
/** The setting, as the reader's newest view has it. The page gets a view only once a share was handed over, so an empty one is. */
async function days(reader) {
  const stream = new ReadableStream();
  void reader.read({ pictures: stream, browser: "a test", ended: Promise.resolve("page"), stop() {} });
  const look = () => reader.connection.current().view?.plugins.find(({ name }) => name === "market_analyzer")?.settings.lookback_days;
  return look() ?? new Promise((done) => { const stop = reader.connection.subscribe(() => { if (look() !== undefined) { stop(); done(look()); } }); });
}

try {
  const seen = {};
  const first = made();
  await ready(first);
  const second = made({ waits: true });
  await loaded(second);
  seen.before = [first.current().leaving, second.current().keeping.state];
  await set(first, 15); // a moment before
  second.take();
  await ended(first);
  await ready(second);
  seen.taken = [first.current().leaving, await days(second)];

  await set(second, 16);
  const two = [made({ waits: true }), made({ waits: true })];
  await Promise.all(two.map(loaded));
  two.forEach((one) => one.take());
  const loser = await Promise.any(two.map(async (one) => { await until(one, ({ keeping }) => keeping.state === "elsewhere"); return one; }));
  loser.end();
  const winner = two.find((one) => one !== loser);
  await ready(winner);
  seen.atOnce = await days(winner);

  // The next one stands in line, and the one that has the data is killed as soon as a save begins.
  const third = made();
  const saves = noted("saves");
  await set(winner, 17);
  await saves;
  winner.end();
  await ready(third);
  seen.afterAKill = await days(third);
  await third.finish();

  // One that is asked while it still loads has nothing to save, and goes at once.
  const last = made({ waits: true });
  await loaded(last);
  const got = noted("got"), loads = made();
  await got;
  last.take();
  await ended(loads);
  await ready(last);
  seen.whileLoading = [loads.current().leaving, await days(last) === seen.afterAKill];
  await last.finish();
  await fetch("/told", { method: "POST", body: JSON.stringify({ seen, notes }) });
} catch (error) {
  await fetch("/failed", { method: "POST", body: JSON.stringify(String(error?.stack ?? error)) });
}
