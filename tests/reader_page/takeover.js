// One reader of LeafPeek takes a player's data over from another, for tests/test_kept_in_browser.py. The readers are whole, each with Python in a worker of its own.
import { BrowserReader } from "/lib/reader/index.js";

const LIMIT = 60_000; // milliseconds, in which Python loads too
const PART = "a-made-up-part", LOCK = `leafpeek:${PART}`; // the names of the locks are those of web/library/src/reader/hold.ts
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
const made = (options) => new BrowserReader(`/reader/${version}/noting-worker.js`, { keep: PART, ...options });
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
/** Two readers that have loaded, and wait to take over. */
async function pair() {
  const two = [made({ waits: true }), made({ waits: true })];
  await Promise.all(two.map(loaded));
  return two;
}

/** Of two that both asked, one is left with the data: gives that one, and how the other one gave way, what the setting is now, and how many hold the data.
 * One that asks while the other one still waits for its answer stands in line, and is ended here. One that asks when the other one has the data already gets them from it, and that one ends by itself. */
async function oneIsLeft(two) {
  const gaveWay = ({ stage, leaving, keeping }) => stage === "ended" ? (leaving ? "gave them on" : "ended") : keeping.state === "elsewhere" && "stood in line";
  const [loser, how] = await Promise.any(two.map(async (one) => [one, await until(one, gaveWay)]));
  loser.end();
  const winner = two.find((one) => one !== loser);
  await ready(winner);
  const setting = await days(winner), { held } = await navigator.locks.query();
  return [winner, [how, setting, held.filter(({ name }) => name === LOCK).length]];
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

  // Two ask at once. Which of the two orders below comes of it is up to the browser, and to how fast the readers are.
  let two = await pair(), winner;
  await set(second, 16);
  two.forEach((one) => one.take());
  [winner, seen.atOnce] = await oneIsLeft(two);

  // The other one asks while the first one still waits: this page stands in line before both, and keeps the lock until the other one has said that it stands in line.
  two = await pair();
  await set(winner, 17);
  let letGo;
  const pageHasIt = new Promise((has) => void navigator.locks.request(LOCK, () => { has(); return new Promise((over) => (letGo = over)); }));
  await navigator.locks.query(); // answered after the request was put in line
  two[0].take();
  await pageHasIt; // so the first one has asked, and was given what is saved
  two[1].take();
  await until(two[1], ({ keeping }) => keeping.state === "elsewhere");
  letGo();
  [winner, seen.whileTheFirstWaits] = await oneIsLeft(two);

  // The other one asks as soon as the first one has the data, and has ended its asking.
  two = await pair();
  await set(winner, 18);
  two[0].take();
  await until(two[0], ({ keeping }) => ["opening", "on"].includes(keeping.state));
  await navigator.locks.request(`leafpeek-asks:${PART}`, () => undefined);
  two[1].take();
  [winner, seen.onceTheFirstHasThem] = await oneIsLeft(two);

  // The next one stands in line, and the one that has the data is killed as soon as a save begins.
  const third = made();
  const saves = noted("saves");
  await set(winner, 19);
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
