// T1: who is to blame for an end. node blame.mjs <case> [runs]
// SIDE=1: all runs at the same time. MINUTES: how long the hidden page is watched. MISSES: questions without an answer that end a plugin. PROBE=1: a new guard is started first.
// Needs Node 24, the tests' Chromium 1255 and macOS. TRIAL_FOLDER: where the browsers' new profiles lie.
import { open, ours, pause, text, GOOD, load } from "./common.mjs";
const [which, runs = "3"] = process.argv.slice(2), OURS = ["a", "b", "c", "d"];
const YIELDS = `export default (kit) => { kit.state = () => kit.draw("x"); const kept = []; const go = () => { for (let k = 0; k < 20; k++) kept.push(new Array(1e5).fill(0).map((_, i) => ({ i }))); setTimeout(go, 0); }; setTimeout(go, 1500); }`;
const TIGHT = `export default (kit) => { kit.draw("x"); setTimeout(() => { const kept = []; for (;;) kept.push(new Array(1e5).fill(0).map((_, i) => ({ i }))); }, 1500); }`;
const PROBE = process.env.PROBE === "1", MISSES = +(process.env.MISSES ?? 2);
const s = (ms) => (ms / 1000).toFixed(1);
const ends = (t, from = 0) => t.events.slice(from).filter((e) => e.ended);
const back = (t, from = 0) => t.events.slice(from).filter((e) => e.drew && e.gap);
const counted = (t) => ends(t).filter((e) => e.counted && OURS.includes(e.ended)).length;
const states = async (t) => { const r = await t.report(); return r ? Object.entries(r.plugins).map(([n, p]) => `${n} ${p.state}${p.ends ? " (" + p.ends + " counted)" : ""}`).join(", ") : "no answer"; };

