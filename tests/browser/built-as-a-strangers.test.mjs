// LeafPeek's own plugin and a copy of its built file under another name, which counts as a stranger's: both draw the same. So a stranger can build what LeafPeek builds, and LeafPeek's own gets nothing that a stranger's does not,
// but for other players' names (`NAMES_OF_OTHERS` in rust/host/src/plugins/names_of_others.rs): what a page hands over, such as a party, does not reach a stranger's.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";
import { TREE } from "../../tools/program-parts.mjs";
import { filesOf, folderFor, noBrowser, noLibrary, noReader, pageWith, picture, played, reader, scripts } from "./page.mjs";

const skip = noBrowser() || noLibrary() || noReader();
const NAMES = ["Mjirthagon", "Pljinkettsby", "Vexqrell"];

/** The files of a page with LeafPeek's own plugin of this name and a copy of it, whose name and title alone are others. */
function beside(name, page, visit, more) {
  const own = `own-${name}.js`, text = String(reader().files[own]), title = /^title: (.*)$/m.exec(text)[1];
  const copy = text.replace(`\nname: ${name}\n`, "\nname: copy_of_it\n").replace(`\ntitle: ${title}\n`, "\ntitle: A copy\n");
  assert.equal(copy.split("\n").filter((line, at) => line !== text.split("\n")[at]).length, 2, "only its name and its title are others");
  const inside = { ...reader().files, ...scripts("shut-in-worker.js", "breaks.mjs"), ...filesOf("lib/"), "copy.js": copy, "plugins.json": JSON.stringify({ ours: [own], files: ["copy.js"] }) };
  return { "index.html": pageWith(`/${page}`, '<body><script src="/tells.js"></script>'), ...scripts(page, "seen.js"), ...filesOf("lib/"), "visit.json": JSON.stringify({ visit: "copy", plugin: name, file: "shut-in-worker.js", ...visit }), ...more,
    ...Object.fromEntries(Object.entries(inside).map(([file, data]) => [`reader/1-0/${file}`, data])) };
}

test("party_quester draws what a copy of its built file draws, which counts as a stranger's", { skip }, async (t) => {
  const files = beside("party_quester", "party-quester.js", { names: NAMES }, { "picture.png": picture("nothing.png") });
  const { both, withParty: [ownWith, copyWith], from, frames } = await played(t, files, folderFor(t));
  assert.deepEqual([from, frames], [["leafpeek", "file"], 2]);
  assert.deepEqual(both.map(([what]) => what), ["the start", "a typed number", "no number", "a click", "no party"]);
  for (const [what, [its, copied]] of both) assert.deepEqual(copied, its, what);
  assert.ok(NAMES.slice(1).every((name) => JSON.stringify(ownWith).includes(name) && !JSON.stringify(copyWith).includes(name)));
  assert.deepEqual(copyWith, both.at(-1)[1][0], "it goes on as without a party");
  const drawn = new Set(both.map(([, [its]]) => JSON.stringify(its.web_panel)));
  assert.ok(drawn.size >= 4, "it hardly drew anything else");
});

/** Over the second row of the shop in shop.png, as another window lies there. */
const OVER_A_ROW = [812, 512, 400, 72];
/** The shop's first line alone has names in it: as LeafPeek's own plugin has them, and as its copy does. */
const SHOP_S_NAMES = ["Made wares 4 Sale by Quarmby7", "? by ?"];

test("debugger draws what a copy of its built file draws, but for what needs other players' names", { skip }, async (t) => {
  const pictures = [
    { address: "/description.png", has: ["Iron Ore", "Iron Ore"] },
    { address: "/npc.png", has: ["shop", "shop"] },
    { address: "/nothing.png", has: ["", ""] },
    { address: "/shop.png", has: SHOP_S_NAMES, names: SHOP_S_NAMES },
    { address: "/shop.png", covers: [OVER_A_ROW], has: ["Blue Moon, 1 for 1,111 mesos, 5 left, from", "2. covered"], apart: true },
  ];
  const files = beside("debugger", "debugger.js", { pictures }, Object.fromEntries([...new Set(["/nothing.png", ...pictures.map(({ address }) => address)])].map((address) => [address.slice(1), picture(address.slice(1))])));
  files["picture.png"] = picture("nothing.png");
  const { told: [description, npc, nothing, shop, covered], from } = await played(t, files, folderFor(t));
  assert.deepEqual(from, ["leafpeek", "file"]);
  for (const [what, [its, copied]] of Object.entries({ description, npc, nothing })) assert.deepEqual(copied, its, what);
  assert.notDeepEqual(shop[1], shop[0]);
  assert.deepEqual(shop[1], JSON.parse(JSON.stringify(shop[0]).replaceAll(...SHOP_S_NAMES)));
  // Without them nothing says that it is the same shop, so what was read there before is not shown
  const [its, copied] = covered.map(({ panel }) => JSON.stringify(panel));
  assert.match(its, /2\. Blue Moon, 1 for 1,111 mesos, 5 left, from \d+ s ago/);
  assert.match(copied, /2\. covered/);
});

test("progression_tracker draws what a copy of its built file draws", { skip }, async (t) => {
  const [before, after] = [1, 2].map((number) => readFileSync(join(TREE, `rust/books/pictures/story-panels-00${number}-own-mac.png`))); // the second has a message of mesos more, and the inventory
  const { both, from } = await played(t, beside("progression_tracker", "progression-tracker.js", {}, { "picture.png": before, "before.png": before, "after.png": after }), folderFor(t));
  assert.deepEqual([from, both.map(([what]) => what)], [["leafpeek", "file"], ["the start", "a session", "the gains", "a pause", "the end"]]);
  for (const [what, [its, copied]] of both) assert.deepEqual(copied, its, what);
  assert.equal(new Set(both.map(([, [{ panel }]]) => JSON.stringify(panel))).size, 5);
  assert.deepEqual(both.at(-1)[1][0].gained.mesos, 1380);
});
