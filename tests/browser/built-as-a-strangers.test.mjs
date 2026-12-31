// LeafPeek's own plugin and a copy of its built file under another name, which counts as a stranger's: both draw the same. So a stranger can build what LeafPeek builds, and LeafPeek's own gets nothing that a stranger's does not,
// but for other players' names (`NAMES_OF_OTHERS` in rust/host/src/plugins/names_of_others.rs): what a page hands over, such as a party, does not reach a stranger's.
import assert from "node:assert/strict";
import { test } from "node:test";
import { filesOf, folderFor, noBrowser, noLibrary, noReader, pageWith, picture, played, reader, scripts } from "./page.mjs";

const skip = noBrowser() || noLibrary() || noReader();
const NAMES = ["Mjirthagon", "Pljinkettsby", "Vexqrell"];

for (const name of ["party_quester"]) {
  test(`${name} draws what a copy of its built file draws, which counts as a stranger's`, { skip }, async (t) => {
    const own = `own-${name}.js`, text = String(reader().files[own]), title = /^title: (.*)$/m.exec(text)[1];
    const copy = text.replace(`\nname: ${name}\n`, "\nname: copy_of_it\n").replace(`\ntitle: ${title}\n`, "\ntitle: A copy\n");
    assert.equal(copy.split("\n").filter((line, at) => line !== text.split("\n")[at]).length, 2, "only its name and its title are others");
    const inside = { ...reader().files, ...scripts("shut-in-worker.js", "breaks.mjs"), ...filesOf("lib/"), "copy.js": copy, "plugins.json": JSON.stringify({ ours: [own], files: ["copy.js"] }) };
    const { both, withParty: [ownWith, copyWith], from, frames } = await played(t, { "index.html": pageWith("/party-quester.js", '<body><script src="/tells.js"></script>'), ...scripts("party-quester.js"), ...filesOf("lib/"), "picture.png": picture("nothing.png"),
      "visit.json": JSON.stringify({ visit: "copy", names: NAMES, file: "shut-in-worker.js" }), ...Object.fromEntries(Object.entries(inside).map(([file, data]) => [`reader/1-0/${file}`, data])) }, folderFor(t));
    assert.deepEqual([from, frames], [["leafpeek", "file"], 2]);
    assert.deepEqual(both.map(([what]) => what), ["the start", "a typed number", "no number", "a click", "no party"]);
    for (const [what, [its, copied]] of both) assert.deepEqual(copied, its, what);
    assert.ok(NAMES.slice(1).every((name) => JSON.stringify(ownWith).includes(name) && !JSON.stringify(copyWith).includes(name)));
    assert.deepEqual(copyWith, both.at(-1)[1][0], "it goes on as without a party");
    const drawn = new Set(both.map(([, [its]]) => JSON.stringify(its.web_panel)));
    assert.ok(drawn.size >= 4, "it hardly drew anything else");
  });
}
