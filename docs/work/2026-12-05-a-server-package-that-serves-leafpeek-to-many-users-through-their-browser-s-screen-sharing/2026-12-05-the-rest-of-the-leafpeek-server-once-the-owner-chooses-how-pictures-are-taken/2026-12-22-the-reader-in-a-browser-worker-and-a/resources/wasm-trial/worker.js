// LeafPeek in the browser: Python on WebAssembly, the host and its plugins, in one dedicated worker.
// From the page: {start}, {follow}, {send}, {rows}. To the page: {progress}, {ready}, {view}, {answer}, {numbers}, {problem}, {ended}, {rows}, {failed}.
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
let share = null;        // what is followed now
let lastGiven = 0;       // when the host was last given a picture or a step
let savedAt = 0, unsaved = false;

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
}

async function start({ python, browser }) {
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
  if (found.view !== null) postMessage({ view: found.view });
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
}

// Every picture that the browser gives is taken from the stream at once and only the newest is kept; the reader gets one at the pace. The pace comes from
// the arriving pictures. The one timer here is for the last picture before the shared window stops changing.
async function follow(readable) {
  end(share);
  const mine = (share = { frames: readable.getReader(), newest: null, lastTaken: -Infinity, taken: 0, reading: false, timer: null });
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
    const began = performance.now(), gap = mine.taken ? began - mine.lastTaken : null;
    mine.lastTaken = began;
    let data;
    const width = frame.displayWidth, height = frame.displayHeight;
    try {
      if (canvas?.width !== width || canvas?.height !== height) {
        canvas = new OffscreenCanvas(width, height);
        context = canvas.getContext("2d", { willReadFrequently: true, colorSpace: "srgb" });
      }
      context.drawImage(frame, 0, 0);
      data = context.getImageData(0, 0, width, height).data;
    } catch (error) { // one picture that cannot be fetched ends nothing
      postMessage({ problem: `A picture could not be fetched from the browser: ${error.message}` });
      return;
    } finally {
      frame.close();
    }
    const found = JSON.parse(readPicture(reader, data, width, height));
    mine.taken += 1;
    rows.push({ at: began, read: found.ms, whole: performance.now() - began, gap, hidden, size: `${width}×${height}`, heap: py._module.HEAPU8.length });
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
    slowest: Math.max(...last.map((r) => r.read)), size: rows.at(-1)?.size, still } });
}

/** For tests, and for a developer at the console of this worker: runs Python between two pictures and gives what it gives. `trial` is the reader. */
globalThis.trialPython = (code) => turn(() => {
  py.globals.set("trial", reader);
  return py.runPython(code);
});

onmessage = ({ data: message }) => {
  if (message.start) turn(() => start(message.start)).catch(fail);
  else if (message.follow) turn(() => reader.shared_from(message.browser)).then(() => follow(message.follow)).catch(fail);
  else if (message.send !== undefined) {
    turn(() => {
      const answer = JSON.parse(reader.send(message.send));
      postMessage({ answer: message.ask, ...answer });
      if (answer.taken) tell(JSON.parse(reader.step()));
    }).catch(fail);
  } else if (message.hidden !== undefined) hidden = message.hidden;
  else if (message.rows) postMessage({ rows });
};
