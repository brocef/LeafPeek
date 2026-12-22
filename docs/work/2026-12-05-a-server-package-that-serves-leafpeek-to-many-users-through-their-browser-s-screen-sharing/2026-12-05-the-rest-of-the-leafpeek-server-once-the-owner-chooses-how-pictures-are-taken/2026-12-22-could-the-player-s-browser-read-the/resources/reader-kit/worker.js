// Runs LeafPeek's reader in Pyodide, in a worker. `start`, `pictures` and `live` are the page's three questions.
import { loadPyodide } from "/py/pyodide.mjs";
const began = performance.now(), took = {}; let py, last = began;
const mark = (name) => { const now = performance.now(); took[name] = Math.round(now - last); last = now; };
const bytes = async (address) => { const r = await fetch(address); if (!r.ok) throw new Error(`${address}: ${r.status}`); return new Uint8Array(await r.arrayBuffer()); };
const heap = () => Math.round(py._module.HEAPU8.length / 1e6);

async function start() {
  py = await loadPyodide({ indexURL: "/py/", packageBaseUrl: location.origin + "/py/" }); mark("python");
  await py.loadPackage(["numpy", "opencv-python", "pyyaml"], { messageCallback() {}, errorCallback(e) { throw new Error(e); } }); mark("packages");
  py.unpackArchive(await bytes("/leafpeek.zip"), "zip", { extractDir: "/lp" }); py.FS.writeFile("/lp/reading.py", await bytes("/reading.py"));
  py.runPython("import sys; sys.path.insert(0, '/lp'); import json, reading"); mark("leafpeek");
  return { took, total: Math.round(performance.now() - began), versions: JSON.parse(py.runPython("json.dumps(reading.versions())")) };
}

async function pictures({ computer, count }) {
  py.globals.set("computer", computer); py.runPython("s = reading.Session(computer)");
  const read = py.runPython("lambda b: json.dumps(s.picture(b.to_bytes()))"), rows = [];
  for (let i = 0; i < count; i++) rows.push(JSON.parse(read(await bytes(`/picture/${i}`))));
  read.destroy(); return { rows, heap: heap() };
}

// The shared window sets the pace: every half second one of its pictures is fetched. What is then read is a kept picture, so that the work is that of real play
// whatever size the shared window has.
let phase = "visible", phases = {}, finish;
async function live({ readable, computer, count }) {
  py.globals.set("computer", computer); py.runPython("s = reading.Session(computer); kept = []");
  const keep = py.runPython("lambda b: kept.append(reading.unpacked(b.to_bytes()))"); for (let i = 0; i < count; i++) keep(await bytes(`/picture/${i}`));
  const take = py.runPython(`
def take(data, w, h, i):
    reading.cv2.cvtColor(reading.np.frombuffer(data.to_bytes(), reading.np.uint8).reshape(h, w, 4), reading.cv2.COLOR_RGBA2BGR)
    return s.read(kept[i % len(kept)])
take`);
  const reader = readable.getReader(); let last = -1e9, before = performance.now(), n = 0, canvas, context;
  let tick = performance.now(); setInterval(() => { const now = performance.now(); (phases[phase] ??= made()).timers.push(now - tick); tick = now; }, 500);
  for (;;) {
    const { value: frame, done } = await reader.read(); if (done) { finish?.({ error: "the shared window ended" }); return; }
    const now = performance.now(), here = (phases[phase] ??= made()); here.frames++; here.waits.push(now - before); before = now;
    if (now - last < 480) { frame.close(); continue; }
    const w = frame.displayWidth, h = frame.displayHeight; if (canvas?.width !== w || canvas?.height !== h) { canvas = new OffscreenCanvas(w, h); context = canvas.getContext("2d", { willReadFrequently: true, colorSpace: "srgb" }); }
    context.drawImage(frame, 0, 0); frame.close(); const data = context.getImageData(0, 0, w, h).data, read = take(data, w, h, n++);
    if (last > 0) here.gaps.push(now - last); last = now; here.read.push(read); here.all.push(performance.now() - now); here.size = [w, h]; here.heap = heap();
    if (here.until && now >= here.until) { here.until = 0; finish?.({ done: phase }); }
  }
}
// `--play`: what is read is the followed picture itself. Each answer goes to the page alone.
async function play({ readable, computer }) {
  py.globals.set("computer", computer);
  const take = py.runPython(`
s = reading.Session(computer)
def take(data, w, h):
    return json.dumps(s.play(reading.cv2.cvtColor(reading.np.frombuffer(data.to_bytes(), reading.np.uint8).reshape(h, w, 4), reading.cv2.COLOR_RGBA2BGR)))
take`);
  const reader = readable.getReader(); let last = 0, before = performance.now(), frames = 0, wait = 0, canvas, context;
  for (;;) {
    const { value: frame, done } = await reader.read(); if (done) return;
    const now = performance.now(); frames++; wait = Math.max(wait, now - before); before = now;
    if (last && now - last < 480) { frame.close(); continue; }
    const w = frame.displayWidth, h = frame.displayHeight; if (canvas?.width !== w || canvas?.height !== h) { canvas = new OffscreenCanvas(w, h); context = canvas.getContext("2d", { willReadFrequently: true, colorSpace: "srgb" }); }
    context.drawImage(frame, 0, 0); frame.close(); const found = JSON.parse(take(context.getImageData(0, 0, w, h).data, w, h));
    before = performance.now(); postMessage({ seen: { ...found, all: before - now, gap: last ? now - last : 0, size: [w, h], frames, wait, heap: heap() } }); last = now; wait = 0;
  }
}
const made = () => ({ frames: 0, waits: [], gaps: [], read: [], all: [], timers: [] });
const summary = (v) => { const s = [...v].sort((a, b) => a - b), at = (q) => Math.round(s[Math.min(s.length - 1, Math.floor(q * s.length))]); return s.length ? { median: at(.5), p95: at(.95), most: at(1), count: s.length } : null; };

onmessage = async ({ data: m }) => { const answer = (a) => postMessage(a); try {
  if (m.ask === "start") answer(await start());
  if (m.ask === "pictures") answer(await pictures(m));
  if (m.ask === "live") { live(m).catch((e) => finish?.({ error: String(e.stack ?? e) })); answer({ ok: true }); }
  if (m.ask === "play") { play(m).catch((e) => postMessage({ failed: String(e.stack ?? e).slice(-500) })); answer({ ok: true }); }
  if (m.ask === "phase") { finish = answer; phase = m.name; phases[phase] = made(); phases[phase].until = performance.now() + m.seconds * 1000; }  // answered by the first picture after that time
  if (m.ask === "phases") answer(Object.fromEntries(Object.entries(phases).map(([name, p]) => [name, { pictures: p.read.length, "a second": +(p.gaps.length / (p.gaps.reduce((a, b) => a + b, 0) / 1000)).toFixed(2), "frames that came": p.frames, "gap ms": summary(p.gaps), "read ms": summary(p.read), "whole ms": summary(p.all), "wait for a frame ms": summary(p.waits), "half-second timer ms": summary(p.timers), size: p.size, "python memory MB": p.heap }])));
} catch (e) { answer({ error: String(e.stack ?? e) }); } };
