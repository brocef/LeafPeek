// T2: the budget for files. node files.mjs <case> [runs]
import { open, ours, pause, load } from "./common.mjs";
const [which, runs = "3"] = process.argv.slice(2), MB = 1e6;
/** Bytes of `size`, again and again: without a pause, or each after the one before was taken. */
const LARGE = (size, patient) => `export default async (kit) => { kit.state = () => kit.draw("x"); await new Promise((go) => setTimeout(go, 1000));
  ${patient ? `for (;;) await kit.write("big", new Uint8Array(${size}).fill(7).buffer);`
    : `for (;;) { const bytes = new Uint8Array(${size}).fill(7).buffer; kit.port.postMessage("file ${size} big"); kit.port.postMessage(bytes, [bytes]); }`} }`;
const SMALL = (patient) => `export default async (kit) => { kit.state = () => kit.draw("x"); await new Promise((go) => setTimeout(go, 1000));
  for (;;) for (let i = 0; i < 1000; i++) { const bytes = new Uint8Array(1024).buffer; ${patient ? `await kit.write("small" + i, bytes);` : `kit.port.postMessage("file 1024 small" + i); kit.port.postMessage(bytes, [bytes]);`} } }`;
/** As the kit does for a database: the whole of it, at most once in 5 seconds, and the next only when the last was taken. */
const STORE = (size) => `export default async (kit) => { kit.state = () => kit.draw("x"); const pages = Math.floor(${size} / 4096), store = new Uint8Array(pages * 4096).fill(7);
  store.set(new TextEncoder().encode("SQLite format 3\\0")); new DataView(store.buffer).setUint32(28, pages);
  for (;;) { const from = performance.now(); store[5000]++; await kit.write("scans.sqlite3", store.slice().buffer); await new Promise((go) => setTimeout(go, Math.max(0, 5000 - (performance.now() - from)))); } }`;
/** An honest plugin that writes many small files, each after the last. */
const MANY = `export default async (kit) => { kit.state = () => kit.draw("x"); await new Promise((go) => setTimeout(go, 1000)); for (let i = 0; i < 200; i++) await kit.write("small" + i, new Uint8Array(1024).buffer); }`;
const peak = (t, page) => Math.round(Math.max(0, ...[...t.peaks].filter(([p]) => page ? p === t.pageProcess : t.pluginProcesses.has(p)).map(([, mb]) => mb)));
const gaps = (list) => list.length ? list.map(([, ms]) => ms).sort((a, b) => b - a).slice(0, 5).join(", ") : "none above 40";

