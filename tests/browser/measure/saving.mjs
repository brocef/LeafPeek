// By hand, on a computer with nothing else to do: how long LeafPeek's reader takes to open 110 MB that a browser keeps, and to save when a little of it has changed. It takes about a minute.
//
//     npm run build
//     node tests/browser/measure/saving.mjs
//
// All data are made up. The database (tests/made-database.mjs) lies under a name that no plugin opens. The opening ends where LeafPeek itself starts, before any plugin reads a file, so what the tables hold makes no difference to it.
// The browser is a Chromium, Chrome or Edge without a window, with a new profile that goes afterwards. The numbers of the development Mac stand in docs/design.md, "What it keeps".
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { cpus, loadavg, release } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { madeDatabase, PAGE } from "../../made-database.mjs";
import { WHOLE_CHROMIUM, without } from "../other-browsers.mjs";
import { filesOf, folderFor, givenOut, noLibrary, noReader, pageWith, picture, reader, scripts } from "../page.mjs";
import { median, of100 } from "./gate-parts.mjs";

const PATH = "plugin-data/made_up/large.sqlite3", BYTES = Math.floor(110_000_000 / PAGE) * PAGE, VISITS = 5, SAVES = 40, PARTS = 30;
const LIMITS = { opening: 1500, middle: 20, of95: 60 }; // milliseconds: criteria 14 and 4 of the item's spec, docs/work/2026-12-30-leafpeek-in-the-browser-saves-only-…
const own = (name) => readFileSync(new URL(name, import.meta.url));
const ms = (value) => `${value.toFixed(value < 100 ? 1 : 0)} ms`;
const against = (value, limit) => `${ms(value)} (limit ${limit} ms: ${value <= limit ? "kept" : "NOT KEPT"})`;

/** How busy the computer is: the system's own number, which Windows does not have, and the part of all processors' time that was used within one second. */
async function load() {
  const times = () => cpus().reduce(([idle, all], { times }) => [idle + times.idle, all + Object.values(times).reduce((sum, one) => sum + one, 0)], [0, 0]), before = times();
  await new Promise((done) => setTimeout(done, 1000)); // the time itself is what is measured
  const after = times(), busy = `${(100 * (1 - (after[0] - before[0]) / (after[1] - before[1]))).toFixed(0)} % of the processors in use`;
  return process.platform === "win32" ? busy : `load ${loadavg()[0].toFixed(1)}, ${busy}`;
}

test("opening and saving 110 MB", { skip: noLibrary() || noReader() || without(WHOLE_CHROMIUM) }, async (t) => {
  const inside = { ...reader().files, "saving-worker.js": own("saving-worker.js"), database: madeDatabase(BYTES / PAGE), ...scripts("whole-files.mjs") };
  const files = { "index.html": pageWith("/page.js", '<script src="/tells.js"></script>'), "page.js": own("saving-page.js"), "picture.png": picture("shop.png"), ...scripts("reader-that-breaks.js"), ...filesOf("lib/"),
    ...Object.fromEntries(Object.entries(inside).map(([name, data]) => [`reader/1-0/${name}`, data])) };
  const page = await givenOut(t, files), profile = join(folderFor(t), "profile"), start = WHOLE_CHROMIUM.start(WHOLE_CHROMIUM.program);
  const visit = async (what) => {
    files["visit.json"] = JSON.stringify({ what, path: PATH, parts: PARTS, saves: SAVES });
    const { what: told } = await page.visit(profile, () => page.get(), { gently: true, start });
    if (told.keeping) assert.ok(told.keeping.state === "on" && told.keeping.bytes >= BYTES, JSON.stringify(told.keeping));
    return told;
  };
  const before = await load();
  assert.equal((await visit("fill")).bytes, BYTES);
  const visits = [];
  for (let n = 1; n <= VISITS; n += 1) visits.push(await visit(n < VISITS ? "open" : "save")); // the last one goes on, and saves
  const after = await load(), { saves, looks } = visits.at(-1);
  assert.equal(saves.length, SAVES);

  const say = (line) => t.diagnostic(line), took = saves.map((save) => save.took), still = saves.map((save) => save.still), given = [0, 1].map((copy) => saves.reduce((sum, { bytes }) => sum + bytes[copy], 0) / 1e6);
  say(`${process.platform} ${release()}, ${cpus()[0].model.trim()}, ${cpus().length} cores; ${WHOLE_CHROMIUM.program}`);
  say(`before: ${before}; after: ${after}`);
  say(`opening ${(BYTES / 1e6).toFixed(0)} MB in two copies, ${VISITS} visits, each in a browser of its own, from the lock to LeafPeek's start:`);
  for (const { opening: { lock, loaded, began } } of visits) say(`  ${against(began - lock, LIMITS.opening)}, and of it ${ms(loaded - lock)} for loading the program`);
  say(`  in the middle ${ms(median(visits.map(({ opening: { lock, began } }) => began - lock)))}`);
  say(`${SAVES} saves with ${PARTS} changed parts of 4,096 bytes each, while a made-up shop is read at 4 pictures a second:`);
  say(`  until both copies are written: middle ${against(median(took), LIMITS.middle)}, 95 of 100 ${against(of100(took, 95), LIMITS.of95)}, longest ${ms(Math.max(...took))}`);
  say(`  the reader stands still for it: middle ${ms(median(still))}, 95 of 100 ${ms(of100(still, 95))}, longest ${ms(Math.max(...still))} (no limit is set)`);
  say(`  handed to each copy: ${given.map((copy) => copy.toFixed(1)).join(" and ")} MB in all (the changed parts alone are ${((SAVES * PARTS * PAGE) / 1e6).toFixed(1)}; version 0.4 handed over all ${(BYTES / 1e6).toFixed(0)} MB with each save)`);
  say(`  beside it, reading one picture: middle ${ms(median(looks))}, over ${looks.length} pictures`);
});
