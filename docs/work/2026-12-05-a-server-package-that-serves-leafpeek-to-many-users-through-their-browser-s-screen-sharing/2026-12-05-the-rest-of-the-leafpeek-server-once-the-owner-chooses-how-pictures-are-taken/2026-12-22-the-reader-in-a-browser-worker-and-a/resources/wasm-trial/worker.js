// LeafPeek in the browser: Python on WebAssembly, the host and its plugins, in one dedicated worker.
// From the page: {start}, {follow}, {send}, {rows}. To the page: {progress}, {ready}, {view}, {answer}, {numbers}, {problem}, {ended}, {rows}, {report}, {failed}, {overlay}.
import { report } from "/trial/report.js";
import { titleBar } from "/trial/title-bar.js";

const PACE = 500;        // milliseconds between two pictures, or 1.5 times the usual reading time when that is longer
const EARLY = 20;        // a picture that comes this much before its time is taken: pictures come about every 100 ms
const LEFT_OVER = 150;   // a picture that waits this long past its time is taken without a newer one: the shared window stopped changing
const QUIET = 1000;      // without a new picture for this long, the last one is given again, and the host makes its step
const SAVE_EVERY = 5000; // between two saves into the browser's store
const RECENT = 60;       // pictures behind the median and the slowest time
const FOLDER = "/leafpeek-trial";

let py, reader, readPicture;
let failed = false;
const rows = [];         // for each picture: when, reading, everything, gap, again, hidden
let hidden = false;
let barByHand = null;    // rows, from `--title-bar`
let share = null;        // what is followed now
let lastGiven = 0;       // when the host was last given a picture or a step
let savedAt = 0, unsaved = false;
let saving = 0;          // milliseconds spent on saving since the last picture

/** The same small calculation each time. When it takes much longer than usual, the computer or the browser gives this worker less of the processor. */
function yardstick() {
  const began = performance.now();
  let sum = 0;
  for (let i = 0; i < 300_000; i++) sum = (sum * 31 + i) | 0;
  yardstick.kept = sum; // so that the loop is not left out as useless
  return performance.now() - began;
}

// Python runs one call at a time by itself; saving does not, so everything that touches Python or its files waits its turn here.
let turns = Promise.resolve();
const turn = (work) => {
  const mine = turns.then(work);
  turns = mine.catch(() => {});
  return mine;
};
const fail = (error) => {
  if (failed) return;
  failed = true;
  const last = share;
  share = null; // so that its end is not told as the end of the sharing
  end(last);
  console.error(error); // the whole of it; the page gets its last line, which in a Python error says what it was
  postMessage({ failed: String(error?.message ?? error).split("\n    at ")[0].trim().split("\n").at(-1) });
};
const say = (text) => postMessage({ progress: text });
const median = (list) => [...list].sort((a, b) => a - b)[Math.floor(list.length / 2)];

async function bytes(address) {
  const answer = await fetch(address);
  if (!answer.ok) throw new Error(`${address} could not be loaded (${answer.status})`);
  return new Uint8Array(await answer.arrayBuffer());
}

const sync = (load) => new Promise((yes, no) => py.FS.syncfs(load, (error) => (error ? no(error) : yes())));

async function save() {
  if (!unsaved) return;
  unsaved = false;
  savedAt = performance.now();
  try {
    await sync(false);
    postMessage({ saved: true });
  } catch (error) {
    unsaved = true;
    postMessage({ saved: false, why: String(error?.message ?? error) });
  }
  saving += performance.now() - savedAt;
}

async function start({ python, browser, titleBar: rows }) {
  barByHand = rows;
  const began = performance.now();
  say("Loading Python…");
  const { loadPyodide } = await import(python + "pyodide.mjs");
  py = await loadPyodide({ indexURL: python, packageBaseUrl: location.origin + python, stderr: (line) => console.warn(line) });
  say("Loading NumPy and OpenCV…");
  await py.loadPackage(["numpy", "opencv-python", "pyyaml"], { messageCallback() {}, errorCallback(text) { throw new Error(text); } });
  say("Loading LeafPeek…");
  py.unpackArchive(await bytes("/trial/leafpeek.zip"), "zip", { extractDir: "/lp" });
  py.FS.mkdir(FOLDER);
  py.FS.mount(py.FS.filesystems.IDBFS, {}, FOLDER);
  await sync(true);
  py.runPython("import sys; sys.path.insert(0, '/lp'); import reader");
  const module = py.pyimport("reader");
  reader = module.Reader(FOLDER);
  reader.shared_from(browser);
  readPicture = py.runPython("lambda reader, data, w, h: reader.picture(data.to_bytes(), w, h)");
  unsaved = true;
  tell(JSON.parse(reader.step()));
  setInterval(quiet, QUIET / 4);
  postMessage({ ready: JSON.parse(module.versions()), ms: Math.round(performance.now() - began) });
}