/** One plugin that is expected to be ended: what arrived of it, until it is off after five ends. */
async function hostile(run, name, code, room, { times = 3, limit = 90, block = 0, apart = false } = {}) {
  const t = await open({ watch: 60, most: 16000 });
  await ours(t);
  t.pluginProcesses = new Set(await t.pluginsNow());
  const quiet = [peak(t, true), peak(t, false)];
  t.do("clear"); await pause(2000);
  const calm = await t.report();
  t.do("clear");
  const from = t.events.length;
  t.do("start", { name: "file", file: true, code, limits: { room, times, apart } });
  if (block) setTimeout(() => t.do("block", { ms: block }), 8000);
  const off = await t.wait((e) => e.off === "file" || (e.stopped === "file"), limit * 1000, from), first = t.events.slice(from).find((e) => e.ended === "file"), began = t.events.slice(from).find((e) => e.drew === "file");
  await pause(1500);
  const r = await t.report(), p = r?.plugins.file, all = t.events.slice(from).filter((e) => e.ended);
  console.log(`run ${run}, ${name}: ${off ? (off.off ? "off after 5 ends" : "stopped") : `NOT ENDED in ${limit} s`}; first end ${first ? ((first.at - (began?.at ?? first.at)) / 1000).toFixed(1) + " s after its first drawing, " + first.why : "-"}; ends of it ${all.filter((e) => e.ended === "file").length}, of ours ${all.filter((e) => e.ended !== "file").length}; files that arrived in all its runs ${p?.files}, ${Math.round((p?.bytes ?? 0) / MB)} MB, wrong ${p?.wrong}; reader held up ${r?.worst} ms (before it: ${calm.worst}), longest: ${gaps(r?.gaps ?? [])}; taking one ${p?.taking} ms; page's process ${quiet[0]} -> ${peak(t, true)} MB, plugins' ${quiet[1]} -> ${peak(t, false)} MB${t.tooMuch ? "; STOPPED BY THE WATCH" : ""}`);
  await t.close();
}
/** The Market Analyzer's stand-in for `minutes`. */
async function store(run, name, { size = 120 * MB, room = 180 * MB, minutes = +(process.env.MINUTES ?? 10), stand = false, disk = false, hidden = false, times = 3 } = {}) {
  const t = await open({ most: 12000 });
  await ours(t);
  t.pluginProcesses = new Set(await t.pluginsNow());
  const quiet = [peak(t, true), peak(t, false)];
  t.do("rule", { disk });
  t.do("start", { name: "analyzer", code: STORE(size), limits: { room, times } });
  await t.wait((e) => e.drew === "analyzer", 15000);
  if (hidden) { await t.cdp("Target.createTarget", { url: t.at + "/other" }); if (!await t.wait((e) => e.page === "hidden", 5000, 0)) throw new Error("the page is not hidden"); }
  t.do("clear");
  if (stand) t.do("standing", { every: 15000, ms: 3000 });
  await pause(minutes * 60000);
  const r = await t.report(20000), p = r.plugins.analyzer, all = t.events.filter((e) => e.ended);
  console.log(`run ${run}, ${name}: ends ${all.length}${all.length ? " (" + all.map((e) => e.ended + ": " + e.why).join(", ") + ")" : ""}; files that arrived ${p.files}, wrong ${p.wrong}; reader held up ${r.worst} ms, longest: ${gaps(r.gaps)}; taking one ${p.taking} ms; stood still ${r.stood} times; most questions missed in a row ${Math.max(...Object.values(r.plugins).map((one) => one.missedMost))}; ${disk ? `saves ${p.saved}, begun in ${p.putting} ms, done in ${p.saving} ms; ` : ""}page's process ${quiet[0]} -> ${peak(t, true)} MB, plugins' ${quiet[1]} -> ${peak(t, false)} MB`);
  await t.close();
}
const cases = {
  "large-5": (run) => hostile(run, "5 MB, no pause", LARGE(5 * MB), 5 * MB),
  "large-50": (run) => hostile(run, "50 MB, no pause", LARGE(50 * MB), 50 * MB),
  "large-180": (run) => hostile(run, "180 MB, no pause", LARGE(180 * MB), 180 * MB),
  "large-50-patient": (run) => hostile(run, "50 MB, each after the last was taken", LARGE(50 * MB, true), 50 * MB),
  "large-180-patient": (run) => hostile(run, "180 MB, each after the last was taken", LARGE(180 * MB, true), 180 * MB),
  "large-control": (run) => hostile(run, "50 MB, no pause, a budget that is never reached", LARGE(50 * MB, true), 50 * MB, { times: 1e6, limit: 15, block: 150 }),
  "small": (run) => hostile(run, "1,000 of 1 KB, no pause", SMALL(false), 50 * MB),
  "small-patient": (run) => hostile(run, "1,000 of 1 KB, each after the last was taken", SMALL(true), 50 * MB),
  "small-honest": (run) => hostile(run, "200 of 1 KB once, each after the last was taken", MANY, 50 * MB),
  // The same three when files count against their own budget alone, and not as messages too.
  "small-apart": (run) => hostile(run, "1,000 of 1 KB, no pause, files not counted as messages", SMALL(false), 50 * MB, { apart: true }),
  "small-patient-apart": (run) => hostile(run, "1,000 of 1 KB, each after the last was taken, files not counted as messages", SMALL(true), 50 * MB, { apart: true }),
  "small-honest-apart": (run) => hostile(run, "200 of 1 KB once, files not counted as messages, a room of 5 MB", MANY, 5 * MB, { apart: true, limit: 15 }),
  "store": (run) => store(run, "120 MB every 5 s"),
  "store-full": (run) => store(run, "179 MB every 5 s", { size: 179 * MB }),
  "store-stand": (run) => store(run, "120 MB every 5 s, the reader stands still", { stand: true }),
  "store-hidden": (run) => store(run, "120 MB every 5 s, the page behind another tab", { hidden: true }),
  "store-disk": (run) => store(run, "120 MB every 5 s, saved in the browser too", { disk: true, minutes: 1 }),
  /** Would the trial see an end that is wrong? This budget is too small for 120 MB every 5 seconds. */
  "store-control": (run) => store(run, "120 MB every 5 s, with a budget of 1.2 times the room", { times: 1.2, minutes: 0.7 }),
};
console.log(`== T2 ${which}, load ${await load()}`);
const all = Array.from({ length: +runs }, (_, i) => i + 1);
if (process.env.SIDE === "1") await Promise.all(all.map((run) => cases[which](run))); else for (const run of all) await cases[which](run);
process.exit(0);
