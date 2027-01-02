// Plugins beside LeafPeek's whole reader in a real browser, for the tests of what goes wrong: copies of the example, which play LeafPeek's own, and strangers' plugins that the test writes. The page is
// tests/reader_page/plugin-goes-wrong.js.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { TREE } from "../../tools/program-parts.mjs";
import { debugged, forDebugging } from "./debugged.mjs";
import { WHOLE_CHROMIUM, without } from "./other-browsers.mjs";
import { filesOf, folderFor, givenOut, noLibrary, noReader, pageWith, reader, scripts } from "./page.mjs";

/** Why these tests are skipped, or false. */
export const notHere = () => without(WHOLE_CHROMIUM) || noLibrary() || noReader();
const EXAMPLE = readFileSync(join(TREE, "examples", "plugins", "kill-counter.js"), "utf8");
export const OURS = ["own_a", "own_b", "own_c", "own_d"];
const copy = (name) => EXAMPLE.replace("name: kill_counter", `name: ${name}`).replace("title: Kill Counter", `title: Title of ${name}`);
export const plugin = (name, code) => `/* leafpeek-plugin\nname: ${name}\ntitle: Title of ${name}\nversion: 1.0.0\nkit: 1\nreads: []\n*/\n${code}`;
export const DRAWS = 'leafpeek.draw(() => [{ type: "notice", text: "here" }]);';

/** What plays LeafPeek's own, and strangers' plugins.
 * @param files strangers' plugins that are there from the start
 * @param loads strangers' plugins that are loaded as a player does it, once all others draw
 * @param change changes the files that the reader gets
 * @param heap MB of JavaScript's memory for each worker */
export async function opened(t, { ours = OURS, files = {}, loads = {}, change = () => undefined, heap = 200, keep = "" }, does) {
  const plugins = { ...Object.fromEntries(ours.map((name) => [`${name}.js`, copy(name)])), ...Object.fromEntries(Object.entries(files).map(([name, code]) => [`${name}.js`, plugin(name, code)])) };
  const its = { ...reader().files, ...scripts("shut-in-worker.js", "breaks.mjs"), ...filesOf("lib/"), ...plugins, "plugins.json": JSON.stringify({ ours: ours.map((name) => `${name}.js`), files: Object.keys(files).map((name) => `${name}.js`) }) };
  change(its);
  const page = await givenOut(t, { "index.html": pageWith("/plugin-goes-wrong.js", '<body><script src="/tells.js"></script>'), "other.html": "another tab", ...scripts("plugin-goes-wrong.js"), ...filesOf("lib/"),
    ...Object.fromEntries(Object.entries(its).map(([name, data]) => [`reader/1-0/${name}`, data])) });
  const profile = join(folderFor(t), "profile");
  await page.visit(profile, async (browser) => {
    assert.equal((await page.get()).where, "/loaded");
    const tools = await debugged(profile, page.address), before = new Set(await tools.renderers());
    let last = {};
    const changes = [];
    /** The next state of the plugins that fits, with the time at which it was told. Those before it are kept in `changes`. */
    const until = async (fits, seconds) => {
      while (!fits(last)) {
        last = (await page.get(seconds)).what;
        changes.push(last);
      }
      return performance.now();
    };
    const run = (what) => tools.run(`play.${what}`);
    await run(`start("${keep}")`);
    const all = [...ours, ...Object.keys(files), ...Object.keys(loads)], load = (name, code) => run(`load(${JSON.stringify(plugin(name, code))})`);
    try {
      if (Object.keys(loads).length) await until((now) => ours.every((name) => now[name]?.draws));
      for (const [name, code] of Object.entries(loads)) await load(name, code);
      await does({ browser, page, profile, tools, run, load, changes, until, state: () => last, draws: (names = all) => until((now) => names.every((name) => now[name]?.draws)), plugins: async () => (await tools.renderers()).filter((id) => !before.has(id)) });
      assert.ok(!JSON.stringify(changes).includes("does not seem to start"), "every frame here starts, so nobody may read that one does not");
    } catch (error) {
      t.diagnostic(JSON.stringify({ last, log: (await run("log()").catch(() => [])).slice(-40) }, null, 1));
      throw error;
    } finally {
      tools.close();
    }
  }, { start: forDebugging(WHOLE_CHROMIUM.program, heap) });
}

/** Draws the same always, and counts its drawings. */
export const COUNTS = `export default (leafpeek) => { let count = 0; ${DRAWS} leafpeek.data(() => ({ count: (count += 1) })); };`;

/** How often these were started again together, or null when one of them is off. */
export function isAgain(plugins, names) {
  const ones = names.map((name) => plugins[name]);
  return ones.some(({ on }) => !on) ? null : ones.reduce((sum, { again }) => sum + again, 0);
}
