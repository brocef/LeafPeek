// Runs LeafPeek's engine from the files beside it, for the comparison of browser and desktop only. A real page has a worker of its own.
const here = new URL(".", self.location).href;
let answer;

async function start(code) {
  const { loadPyodide } = await import(here + "pyodide.mjs");
  const python = await loadPyodide({ indexURL: here, packageBaseUrl: here });
  await python.loadPackage(["numpy", "opencv-python", "pyyaml"], { messageCallback() {}, errorCallback(text) { throw new Error(text); } });
  const leafpeek = await fetch(here + "leafpeek.zip");
  python.unpackArchive(await leafpeek.arrayBuffer(), "zip", { extractDir: "/leafpeek" });
  python.runPython("import sys; sys.path.insert(0, '/leafpeek')");
  python.FS.writeFile("/leafpeek/reading.py", code);
  answer = python.runPython("import reading; lambda png, how: reading.answer(png.to_bytes(), how)");
  return python.runPython("import json; json.dumps([reading.versions(), reading.plugins('/data')])");
}

onmessage = async ({ data: { code, png, how } }) => {
  try {
    postMessage({ told: code === undefined ? answer(png, how) : await start(code) });
  } catch (error) {
    postMessage({ failed: String(error?.message ?? error) });
  }
};