/** Passes on what a step gave. */
function tell(found) {
  lastGiven = performance.now();
  unsaved = true;
  if (found.view === null) return;
  newestView = found.view;
  postMessage({ view: found.view });
  pass(share);
}

/** While no new picture comes: the last one again, or a step without one, so that messages, ages and notices go on. Then it is time to save, if it is. */
function quiet() {
  if (failed) return;
  const now = performance.now();
  if (now - lastGiven >= QUIET && !share?.reading) {
    turn(() => {
      if (performance.now() - lastGiven < QUIET) return; // a picture came meanwhile
      const again = share !== null && share.taken > 0;
      tell(JSON.parse(again ? reader.again() : reader.step()));
      if (again) numbers(true);
    }).catch(fail);
  }
  if (now - savedAt >= SAVE_EVERY) turn(save).catch(fail);
  if (share?.overlay && now - share.overlay.passedAt >= QUIET) pass(share); // also an unchanged one: silence means that the reader is gone
  if (share?.overlay && !share.overlay.listening && now - share.overlay.heardAt >= QUIET) listen(share);
}

// With `--overlay` only: the values go to the program on this computer that draws them on the game, and what is clicked there comes back. No picture goes there.
let newestView = null;
const overlayAsks = async (one, what, body = "") => {
  const answer = await fetch(one.address + what, { method: "POST", body, keepalive: what === "end" });
  if (!answer.ok) return { state: "closed", messages: [] }; // the program was started anew: its page must be loaded anew too
  return answer.json();
};

async function openOverlay(mine, address) {
  const one = { address, open: false, busy: false, listening: false, passedAt: 0, heardAt: 0 };
  mine.overlay = one;
  try {
    one.open = (await overlayAsks(one, "start")).state === "running";
  } catch {
    one.open = false;
  }
  if (share !== mine) closeOverlay(mine, true); // the share ended meanwhile
  else if (!one.open) lostOverlay(one);
  else pass(mine);
}

/** The newest view, one at a time: while one is on its way, newer ones replace each other. Nothing before the first picture of this share, or old values would be drawn. */
async function pass(mine) {
  const one = mine?.overlay;
  if (!one?.open || one.busy || !mine.taken || newestView === null) return;
  one.busy = true;
  one.passedAt = performance.now();
  const view = newestView;
  let given = true;
  try {
    if ((await overlayAsks(one, "view", view)).state === "closed") lostOverlay(one);
  } catch {
    given = false; // the program does not answer; the next try is a second later
  }
  one.busy = false;
  if (given && newestView !== view) pass(mine);
}

async function listen(mine) {
  const one = mine.overlay;
  if (!one.open || one.listening) return;
  one.listening = true;
  try {
    while (one.open) {
      const { state, messages } = await overlayAsks(one, "messages");
      for (const message of messages) turn(() => {
        if (JSON.parse(reader.send(JSON.stringify(message))).taken) tell(JSON.parse(reader.step()));
      }).catch(fail);
      if (state === "closed") lostOverlay(one);
    }
  } catch {
    // tried again a second later
  }
  one.heardAt = performance.now();
  one.listening = false;
}

function lostOverlay(one) {
  if (one.open === null) return;
  one.open = null;
  postMessage({ overlay: "closed" });
}

function closeOverlay(mine, always = false) {
  const one = mine?.overlay;
  if (!one || (!one.open && !always)) return;
  one.open = null;
  overlayAsks(one, "end").catch(() => {});
}

