import { loadPyodide } from "/py/pyodide.mjs";
const T = {}, t0 = performance.now(); let py, bench, last = t0; const mark = n => { const x = performance.now(); T[n] = Math.round(x - last); last = x; };
const get = async u => new Uint8Array(await (await fetch(u)).arrayBuffer());
async function start(zip) {
  py = await loadPyodide({ indexURL: "/py/", packageBaseUrl: location.origin + "/py/" }); mark("python");
  await py.loadPackage(["numpy", "opencv-python", "pyyaml"], { messageCallback() {}, errorCallback(e) { throw new Error(e); } }); mark("packages");
  py.unpackArchive(await get("/" + zip), "zip", { extractDir: "/lp" }); py.FS.writeFile("/lp/bench.py", await get("/bench.py")); py.FS.writeFile("/lp/steps.py", await get("/steps.py")); mark("leafpeek unpacked");
  py.runPython("import sys; sys.path.insert(0, '/lp'); import numpy, cv2, yaml"); mark("import numpy, cv2, yaml");
  py.runPython("import bench"); bench = py.pyimport("bench"); mark("import leafpeek");
}
onmessage = async ({ data: m }) => { try {
  if (m.start) { await start(typeof m.start === "string" ? m.start : "leafpeek.zip"); T.total = Math.round(performance.now() - t0); postMessage({ T, versions: py.runPython("import json; json.dumps(bench.versions())"), heap: py._module.HEAPU8.length }); }
  if (m.session) { py.globals.set("m", py.toPy(m.session)); py.runPython("s = bench.Session(m['browser'], m['computer'], m['learn'], halved=m['halved'])"); postMessage({ ok: 1 }); }
  if (m.pics) { const read = py.runPython("import json\nlambda b, full: json.dumps(s.picture(b.to_bytes(), full))"); const rows = [];
    for (const i of m.pics) { const b = await get("/pic/" + i); rows.push(read(b, m.full ?? true)); }
    read.destroy(); postMessage({ rows, heap: py._module.HEAPU8.length }); }
  if (m.timed) { const read = py.runPython("import json, steps\nlambda b: json.dumps(steps.picture(s, b.to_bytes()))"); const rows = [];
    for (const i of m.timed) { const b = await get("/pic/" + i); rows.push(read(b)); }
    read.destroy(); postMessage({ rows, heap: py._module.HEAPU8.length }); }
  if (m.run) { const r = await py.runPythonAsync(m.run); postMessage({ r }); }
} catch (e) { postMessage({ error: String(e.stack || e).slice(-3000) }); } };
