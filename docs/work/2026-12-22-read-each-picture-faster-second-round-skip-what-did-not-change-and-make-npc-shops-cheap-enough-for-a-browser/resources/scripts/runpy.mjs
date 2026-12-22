// runs a Python file in the browser: node runpy.mjs file.py
import { readFileSync } from "node:fs"; import { open, load, must, extra } from "./serve.mjs";
if (process.argv[3]) extra["/seq"] = ["application/octet-stream", readFileSync(process.argv[3])];
const b = await open(); try { const p = await b.page(); const ask = async m => must(await p.run(`ask(${JSON.stringify(m)})`)); await ask({ start: 1 }); console.log("load", load());
const src = readFileSync(process.argv[2], "utf8"); const r = await ask({ run: "import io,contextlib\n_o=io.StringIO()\nwith contextlib.redirect_stdout(_o):\n    exec(" + JSON.stringify(src) + ", {})\n_o.getvalue()" }); console.log(r.r); } finally { await b.end(); }
