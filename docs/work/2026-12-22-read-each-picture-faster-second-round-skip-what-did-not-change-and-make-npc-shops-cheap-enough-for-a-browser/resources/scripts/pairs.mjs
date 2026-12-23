// JOBS=seqs.json node pairs.mjs OUT [only]: old.zip and new.zip side by side in two workers of one page, turn by turn over the same pictures in their order, a few at a time.
import { writeFileSync } from "node:fs"; import { loadavg } from "node:os"; import { open, jobs, load, must } from "./serve.mjs";
const only = process.argv[3], few = 5, b = await open(process.env.FLAGS ? process.env.FLAGS.split(" ") : []), out = [], t0 = Date.now(); console.log("load", load());
try { const asks = {}, p = await b.page(); await p.run("ask2 = worker(); 1"); // two workers of one page: of two pages, the one behind gets less of the processor
  for (const [which, name] of [["old", "ask"], ["new", "ask2"]]) { asks[which] = async m => must(await p.run(`${name}(${JSON.stringify(m)})`)); const s = await asks[which]({ start: (process.env[which.toUpperCase()] ?? which) + ".zip" }); if (which === "old") console.log(await p.run("navigator.userAgent"), s.versions); }
  let at = 0; for (const j of jobs) { const ids = j.files.map((_, i) => at + i); at += j.files.length; if (only && !j.name.includes(only)) continue;
    const r = { name: j.name, old: [], new: [], loads: [] }; let heap;
    for (const k in asks) await asks[k]({ session: { browser: j.browser, computer: j.computer, learn: false, halved: false } });
    for (let i = 0; i < ids.length; i += few) { const turn = (i / few) % 2 ? ["new", "old"] : ["old", "new"];
      for (const k of turn) { const x = await asks[k]({ timed: ids.slice(i, i + few) }); r[k].push(...x.rows.map(y => JSON.parse(y))); if (k === "new") heap = x.heap; }
      r.loads.push(loadavg()[0]); }
    out.push(r); writeFileSync(process.argv[2], JSON.stringify(out)); console.log(j.name, ids.length, "heap MB", (heap / 1e6).toFixed(0), "load", load()); }
  console.log("seconds", (Date.now() - t0) / 1e3);
} finally { await b.end(); }
