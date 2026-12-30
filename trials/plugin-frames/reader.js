// Stands for the reader's worker: it asks the guards, holds the rule of the spec's section 7, takes files, and measures how long it was held up itself.
const now = () => performance.timeOrigin + performance.now(), STATE = JSON.stringify({ time: 1, fill: "x".repeat(35000) });
const plugins = new Map();
let rule = { every: 1000, misses: 2, hang: 10, excuse: true, stamp: "seen", stand: 0, disk: false, late: 0, probe: false };
let runs = {}, runsLate = {}; // how often so many questions in a row had no answer: as the rule counts, and when a question after a late look counts anew
let fileRan = -Infinity, pageBeats = 0, tickBefore = 0, latestTick = 0, room = null, disk = null;
const say = (event) => fetch("/say", { method: "POST", body: JSON.stringify({ at: now(), ...event }) }).catch(() => 0);

// how long the reader was held up, apart from where it stands still on purpose
let beat = performance.now(), gaps = [], worst = 0, stood = 0;
setInterval(() => {
  const time = performance.now(), gap = time - beat;
  beat = time;
  worst = Math.max(worst, gap);
  if (gap > 40) gaps.push([Math.round(now()), Math.round(gap)]);
}, 5);
const stand = (ms) => { const from = performance.now(); while (performance.now() - from < ms); stood++; beat = performance.now(); };

const run = (p) => { p.state = "starting"; p.waiting = false; p.missed = p.quiet = 0; p.port = null; p.begun = now(); postMessage({ start: p.name, plugin: p.code, limits: p.limits }); };
const halt = (p, state) => { p.state = state; if (p.port) p.port.onmessage = null; p.port = null; postMessage({ drop: p.name }); };
const live = (p) => p.state === "runs" || p.state === "starting";

/** `list`: those that ended, each with why: "silent" (the guard too), "hangs" or what the guard said. */
const ended = (list) => {
  const time = now(), files = [...plugins.values()].filter((p) => p.file && live(p));
  if (files.length) fileRan = time;
  const near = (p) => rule.excuse && (files.length > 0 || (rule.stamp === "last" ? p.answered : time) - fileRan < 60000);
  const excused = new Set(list.filter(([p, why]) => !p.file && ["silent", "hangs"].includes(why) && near(p)).map(([p]) => p));
  if (excused.size) for (const p of files) { halt(p, "stopped"); say({ stopped: p.name }); }
  for (const [p, why] of list.sort(([a], [b]) => a.file - b.file)) {
    const count = !excused.has(p) && !(p.file && why === "silent");
    if (count) p.ends = [...p.ends.filter((at) => time - at < 600000), time];
    say({ ended: p.name, why, counted: count, ends: p.ends.length, answered: p.answered, heard: p.heard });
    p.lastHeard = p.heard;
    if (p.file && (why === "silent" || p.state === "stopped")) { if (live(p)) { halt(p, "stopped"); say({ stopped: p.name }); } continue; }
    if (p.ends.length >= 5) { halt(p, "off"); say({ off: p.name }); continue; }
    run(p);
  }
};
/** Tried after the plain rule had failed: silence alone ends nothing. A new guard without a plugin is started beside the silent ones, in the same process if that still lives.
 * If it answers twice, and a silent one does not answer what was asked at the same time, that one has ended. */
let probe = null, probes = 0;
const ask = (p) => { if (!p.waiting) p.asked = now(); p.waiting = true; p.port?.postMessage({ ask: 1 }); };
const suspect = (p) => (p.state === "runs" && p.missed >= rule.misses) || (p.state === "starting" && now() - p.begun > rule.misses * rule.every);
const look = (list) => {
  if (probe && !list.length) { postMessage({ drop: "probe" }); probe.port?.close(); probe = null; return; }
  if (probe || !list.length) return;
  probe = { rounds: 0, port: null, began: now() }; probes++;
  postMessage({ start: "probe", plugin: null, limits: { room: 0 } });
};
const probed = (port) => {
  probe.port = port;
  const round = () => { for (const p of plugins.values()) if (suspect(p)) p.port?.postMessage({ ask: 1 }); port.postMessage({ ask: 1 }); };
  port.onmessage = () => {
    if (probe?.port !== port) return;
    if (++probe.rounds < 3) return round(); // the first answer may lie before any question to the others
    const list = [...plugins.values()].filter((p) => suspect(p) && (p.state === "runs" || p.begun < probe.began)).map((p) => [p, "silent"]);
    say({ probe: list.length, took: now() - probe.began });
    probe = null; port.close(); postMessage({ drop: "probe" });
    if (list.length) ended(list);
  };
  round();
};
const tick = () => {
  const time = performance.now(), list = [];
  tickBefore = latestTick; latestTick = time;
  const lateTick = rule.late && tickBefore && time - tickBefore > rule.late; // tried only if the plain rule fails: a reader that itself was late asks anew
  for (const p of plugins.values()) {
    if (p.file && live(p)) fileRan = now();
    if (p.state !== "runs") { if (!rule.probe && p.state === "starting" && now() - p.begun > 10000) list.push([p, "silent"]); continue; }
    if (tickBefore && time - tickBefore > 1500) p.late = 0; else if (p.waiting) p.late = (p.late ?? 0) + 1;
    if (lateTick) p.missed = 0; else if (p.waiting) { p.missed++; p.missedMost = Math.max(p.missedMost, p.missed); } else p.missed = 0;
    if (rule.probe) { if (!p.waiting && ++p.quiet > rule.hang) { list.push([p, "hangs"]); continue; } ask(p); continue; }
    if (p.missed >= rule.misses) { list.push([p, "silent"]); continue; }
    if (++p.quiet > rule.hang) { list.push([p, "hangs"]); continue; }
    if (!p.waiting) p.asked = now();
    p.waiting = true;
    p.port.postMessage({ ask: 1 });
  }
  if (list.length) ended(list);
  if (rule.probe) look([...plugins.values()].filter(suspect));
};
let ticking = setInterval(tick, rule.every);
setInterval(() => { for (const p of plugins.values()) if (p.state === "runs") p.port.postMessage({ text: STATE }); }, 200);