const cases = {
  /** The plugin from a file fills its memory, and the player starts it again five times. */
  async fill(run, { excuse = true, code = YIELDS } = {}) {
    const t = await open();
    if (!excuse) t.do("rule", { excuse });
    await ours(t);
    const others = t.pluginsNow;
    const began = Date.now(); let slowest = 0, rounds = 0; const processes = [await others()];
    for (let i = 0; i < 6; i++) {
      const from = t.events.length;
      t.do("start", { name: "file", file: true, code });
      const end = await t.wait((e) => e.ended === "a", 60000, from);
      if (!end) { console.log("  no end within 60 s"); break; }
      rounds++;
      for (const name of OURS) { const e = await t.wait((e) => e.drew === name || e.off === name, 15000, from); if (e?.gap) slowest = Math.max(slowest, e.gap); else if (!e) console.log("  not back:", name); }
      if (t.events.some((e) => e.off)) break;
      await pause(1000);
      processes.push(await others());
    }
    const r = await t.report();
    console.log(`run ${run}: the plugins' process was, one after the other: ${processes.map((p) => p.join("+")).join(" ")}; at most ${Math.round(Math.max(...processes.flat().map((p) => t.peaks.get(p) ?? 0)))} MB`);
    console.log(`run ${run}: ${rounds} rounds in ${s(Date.now() - began)} s; longest without a drawing ${s(slowest)} s; ends of ours ${ends(t).filter((e) => e.ended !== "file").length}, counted ${counted(t)}; reader held up ${r?.worst} ms; ${await states(t)}`);
    await t.close();
  },
  "fill-tight": (run) => cases.fill(run, { code: TIGHT }),
  /** Memory outside of JavaScript's own, which the browser's limit for that does not see. The plugin stops by itself at 4 GB. */
  async "fill-bytes"(run) {
    const t = await open({ most: 9000 });
    await ours(t);
    const from = t.events.length;
    t.do("start", { name: "file", file: true, code: `export default (kit) => { const kept = []; kit.state = () => { kit.draw(kept.length); if (kept.length < 40) kept.push(new Uint8Array(1e8).fill(7)); }; }` });
    const end = await t.wait((e) => e.ended, 25000, from), [pid] = await t.pluginsNow();
    console.log(`run ${run}: ${end ? "ended: " + end.ended : "nothing ended in 25 s"}; the plugins' process had at most ${Math.round(t.peaks.get(pid) ?? 0)} MB; ${await states(t)}`);
    await t.close();
  },
  "fill-control": (run) => cases.fill(run, { excuse: false }),
  /** Ours end apart: at 0, 5 and 30 seconds, while a harmless plugin from a file runs. */
  async apart(run, excuse = true) {
    const t = await open();
    if (!excuse) t.do("rule", { excuse });
    await ours(t);
    t.do("start", { name: "file", file: true, code: GOOD });
    await t.wait((e) => e.drew === "file", 10000);
    await pause(3000);
    for (const [name, then] of [["a", 5000], ["b", 25000], ["c", 5000]]) { t.do("kill", { name }); await pause(then); }
    console.log(`run ${run}: back after ${back(t).map((e) => `${e.drew} ${s(e.gap)} s`).join(", ")}; counted ${counted(t)}; file stopped ${s((t.events.find((e) => e.stopped)?.at ?? NaN) - t.events.find((e) => e.dropped === "a").at)} s after the first end; ${await states(t)}`);
    await t.close();
  },
  "apart-control": (run) => cases.apart(run, false),
  /** An end `after` seconds after the last plugin from a file has stopped, then four more. */
  async later(run, after = 61, stamp = "seen", more = 4) {
    const t = await open();
    t.do("rule", { stamp });
    await ours(t);
    t.do("start", { name: "file", file: true, code: GOOD });
    await t.wait((e) => e.drew === "file", 10000);
    await pause(1000 + Math.random() * 1000);
    const from = t.events.length;
    t.do("stop", { name: "file" });
    const stopped = await t.wait((e) => e.dropped === "file", 5000, from);
    await pause(stopped.at + after * 1000 - Date.now());
    for (let i = 0; i <= more; i++) { const from = t.events.length; t.do("kill", { name: "a" }); await t.wait((e) => e.drew === "a" || e.off === "a", 15000, from); }
    const e = ends(t);
    console.log(`run ${run}, ${after} s, "${stamp}": ended at ${e.map((x) => s(t.events.filter((d) => d.dropped === "a" && d.at < x.at).at(-1).at - stopped.at)).join(", ")} s; noticed at ${e.map((x) => s(x.at - stopped.at)).join(", ")} s; counted ${e.map((x) => (x.counted ? "yes" : "no")).join(", ")}; ${await states(t)}`);
    await t.close();
  },
  "later-50": (run) => cases.later(run, 50, "seen", 0),
  "later-59": (run) => cases.later(run, 59, "seen", 0),
  "later-59-last": (run) => cases.later(run, 59, "last", 0),
  "later-61-last": (run) => cases.later(run, 61, "last", 4),
  /** Stands for a computer that sleeps: all processes of the browser are stopped. */
  async sleep(run) {
    const t = await open();
    t.do("rule", { misses: MISSES, probe: PROBE });
    await ours(t);
    t.do("start", { name: "file", file: true, code: GOOD });
    await t.wait((e) => e.drew === "file", 10000);
    const plugins = await t.pluginsNow();
    const stop = async (ms, order) => {
      const all = [...(await t.family()).keys()], from = t.events.length;
      t.do("clear"); await pause(300 + Math.random() * 1000);
      t.signal([...all].reverse(), "SIGSTOP");
      await pause(ms);
      if (order === "together") t.signal(all, "SIGCONT");
      else { t.signal(all.filter((p) => !plugins.includes(p)), "SIGCONT"); await pause(order); t.signal(plugins, "SIGCONT"); }
      await pause(MISSES * 1000 + 2500);
      const r = await t.report();
      return { ends: ends(t, from).length, missed: Math.max(...Object.values(r.plugins).map((p) => p.missedMost)) };
    };
    const show = (all) => `false ends ${all.reduce((n, one) => n + one.ends, 0)} in ${all.length}, most questions missed in a row ${Math.max(...all.map((one) => one.missed))}`;
    console.log(`run ${run}: plugins' processes ${plugins.length}; 3 minutes, all go on together: ${show([await stop(180000, "together")])}`);
    const short = []; for (let i = 0; i < 12; i++) short.push(await stop(5000 + Math.random() * 10000, "together"));
    console.log(`run ${run}: 5 to 15 s, together: ${show(short)}`);
    for (const late of [500, 900, 1500, 2100, 3000, 4000, 5000, 6000]) { const all = []; for (let i = 0; i < 4; i++) all.push(await stop(5000, late)); console.log(`run ${run}: the plugins' process goes on ${late} ms later: ${show(all)}`); if (all.some((one) => one.ends)) { await pause(3000); break; } }
    console.log(`run ${run}: ${await states(t)}`);
    await t.close();
  },
  /** The page lies in a tab behind another for 10 minutes. Then one of ours ends, and a plugin from a file fills its memory, while it still does. */
  async hidden(run, how = "tab") {
    const t = await open({ args: [] });
    await ours(t);
    t.do("start", { name: "file", file: true, code: GOOD });
    await t.wait((e) => e.drew === "file", 10000);
    const target = (await t.cdp("Target.getTargets")).targetInfos.find((x) => x.type === "page" && x.url.startsWith(t.at)), from = t.events.length;
    if (how === "tab") await t.cdp("Target.createTarget", { url: t.at + "/other" });
    if (how === "minimized") { const { windowId } = await t.cdp("Browser.getWindowForTarget", { targetId: target.targetId }); console.log("  minimized:", JSON.stringify(await t.cdp("Browser.setWindowBounds", { windowId, bounds: { windowState: "minimized" } }))); }
    await pause(1500);
    const saw = t.events.slice(from).filter((e) => e.page).map((e) => e.page).join(",") || "no change (visible)";
    t.do("clear");
    const before = await t.report(), minutes = +(process.env.MINUTES ?? 10);
    await pause(Math.max(0, minutes * 60000 - 120000));
    const middle = await t.report(); await pause(Math.min(minutes * 60000, 120000));
    const after = await t.report();
    const lines = OURS.map((n) => after.plugins[n]);
    console.log(`run ${run}, ${how}: page says ${saw}; its own 1 s timer rang ${after.pageBeats} times in ${minutes} min, ${after.pageBeats - middle.pageBeats} in the last 2; ends ${ends(t).length}; most questions missed in a row ${Math.max(...lines.map((p) => p.missedMost))}; slowest answer ${Math.max(...lines.map((p) => p.wait))} ms; drawings of a per second ${((after.plugins.a.drawings - before.plugins.a.drawings) / minutes / 60).toFixed(2)}; reader held up ${after.worst} ms`);
    t.do("kill", { name: "a" });
    const a = await t.wait((e) => e.drew === "a", 20000);
    await pause(1000);
    const mark = t.events.length; let slowest = 0;
    t.do("start", { name: "file", file: true, code: YIELDS });
    if (!await t.wait((e) => e.ended === "b", 60000, mark)) console.log("  the filling ended nothing within 60 s");
    for (const name of OURS) { const e = await t.wait((e) => e.drew === name, 20000, mark); slowest = Math.max(slowest, e?.gap ?? Infinity); }
    console.log(`run ${run}, ${how}, still so: a ended and drew again after ${s(a?.gap ?? NaN)} s; after the filling all of ours after ${s(slowest)} s; ends of the filling one: ${ends(t, mark).filter((e) => e.ended === "file").map((e) => e.why).join(", ")}; counted ${counted(t)}; ${await states(t)}`);
    await t.close();
  },
  /** How many questions in a row stay without an answer though nothing has ended. No end is ever noticed here.
   * how "tab": the page behind another tab. "plugins": the page in front, and only the plugins' process with macOS's background priority, as when the browser favours a page that records. "front": neither. */
  async questions(run, how = "tab") {
    const t = await open(), minutes = +(process.env.MINUTES ?? 10);
    t.do("rule", { misses: 1e9, hang: 1e9 });
    await ours(t);
    if (how === "tab") { await t.cdp("Target.createTarget", { url: t.at + "/other" }); if (!await t.wait((e) => e.page === "hidden", 5000, 0)) throw new Error("the page is not hidden"); }
    if (how === "plugins") for (const pid of await t.pluginsNow()) await text("taskpolicy", ["-b", "-p", String(pid)]);
    await pause(1000);
    t.do("clear");
    const loads = [];
    for (let i = 0; i < minutes; i++) { await pause(60000); loads.push((await load()).split(" ")[0]); }
    const r = await t.report(30000);
    console.log(`run ${run}, ${how}: rows of unanswered questions, length: how often ${JSON.stringify(r.runs)}; the same when a late look begins anew ${JSON.stringify(r.runsLate)}; slowest answer ${Math.max(...Object.values(r.plugins).map((p) => p.wait))} ms; reader held up ${r.worst} ms; load each minute ${loads.join(" ")}`);
    await t.close();
  },
  "questions-plugins": (run) => cases.questions(run, "plugins"),
  "questions-front": (run) => cases.questions(run, "front"),
  /** With the number in MISSES: 10 minutes hidden without an end, then five ends of single ones and three fillings. */
  async proof(run, how = "tab") {
    const t = await open(), minutes = +(process.env.MINUTES ?? 10);
    t.do("rule", { misses: MISSES, probe: PROBE });
    await ours(t);
    if (how === "tab") { await t.cdp("Target.createTarget", { url: t.at + "/other" }); if (!await t.wait((e) => e.page === "hidden", 5000, 0)) throw new Error("the page is not hidden"); }
    if (how === "plugins") for (const pid of await t.pluginsNow()) await text("taskpolicy", ["-b", "-p", String(pid)]);
    t.do("clear");
    await pause(minutes * 60000);
    const wrong = ends(t).length, r = (await t.report(120000)) ?? { runs: "no report in 2 minutes" }, single = [], filled = [];
    for (const name of OURS) { const from = t.events.length; t.do("kill", { name }); single.push((await t.wait((e) => e.drew === name && e.gap, 30000, from))?.gap ?? Infinity); await pause(500); }
    const before = counted(t);
    for (let i = 0; i < 3; i++) { const from = t.events.length; t.do("start", { name: "file", file: true, code: YIELDS }); for (const name of OURS) filled.push((await t.wait((e) => e.drew === name && e.gap, 180000, from))?.gap ?? Infinity); await pause(1000); }
    console.log(`run ${run}, ${how}, ${MISSES} questions${PROBE ? " and a new guard" : ""}: false ends in ${minutes} min ${wrong}; rows of unanswered questions ${JSON.stringify(r.runs)}; new guards started ${r.probes}; reader held up ${r.worst} ms; single ends, drew again after ${single.map(s).join(", ")} s; after 3 fillings at most ${s(Math.max(...filled))} s; counted during the fillings ${counted(t) - before}; load ${await load()}\n  each false end: ${t.events.filter((e) => e.ended).slice(0, wrong).map((e) => `${e.ended} ${e.why}, last answer ${s(e.at - e.answered)} s before`).join("; ") || "-"}; probes ${t.events.filter((e) => "probe" in e).map((e) => e.probe + " after " + s(e.took) + " s").join(", ")}; the plugins' processes ${(await t.pluginsNow()).length}; fillings: ${t.events.filter((e) => e.ended === "file").map((e) => e.why).join(", ")}; off: ${t.events.filter((e) => e.off).map((e) => e.off).join(", ")}`);
    await t.close();
  },
  "proof-plugins": (run) => cases.proof(run, "plugins"),
  "hidden-minimized": (run) => cases.hidden(run, "minimized"),
  "hidden-control": (run) => cases.hidden(run, "visible"),
};
console.log(`== T1 ${which}, load ${await load()}`);
const side = process.env.SIDE === "1"; // all runs at the same time
const all = Array.from({ length: +runs }, (_, i) => i + 1);
if (side) await Promise.all(all.map((run) => cases[which](run))); else for (const run of all) await cases[which](run);
process.exit(0);
