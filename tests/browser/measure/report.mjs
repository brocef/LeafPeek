// By hand, on a computer with nothing else to do: whether LeafPeek reads as evenly while reports are saved from a shared window of 2560 x 1440. It takes about four minutes, most of it the 5 seconds that each report counts down.
//
//     npm run build
//     node tests/browser/measure/report.mjs
//
// This test plays the local site, and hands the requests to the program that saves (rust/keeper/), as the site does. The picture is made up, and the reports go into a folder that goes afterwards. Nothing of a screen is taken.
// The limits are criterion 13 of the spec of docs/work/…/2026-12-23-web-app-reports-and-captured-pictures.
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { mkdirSync, readFileSync, readdirSync } from "node:fs";
import { cpus, release } from "node:os";
import { join } from "node:path";
import { createInterface } from "node:readline";
import { test } from "node:test";
import { buildKeeper } from "../../../tools/build-keeper.mjs";
import { makeForDevelopment } from "../../../tools/build-reader.mjs";
import { ADDRESS } from "../../../tools/development-words.mjs";
import { WHOLE_CHROMIUM, without } from "../other-browsers.mjs";
import { afterwards, answered, bodyOf, filesOf, folderFor, givenOut, noLibrary, noReader, pageWith, picture, scripts } from "../page.mjs";
import { median, of100 } from "./gate-parts.mjs";

const PACE = 4, SECONDS = 60, REPORTS = 20, LONGER = 50; // pictures a second, seconds without reports, and milliseconds
const own = (name) => readFileSync(new URL(name, import.meta.url)), ms = (value) => `${value.toFixed(1)} ms`;

/** The program that saves, with empty folders of its own. */
async function keeper(t, folder) {
  const [tasks, data] = ["tasks", "data"].map((name) => join(folder, name));
  mkdirSync(tasks);
  const runs = spawn(buildKeeper(), [tasks, data], { stdio: ["pipe", "pipe", "inherit"], windowsHide: true }), lines = createInterface({ input: runs.stdout })[Symbol.asyncIterator]();
  afterwards(t, async () => { const gone = once(runs, "exit"); runs.stdin.end(); await gone; }); // it ends by itself when its input does
  await lines.next(); // its folders
  let before = Promise.resolve();
  return { data, saves: (bytes) => (before = before.then(async () => {
    runs.stdin.write(`${JSON.stringify({ length: bytes.length, free: 1e12 })}\n`);
    runs.stdin.write(bytes);
    return (await lines.next()).value;
  })) };
}

test(`${REPORTS} reports while ${PACE} pictures a second are read`, { skip: noLibrary() || noReader() || without(WHOLE_CHROMIUM) }, async (t) => {
  const { version, files: reader } = makeForDevelopment(), at = `/reader/${version}/${ADDRESS}`, folder = folderFor(t), { data, saves } = await keeper(t, folder);
  const files = { "index.html": pageWith("/page.js", '<script src="/tells.js"></script>'), "page.js": own("report-page.js"), ...scripts("shared-picture.js"), "picture.png": picture("canvas.png"), ...filesOf("lib/"),
    ...Object.fromEntries(Object.entries({ ...reader, "report-worker.js": own("report-worker.js") }).map(([name, its]) => [`reader/${version}/${name}`, its])),
    "what.json": JSON.stringify({ address: `/reader/${version}/report-worker.js`, pace: PACE, seconds: SECONDS, reports: REPORTS }) };
  const page = await givenOut(t, files), [others] = page.server.listeners("request");
  page.server.removeAllListeners("request");
  page.server.on("request", async (asked, answer) => {
    if (asked.url !== at) return void others(asked, answer);
    answered(answer, 200, asked.method === "GET" ? "a secret of this run" : `${await saves(await bodyOf(asked))}\n`, { "Cache-Control": "no-store" });
  });
  const { where, what } = await page.visit(join(folder, "profile"), () => page.get(SECONDS + 20 * REPORTS), { gently: true, start: WHOLE_CHROMIUM.start(WHOLE_CHROMIUM.program) });
  assert.equal(where, "/told", JSON.stringify(what));

  const read = ({ steps }) => steps.filter(({ reads }) => reads), pace = (run) => read(run).length / (run.lasted / 1000), took = (steps) => steps.map((step) => step.took);
  const usual = took(read(what.without)), beside = took(read(what.withThem).filter(({ takes }) => !takes)), taking = took(what.withThem.steps.filter(({ takes }) => takes)), middle = median(usual);
  const say = (line) => t.diagnostic(line), { sent } = what.withThem, most = Math.max(...took(what.withThem.steps)), longest = most - middle + Math.max(...sent), [paceWithout, paceWith] = [pace(what.without), pace(what.withThem)];
  say(`${process.platform} ${release()}, ${cpus()[0].model.trim()}, ${cpus().length} cores; ${WHOLE_CHROMIUM.program}`);
  say(`without reports, ${usual.length} pictures in ${(what.without.lasted / 1000).toFixed(0)} s: ${paceWithout.toFixed(2)} a second; a step: middle ${ms(middle)}, 95 of 100 ${ms(of100(usual, 95))}, longest ${ms(Math.max(...usual))}`);
  say(`with ${REPORTS} reports, in ${(what.withThem.lasted / 1000).toFixed(0)} s: ${paceWith.toFixed(2)} a second; a step that takes no picture: middle ${ms(median(beside))}, 95 of 100 ${ms(of100(beside, 95))}, longest ${ms(Math.max(...beside))}`);
  say(`a step that takes the picture: middle ${ms(median(taking))}, longest ${ms(Math.max(...taking))}`);
  say(`handing the picture to the browser, in a later step: middle ${ms(median(sent))}, longest ${ms(Math.max(...sent))}`);
  say(`the longest step of all while reports were saved, ${ms(most)}, and the longest handing over together are ${ms(longest)} longer than a step without reports (limit ${LONGER} ms: ${longest <= LONGER ? "kept" : "NOT KEPT"})`);
  assert.deepEqual([taking.length, sent.length], [REPORTS, REPORTS]);
  assert.equal(readdirSync(join(data, "reports")).length, REPORTS);
  assert.ok(longest <= LONGER, `${ms(longest)} longer`);
  assert.ok(paceWith >= 0.98 * paceWithout, `${paceWith} pictures a second with reports, ${paceWithout} without`);
});
