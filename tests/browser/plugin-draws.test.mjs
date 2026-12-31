// Plugins that run shut in beside LeafPeek's whole reader, in a real browser: the examples as they lie in the repository, one that is always late, and one that hangs. What they draw is in the view, and nobody waits for them.
// LeafPeek's own plugins are still in its program, so the test's own worker names the files (tests/reader_page/shut-in-worker.js).
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";
import { TREE } from "../../tools/program-parts.mjs";
import { PAGE, everything } from "../../tools/reader-page.mjs";
import { filesOf, folderFor, noBrowser, noLibrary, noReader, pageWith, picture, played, reader, script, scripts } from "./page.mjs";

const skip = noBrowser() || noLibrary() || noReader();
const example = (name) => readFileSync(join(TREE, "examples", "plugins", name));
const plugin = (name, code) => `/* leafpeek-plugin\nname: ${name}\ntitle: Title of ${name}\nversion: 1.0.0\nkit: 1\nreads: []\n*/\n${code}`;
const BUSY = "const busy = (milliseconds) => { const end = Date.now() + milliseconds; while (Date.now() < end); };";
const MADE_UP = {
  /** Says with each drawing which run it is of, how often its button was clicked, and whether a state ever had an earlier time than the one before. */
  "times.js": plugin("times", `export default (leafpeek) => { const run = Math.random(); let count = 0, clicks = 0, last = -Infinity, back = false;
    leafpeek.draw(({ time }) => { count += 1; back ||= time < last; last = time; return [{ type: "row", pieces: [{ button: "Again", id: "again", action: () => { clicks += 1; } }] }]; }); leafpeek.data(() => ({ run, count, clicks, back })); };`),
  "late.js": plugin("late", `${BUSY} export default (leafpeek) => { let count = 0; leafpeek.draw(() => { count += 1; busy(70); return []; }); leafpeek.data(() => ({ count })); };`),
  "hangs.js": plugin("hangs", "export default (leafpeek) => { let count = 0; leafpeek.draw(() => { count += 1; while (count === 3); return []; }); leafpeek.data(() => ({ count })); };"),
};

/** The files of a page and, beside the reader's, the test's own worker with these plugins. */
const besides = (plugins) => ({ ...reader().files, ...scripts("shut-in-worker.js", "breaks.mjs"), ...filesOf("lib/"), ...plugins, "plugins.json": JSON.stringify({ ours: [], files: Object.keys(plugins) }) });

test("what plugins draw that run shut in is in the view, and one that is late or hangs holds up nobody", { skip }, async (t) => {
  const plugins = { "kill-counter.js": example("kill-counter.js"), "price-watch.js": example("price-watch.js"), ...MADE_UP };
  const under = Object.fromEntries(Object.entries(besides(plugins)).map(([name, data]) => [`reader/1-0/${name}`, data]));
  const seen = await played(t, { "index.html": pageWith("/plugin-draws.js", '<body><script src="/tells.js"></script>'), ...scripts("plugin-draws.js", "plugins.js"), "picture.png": picture("shop.png"), ...filesOf("lib/"), ...under }, folderFor(t));
  t.diagnostic(JSON.stringify(seen));

  assert.deepEqual(seen.counter, [{ type: "stat", label: "Kills", value: { number: 0 } }]);
  assert.ok(seen.shop.rows > 0 && seen.shop.outlines > 0);
  assert.equal(seen.shop.from, "file");
  assert.deepEqual([seen.answer, seen.clicks], [{ taken: true }, 1]);
  assert.equal(seen.frames, 5);

  // The view comes with each look, and once more at most for the one that is late
  const { looks, views, late, hangs, problems } = seen.pace;
  assert.ok(looks >= 5 && views <= 2 * looks + 2, `${views} views in ${looks} looks`);
  assert.ok(late);
  assert.deepEqual([hangs, problems, seen.log], [{ count: 1 }, [], []]); // the data of its second drawing, which it is asked for before it draws

  assert.deepEqual(seen.anew, { count: true, back: false, frames: 5, broke: 1 });
  assert.deepEqual(seen.again, { same: true, back: false, frames: 5 });
  assert.deepEqual([seen.finished, seen.atTheEnd], [null, 0]);
});

test("the example in plain JavaScript draws on the library's page", { skip: skip || (existsSync(join(PAGE, "index.html")) ? false : "the small page is not built: npm run build:reader-page") }, async (t) => {
  const { version } = reader(), files = everything(PAGE, version, besides({ "kill-counter.js": example("kill-counter.js") }));
  Object.assign(files, { "index.html": files["index.html"].toString("utf8").replace("</body>", '<script type="module" src="/plugin-on-the-page.js"></script></body>'), "picture.png": picture("canvas.png"),
    "plugin-on-the-page.js": script("plugin-on-the-page.js"), "reader.json": JSON.stringify({ worker: `reader/${version}/shut-in-worker.js` }) });
  assert.deepEqual(await played(t, files, folderFor(t)), { title: "file Kill Counter" });
});