// Every picture that the browser gives is taken from the stream at once and only the newest is kept; the reader gets one at the pace. The pace comes from
// the arriving pictures. The one timer here is for the last picture before the shared window stops changing.
async function follow(readable, overlay) {
  end(share);
  const mine = (share = { frames: readable.getReader(), newest: null, lastTaken: -Infinity, taken: 0, reading: false, timer: null, overlay: null });
  if (overlay) openOverlay(mine, overlay);
  let why = null;
  try {
    for (;;) {
      const { value: frame, done } = await mine.frames.read();
      if (done || share !== mine) {
        frame?.close();
        break;
      }
      mine.newest?.close();
      mine.newest = frame;
      clearTimeout(mine.timer);
      const left = mine.lastTaken + pace() - performance.now();
      if (left <= EARLY) take(mine);
      else mine.timer = setTimeout(take, left + LEFT_OVER, mine);
    }
  } catch (error) {
    why = String(error?.message ?? error);
  }
  if (share !== mine) return; // another share took its place
  end(mine);
  share = null;
  postMessage({ ended: true, why });
  turn(save).catch(fail);
}

function end(one) {
  if (!one) return;
  closeOverlay(one);
  clearTimeout(one.timer);
  one.newest?.close();
  one.newest = null;
  one.frames.cancel().catch(() => {});
}

const pace = () => Math.max(PACE, 1.5 * (median(rows.slice(-5).map((row) => row.whole)) ?? 0));

let canvas = null, context = null;
function take(mine) {
  if (mine.reading || !mine.newest || failed) return;
  mine.reading = true;
  turn(() => {
    const frame = mine.newest;
    if (!frame || share !== mine) return;
    mine.newest = null;
    const before = yardstick(), heap = py._module.HEAPU8.length;
    const began = performance.now(), gap = mine.taken ? began - mine.lastTaken : null;
    mine.lastTaken = began;
    let data;
    const width = frame.displayWidth, height = frame.displayHeight, bar = titleBar(width, height, barByHand);
    try {
      if (canvas?.width !== width || canvas?.height !== height) {
        canvas = new OffscreenCanvas(width, height);
        context = canvas.getContext("2d", { willReadFrequently: true, colorSpace: "srgb" });
      }
      context.drawImage(frame, 0, 0);
      data = context.getImageData(0, bar.rows, width, height - bar.rows).data; // the game alone, so that places in it are places in the game
    } catch (error) { // one picture that cannot be fetched ends nothing
      postMessage({ problem: `A picture could not be fetched from the browser: ${error.message}` });
      return;
    } finally {
      frame.close();
    }
    const fetch = performance.now() - began;
    const found = JSON.parse(readPicture(reader, data, width, height - bar.rows));
    mine.taken += 1;
    const whole = performance.now() - began;
    rows.push({ at: began, clock: new Date().toTimeString().slice(0, 8), fetch, read: found.ms, plugins: found.plugins, gc: found.gc, whole, before, after: yardstick(), saving, gap, hidden, size: `${width}×${height}`, bar: bar.rows, known: bar.known, scale: found.scale, heap: py._module.HEAPU8.length, grew: py._module.HEAPU8.length - heap });
    saving = 0;
    tell(found);
    postMessage({ problem: found.problem });
    numbers(false);
  }).catch(fail).finally(() => (mine.reading = false));
}

/** What the strip shows. */
function numbers(still) {
  const now = performance.now(), last = rows.slice(-RECENT), recent = rows.filter((row) => row.at > now - 10_000);
  const since = recent.length > 1 ? (recent.at(-1).at - recent[0].at) / 1000 : 0;
  postMessage({ numbers: { count: rows.length, perSecond: since ? (recent.length - 1) / since : null, median: median(last.map((r) => r.read)),
    slowest: Math.max(...last.map((r) => r.read)), size: rows.at(-1)?.size, bar: rows.at(-1)?.bar, known: rows.at(-1)?.known, scale: recent.findLast((row) => row.scale !== null)?.scale ?? null, still } });
}

/** For tests, and for a developer at the console of this worker: runs Python between two pictures and gives what it gives. `trial` is the reader. */
globalThis.trialPython = (code) => turn(() => {
  py.globals.set("trial", reader);
  return py.runPython(code);
});

onmessage = ({ data: message }) => {
  if (message.start) turn(() => start(message.start)).catch(fail);
  else if (message.follow) turn(() => reader.shared_from(message.browser)).then(() => follow(message.follow, message.overlay)).catch(fail);
  else if (message.send !== undefined) {
    turn(() => {
      const answer = JSON.parse(reader.send(message.send));
      postMessage({ answer: message.ask, ...answer });
      if (answer.taken) tell(JSON.parse(reader.step()));
    }).catch(fail);
  } else if (message.hidden !== undefined) hidden = message.hidden;
  else if (message.rows) postMessage({ rows });
  else if (message.report) postMessage({ report: report(rows) });
};
