// LeafPeek for development in a real browser: the Development plugin's requests go with the shared picture to the site that gave the reader out, which this test plays, and its panel shows what came of them.
import assert from "node:assert/strict";
import { join } from "node:path";
import { test } from "node:test";
import { makeForDevelopment } from "../../tools/build-reader.mjs";
import { ADDRESS } from "../../tools/development-words.mjs";
import { pixelsOf } from "../../tools/pixels.mjs";
import { answered, bodyOf, filesOf, folderFor, givenOut, noBrowser, noLibrary, noReader, pageWith, picture, scripts } from "./page.mjs";

const skip = noBrowser() || noLibrary() || noReader();
const LIMIT = 180, SECRET = "a secret of this run"; // seconds for one visit
const CARD = { id: "shops", title: "A shop", kind: "capture", amount: 9, seconds: 0, delay: 0, instructions: "Open one.", platform: "windows", pictures: "browser", count: 1, newest: { name: "shops-1", about: "(1 picture, from a browser)" } };
const TASKS = { type: "tasks", folder: "/tasks", missing: false, pictures: "browser", collects: true, why: "", tasks: [CARD, { ...CARD, id: "other", platform: "mac" }], problems: [], leftovers: 0 };

/** A request taken apart, as rust/keeper/src/speaks.rs does it. */
function apart(bytes) {
  const length = bytes.readUInt32LE(0);
  return { ...JSON.parse(bytes.subarray(4, 4 + length).toString("utf8")), pixels: bytes.subarray(4 + length) };
}

/** Each pixel is the shared picture's, blue first. A canvas and the browser's stream may be off by a little. */
function isThePicture({ picture: { width, height }, pixels }) {
  const { data, ...drawn } = pixelsOf(picture("canvas.png"));
  assert.deepEqual([width, height, pixels.length], [drawn.width, drawn.height, 3 * width * height]);
  let far = 0;
  for (let from = 0, at = 0; from < data.length; from += 4, at += 3) for (const part of [0, 1, 2]) far = Math.max(far, Math.abs(data[from + part] - pixels[at + 2 - part]));
  assert.ok(far <= 6, `a colour is ${far} away`);
}

test("a capture and a report reach the site with the picture, and the panel shows what came of each, also late or not at all", { skip }, async (t) => {
  const { version, files: reader } = makeForDevelopment(), at = `/reader/${version}/${ADDRESS}`;
  const captured = (text, number) => ({ type: "collected", task: "shops", kind: "capture", status: "saved", name: "shops-2", text, number });
  const says = "made up by a page", steps = [
    { after: 1, until: "Not shown: 1 task for Mac" }, // there is a picture, and the share said from which computer its pictures come
    { press: "Capture", until: "saved the first" },
    { press: "Capture", until: "it may still have been saved" }, // the site breaks off
    { press: "Capture", until: "the local site does not answer" }, { after: 1 }, // it is gone, and then there again
    { press: "Capture", after: 3 }, { until: "came late" }, // LeafPeek reads on meanwhile
    { press: "Report" }, { press: "Hover not counted", until: "saved the report" },
    { forged: [{ type: "handed_in", text: JSON.stringify({ answers: [captured(says, 0)] }) }, { answers: [captured(says, 0)] }], after: 3, until: "[Capture]" },
  ];
  const files = { "index.html": pageWith("/development.js", '<script src="/tells.js"></script>'), ...scripts("development.js", "shared-picture.js"), "picture.png": picture("canvas.png"), ...filesOf("lib/"),
    ...Object.fromEntries(Object.entries(reader).map(([name, data]) => [`reader/${version}/${name}`, data])), "what.json": JSON.stringify({ address: `/reader/${version}/worker.js`, steps }) };
  const page = await givenOut(t, files), requests = [], wrong = [];
  let captures = 0, gone = false, late, broken;
  const [others] = page.server.listeners("request");
  page.server.removeAllListeners("request");
  page.server.on("request", async (asked, answer) => {
    if (asked.url === "/looked") gone = false;
    if (asked.url !== at) return void others(asked, answer);
    if (asked.method === "GET") {
      if (gone) return void asked.socket.destroy();
      return void answered(answer, 200, SECRET, { "Cache-Control": "no-store" });
    }
    if (asked.headers["x-leafpeek-development"] !== SECRET || asked.headers.origin !== page.address.slice(0, -1)) wrong.push(asked.headers);
    const request = apart(await bodyOf(asked)), { kind, number } = request.ask;
    if (number !== undefined && number === broken) return void asked.socket.destroy(); // a browser sends a request once more by itself when a connection that it had used before ends without an answer
    requests.push(request);
    const gives = (...answers) => answered(answer, 200, `${JSON.stringify({ answers })}\n`);
    if (kind === "tasks") return void gives(TASKS);
    if (kind === "report") return void gives({ type: "collected", task: "", kind, status: "saved", name: "report-1", text: "saved the report", number }, TASKS);
    captures += 1;
    if (captures === 1) gives(captured("saved the first", number), TASKS);
    else if (captures === 2) { [gone, broken] = [true, number]; asked.socket.destroy(); }
    else late = () => gives(captured("came late", number), TASKS);
  });
  const { told, looked } = await page.visit(join(folderFor(t), "profile"), async () => {
    const looked = [];
    for (;;) {
      const { where, what } = await page.get(LIMIT);
      if (where === "/told") return { told: what, looked };
      assert.equal(where, "/looked", JSON.stringify(what));
      looked.push(what);
      if (looked.length === 3) late();
    }
  }, { gently: true });
  assert.deepEqual(wrong, []);
  // The plugin asks for the tasks at its start, and the page's program once more when it hears only after that from where the share is. After a failure the worker asks once: for the site that was gone that comes to nothing, unless it is there again by then.
  // The capture for the site that was gone never came
  assert.match(requests.map(({ ask: { kind } }) => kind).join(" "), /^tasks( tasks)? capture capture( tasks)? capture report$/);
  const numbers = requests.flatMap(({ ask: { kind, number } }) => (kind === "tasks" ? [] : [number])), [first] = numbers;
  assert.deepEqual(numbers, [first, first + 1, first + 3, first + 4]); // the third capture never came
  for (const request of requests.filter(({ ask: { kind } }) => kind !== "tasks")) {
    isThePicture(request);
    assert.ok(request.picture.age <= 2 && request.picture.time >= 0, JSON.stringify(request.picture));
  }
  const report = requests.at(-1), readings = JSON.parse(report.readings);
  assert.deepEqual([readings.pictures, readings.pictures_from, readings.values.level.value], ["browser", "windows", 41]);
  assert.ok(!looked[2].includes("came late") && !looked[3].includes(says), looked.join("\n---\n"));
  assert.ok(told[0].includes("A shop: 1 of 9"), told[0]);
});
