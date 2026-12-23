import { writeFileSync } from "node:fs"; import { open, jobs, load, must } from "./serve.mjs";
const only = process.argv[3], b = await open(); console.log("load", load());
try { const p = await b.page(); const ask = async m => must(await p.run(`ask(${JSON.stringify(m)})`));
  console.log(await p.run("navigator.userAgent")); console.log(JSON.stringify(await ask({ start: 1 })));
  let at = 0; const out = []; const t = Date.now();
  for (const j of jobs) { const ids = j.files.map((_, i) => at + i); at += j.files.length; if (only && !j.name.includes(only)) continue;
    await ask({ session: { browser: j.browser, computer: j.computer, learn: j.learn, halved: true } }); const rows = []; let heap;
    for (let i = 0; i < ids.length; i += 20) { const r = await ask({ pics: ids.slice(i, i + 20) }); rows.push(...r.rows.map(x => JSON.parse(x))); heap = r.heap; }
    out.push({ name: j.name, rows }); const m = rows.map(x => x.read).sort((x, y) => x - y); console.log(j.name, rows.length, "median read ms", m[m.length >> 1].toFixed(0), "heap MB", (heap / 1e6).toFixed(0), "load", load()); }
  writeFileSync(process.argv[2], JSON.stringify(out)); console.log("seconds", (Date.now() - t) / 1e3);
} finally { await b.end(); }
