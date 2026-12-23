import { readFileSync } from "node:fs"; import { open, jobs, load, must } from "./serve.mjs";
const r = JSON.parse(readFileSync("desk1.json")); const sets = {}; let at = 0;
const kind = p => p.includes("descriptions") ? "description" : p.includes("player_shop") ? "player shop" : p.includes("shop") ? "NPC shop" : p.includes("inventory") ? "inventory" : p.length ? "status bar" : null;
r.forEach(j => { j.rows.forEach((x, i) => { const k = kind(x.panels); if (k && j.name.startsWith("browser/") && x.size[0] === 2560) (sets[k] ??= []).push([at + i, j.name.includes("player-shops") ? "windows" : "mac"]); }); at += j.rows.length; });
const b = await open(); try { const p = await b.page(); const ask = async m => must(await p.run(`ask(${JSON.stringify(m)})`)); await ask({ start: 1 }); const src = readFileSync("prof.py", "utf8"); await ask({ run: src + "\nNone" });
  for (const [k, v] of Object.entries(sets)) { const os = v[v.length >> 1][1], w = v.filter(x => x[1] === os), ids = [0, .2, .4, .6, .8].map(f => w[Math.floor(f * w.length)][0]);
    console.log("==", k, "load", load()); console.log((await ask({ run: `
from pyodide.http import pyfetch
pics = [await (await pyfetch(f"/pic/{i}")).bytes() for i in ${JSON.stringify(ids)}]
prof(bench.Session(True, "${os}"), pics)` })).r); }
} finally { await b.end(); }
