// "Manage plugins" on the small page, beside LeafPeek's whole reader in a real browser: a player picks a file, looks, loads it, sees it draw, finds it again at the next visit, goes back, updates and removes it. What the page
// says of a refusal comes from LeafPeek's own words here, which the page's tests only make up (web/library/test/pages/load-plugin.test.tsx).
import assert from "node:assert/strict";
import { existsSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";
import { PAGE, everything } from "../../tools/reader-page.mjs";
import { folderFor, givenOut, noBrowser, noLibrary, noReader, picture, reader, script } from "./page.mjs";

const skip = noBrowser() || noLibrary() || noReader() || (existsSync(join(PAGE, "index.html")) ? false : "the small page is not built: npm run build:reader-page");
const head = (name, more) => `/* leafpeek-plugin\nname: ${name}\n${more}\n*/\n`;
const mine = (version, reads) => `${head("progression_tracker", `title: My Tracker\nversion: ${version}\nkit: 1\nreads: [${reads}]`)}export default async ({ draw, files }) => {
  const run = Number(await files.read("runs.txt") ?? 0) + 1;
  await files.write("runs.txt", String(run));
  draw(() => [{ type: "notice", text: "Mine, version ${version}, run " + run }]);
};`;
const FILES = {
  "mine.js": mine("1.0.0", ""), "newer-version.js": mine("1.1.0", "shop"),
  "large.js": mine("1.0.0", "") + " ".repeat(2_000_000), "no-plugin.js": "alert(1);", "newer.js": `${head("other", "title: Other\nversion: 1.0.0\nkit: 2\nreads: []")}`,
  "steers.js": head("other", 'title: "\\u202Eother"\nversion: 1.0.0\nkit: 1\nreads: []'),
};

test("a plugin from a file goes the whole way on the page: picked, looked at, loaded, there again, set back, updated, removed", { skip }, async (t) => {
  const { version, files: its } = reader(), files = everything(PAGE, version, its), page = files["index.html"].toString("utf8");
  assert.ok(page.includes("<head>"));
  Object.assign(files, FILES, { "index.html": page.replace("<head>", '<head><script src="/tells.js"></script><script src="/manage-plugins.js"></script>'), "manage-plugins.js": script("manage-plugins.js"), "picture.png": picture("canvas.png") });
  const given = await givenOut(t, files), profile = join(folderFor(t), "profile"), told = [];
  for (const visit of ["picks, looks, loads, and it draws", "is there again, goes back, returns, is updated and removed", "is gone"]) {
    files["visit.json"] = JSON.stringify({ visit });
    told.push((await given.visit(profile, () => given.get(180), { gently: true })).what);
  }
  const [first, second, third] = told, [large, none, newer, steers] = first.refused;
  assert.match(large, /^✕“large\.js” was not loaded\.The file is too large\./);
  assert.match(none, /This file is no plugin for LeafPeek\./);
  assert.match(newer, /made for a newer LeafPeek/);
  assert.match(steers, /Something in this file is wrong.*“the manifest: its 'title' has to have letters that can be seen/);
  for (const words of ["“My Tracker”", "1.0.0", "“mine.js”", "It takes the place of LeafPeek's own Progression Tracker", "LeafPeek does not know who wrote this plugin"]) assert.ok(first.asked.includes(words), first.asked);
  assert.ok(first.before);
  assert.match(first.list, /Runs\. Needs about \d+ ms each time LeafPeek looks at the game\.Version 1\.0\.0\. Loaded from a file, for the place of LeafPeek's own Progression Tracker\./);
  assert.deepEqual(second.fresh, ["Shops of the game's own characters: their items and prices"]);
  assert.match(second.warned, /This cannot be undone\. LeafPeek's own Progression Tracker keeps everything that it has\./);
  assert.deepEqual(third, { own: true });
});