const take = (p, { file, length, bytes }) => {
  const from = performance.now(), view = new Uint8Array(bytes);
  let fine = view.length === length;
  if (file.endsWith(".sqlite3")) fine &&= String.fromCharCode(...view.subarray(0, 15)) === "SQLite format 3" && new DataView(bytes).getUint32(28) * 4096 === length;
  // one copy into the core's own memory, as a WebAssembly program needs it
  if (!room || room.buffer.byteLength < length) room = new WebAssembly.Memory({ initial: Math.ceil(length / 65536) });
  new Uint8Array(room.buffer).set(view);
  p.files++; p.bytes += length; p.wrong += !fine;
  p.taking = Math.max(p.taking, performance.now() - from);
  if (rule.disk) save(p, view);
  p.port.postMessage({ taken: length });
};
const save = async (p, view) => { // as `Keeping` does: a copy, in one transaction
  disk ??= await new Promise((ok) => { const open = indexedDB.open("files"); open.onupgradeneeded = () => open.result.createObjectStore("files"); open.onsuccess = () => ok(open.result); });
  const from = performance.now(), copy = view.slice(), change = disk.transaction("files", "readwrite", { durability: "strict" });
  change.objectStore("files").put(copy, "scans.sqlite3");
  p.putting = Math.max(p.putting, performance.now() - from);
  change.oncomplete = () => { p.saved++; p.saving = Math.max(p.saving, performance.now() - from); };
};
const heard = (p, port) => ({ data }) => {
  if (p.port !== port) return;
  if ("answer" in data) { p.wait = Math.max(p.wait, now() - p.asked); p.waiting = false; p.answered = now(); if (p.missed) runs[p.missed] = (runs[p.missed] ?? 0) + 1; if (p.late) runsLate[p.late] = (runsLate[p.late] ?? 0) + 1; p.missed = p.late = 0; return; }
  if ("ended" in data) return ended([[p, data.ended]]);
  if ("bytes" in data) return take(p, data);
  p.quiet = 0;
  if (!data.text.startsWith("draw")) return;
  p.heard = now(); p.drawings++;
  if (!p.drawn) { p.drawn = true; say({ drew: p.name, gap: p.lastHeard ? p.heard - p.lastHeard : null, start: p.heard - p.begun }); }
};
onmessage = ({ data, ports }) => {
  if (data.add === "probe") { if (probe && !probe.port) probed(ports[0]); else ports[0].close(); return; }
  if (data.add) {
    const p = plugins.get(data.add), port = ports[0];
    if (p.state !== "starting") return port.close();
    p.port = port; p.state = "runs"; p.drawn = false; p.answered = now();
    port.onmessage = heard(p, port);
  } else if (data.beat) pageBeats++;
  else say(data);
};
const commands = {
  rule: (change) => { rule = { ...rule, ...change }; clearInterval(ticking); ticking = setInterval(tick, rule.every); },
  start: ({ name, file = false, code, limits }) => {
    const old = plugins.get(name);
    const p = { name, file, code, limits: { room: 5e6, ...limits }, ends: old?.ends ?? [], files: 0, bytes: 0, wrong: 0, taking: 0, putting: 0, saving: 0, saved: 0, drawings: 0, wait: 0, missedMost: 0 };
    plugins.set(name, p);
    run(p);
  },
  /** The player stops it. */
  stop: ({ name }) => { if (plugins.get(name).file) fileRan = now(); halt(plugins.get(name), "stopped"); },
  /** Its frame is taken away and the rule is told nothing: as if the browser had ended it. */
  kill: ({ name }) => postMessage({ drop: name }),
  /** Held up by a fault of the trial's own, which the measurement has to show. */
  block: ({ ms }) => { const from = performance.now(); while (performance.now() - from < ms); },
  standing: ({ every, ms }) => { const go = () => setTimeout(() => { stand(ms); go(); }, every * (0.5 + Math.random())); go(); },
  clear: () => { gaps = []; worst = 0; runs = {}; runsLate = {}; beat = performance.now(); pageBeats = 0; for (const p of plugins.values()) Object.assign(p, { taking: 0, wait: 0, missedMost: 0 }); },
  report: ({ id }) => say({ report: id, worst: Math.round(worst), gaps, stood, pageBeats, runs, runsLate, probes, plugins: Object.fromEntries([...plugins.values()].map(({ name, state, ends, files, bytes, wrong, taking, putting, saving, saved, drawings, wait, missedMost }) =>
    [name, { state, ends: ends.length, files, bytes, wrong, taking: Math.round(taking), putting: Math.round(putting), saving: Math.round(saving), saved, drawings, wait: Math.round(wait), missedMost }])) }),
};
(async () => {
  for (;;) for (const [what, how] of await (await fetch("/next")).json()) commands[what](how);
})();
