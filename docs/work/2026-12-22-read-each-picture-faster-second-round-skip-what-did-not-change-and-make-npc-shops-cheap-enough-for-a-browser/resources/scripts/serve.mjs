import { readFileSync, existsSync } from "node:fs"; import { gzipSync } from "node:zlib"; import { basename } from "node:path"; import { fileURLToPath } from "node:url"; import { chromium, load } from "./lib.mjs";
export { load }; const here = fileURLToPath(new URL(".", import.meta.url)), B = here + "../"; export const jobs = JSON.parse(readFileSync(here + (process.env.JOBS ?? "jobs.json"))); export const files = jobs.flatMap(j => j.files);
const kinds = { js: "text/javascript", mjs: "text/javascript", wasm: "application/wasm", json: "application/json", zip: "application/zip", whl: "application/octet-stream", html: "text/html" };
export const extra = {}; // path -> [type, body]
export async function open(flags = [], headers = {}) {
  return chromium((q, r) => { const u = q.url.split("?")[0]; let body, type;
    if (extra[u]) [type, body] = extra[u]; else if (u.startsWith("/pic/")) { body = readFileSync(files[+u.slice(5)]); type = "image/png"; }
    else if (u.startsWith("/py/")) { const f = basename(u); body = [B + "npm/package/" + f, B + "pkg/" + f].filter(existsSync).map(p => readFileSync(p))[0]; type = kinds[f.split(".").pop()]; }
    else if (/^\/\w+\.zip$/.test(u)) { body = readFileSync(here + ".." + (u === "/leafpeek.zip" && process.env.LP ? "/" + process.env.LP : u)); type = kinds.zip; } else if (/^\/(worker\.js|bench\.py|steps\.py)$/.test(u)) { body = readFileSync(here + u.slice(1)); type = u.endsWith("js") ? kinds.js : "text/plain"; }
    else { body = `<!doctype html><title>reader</title><script>const worker=()=>{const w=new Worker("/worker.js",{type:"module"});const q=[];w.onmessage=e=>q.shift()(e.data);w.onerror=e=>q.shift()?.({error:"worker: "+e.message});return m=>new Promise(r=>{q.push(r);w.postMessage(m)})};const ask=worker();let ask2</script>`; type = kinds.html; }
    if (!body) { r.writeHead(404); return r.end(); }
    r.writeHead(200, { "content-type": type, "cache-control": u.startsWith("/pic/") ? "no-store" : "max-age=31536000", ...headers }); r.end(body); }, flags);
}
export const must = r => { if (r.error) throw new Error(r.error); return r; };
