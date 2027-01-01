// A plugin from a file on the small page, beside LeafPeek's whole reader in a real browser: a player picks it, looks, loads it, sees it draw, finds it again at the next visit, goes back to LeafPeek's own, updates and removes it, with
// two tabs too. What the page says of a refusal and of a fault comes from LeafPeek's own words here, which the page's tests only make up (web/library/test/pages/load-plugin.test.tsx).
import assert from "node:assert/strict";
import { existsSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";
import { program } from "../../tools/browser.mjs";
import { PAGE, everything } from "../../tools/reader-page.mjs";
import { debugged, forDebugging } from "./debugged.mjs";
import { folderFor, givenOut, noBrowser, noLibrary, noReader, picture, reader, script } from "./page.mjs";

const skip = noBrowser() || noLibrary() || noReader() || (existsSync(join(PAGE, "index.html")) ? false : "the small page is not built: npm run build:reader-page");
const head = (name, more) => `/* leafpeek-plugin\nname: ${name}\n${more}\n*/\n`;
/** Its first line is a sign for the page, which hears it wherever the code runs but in the frame of a plugin that is shut in. There the kit has taken the channel away, and the page sees the frame's start instead. */
const mine = (version, reads) => `${head("progression_tracker", `title: My Tracker\nversion: ${version}\nkit: 1\nreads: [${reads}]`)}try { new BroadcastChannel("ran").postMessage("its code runs"); } catch {}
const began = Date.now();
export default async ({ draw, files }) => {
  const run = Number(await files.read("runs.txt") ?? 0) + 1;
  await files.write("runs.txt", String(run));
  draw(() => [{ type: "notice", text: "Mine, version ${version}, run " + run + ", began at " + began }]);
};`;
const FILES = {
  "mine.js": mine("1.0.0", ""), "newer-version.js": mine("1.1.0", "shop"),
  "large.js": mine("1.0.0", "") + " ".repeat(2_000_000), "no-plugin.js": "alert(1);", "newer.js": `${head("other", "title: Other\nversion: 1.0.0\nkit: 2\nreads: []")}`,
  "steers.js": head("other", 'title: "\\u202Eother"\nversion: 1.0.0\nkit: 1\nreads: []'),
  "fails.js": `${head("market_analyzer", "title: Fails\nversion: 1.0.0\nkit: 1\nreads: []")}export default () => { throw new Error("made to fail"); };`,
};

/** The small page with the player's script before its own, and a folder for the browser. */
async function smallPage(t) {
  const { version, files: its } = reader(), files = everything(PAGE, version, its), page = files["index.html"].toString("utf8");
  assert.ok(page.includes("<head>"));
  Object.assign(files, FILES, { "index.html": page.replace("<head>", '<head><script src="/tells.js"></script><script src="/load-plugin.js"></script>'), "load-plugin.js": script("load-plugin.js"), "picture.png": picture("canvas.png") });
  const plays = (visit) => { files["visit.json"] = JSON.stringify({ visit }); };
  return { given: await givenOut(t, files), profile: join(folderFor(t), "profile"), plays };
}

test("a plugin from a file goes the whole way on the page: picked, looked at, loaded, there again, set back, updated, removed without its data and with them", { skip }, async (t) => {
  const { given, profile, plays } = await smallPage(t), told = [];
  for (const visit of ["picks, looks, loads, and it draws", "is there again, goes back, returns, is updated and removed", "has only its data, gets them back, and is removed with them", "is gone"]) {
    plays(visit);
    told.push((await given.visit(profile, () => given.get(180), { gently: true })).what);
  }
  const [first, second, third, last] = told, [large, none, newer, steers] = first.refused;
  assert.match(large, /^✕“large\.js” was not loaded\.The file is too large\./);
  assert.match(none, /This file is no plugin for LeafPeek\./);
  assert.match(newer, /made for a newer LeafPeek/);
  assert.match(steers, /Something in this file is wrong.*“the manifest: its 'title' has to have letters that can be seen/);
  for (const words of ["“My Tracker”", "1.0.0", "“mine.js”", "It takes the place of LeafPeek's own Progression Tracker", "LeafPeek does not know who wrote this plugin"]) assert.ok(first.asked.includes(words), first.asked);
  // No code of it ran before "Load", though LeafPeek was starting plugins. Afterwards the same sign is there, and the last visit shows that the other one would have been heard
  assert.ok(!first.before.kept && !first.before.started.includes("progression_tracker") && first.before.ran === 0, JSON.stringify(first.before));
  assert.deepEqual([first.after.began, first.after.started.filter((name) => name === "progression_tracker").length, first.after.ran], [true, 1, 0]);
  assert.match(first.fails, /Does not run\. LeafPeek's own Market Analyzer has its place back\..*“Market Analyzer” could not start\. It said: “.*made to fail/);
  assert.match(first.list, /Runs\. Needs about \d+ ms each time LeafPeek looks at the game\.Version 1\.0\.0\. Loaded from a file, for the place of LeafPeek's own Progression Tracker\./);
  assert.deepEqual(second.fresh, ["Shops of the game's own characters: their items and prices"]);
  assert.match(third.warned, /still has data of an earlier plugin with the same name, “My Tracker”\. This one gets them\./);
  assert.match(third.question, /This cannot be undone\. LeafPeek's own Progression Tracker keeps everything that it has\./);
  assert.deepEqual(last, { own: true, ran: 1 });
});

test("of two tabs only the first runs plugins and can load one, and once it is closed the second has the plugin with what it kept", { skip }, async (t) => {
  const { given, profile, plays } = await smallPage(t), next = async (where) => { const answer = await given.get(); assert.equal(answer.where, where); return answer.what; };
  plays("is the first of two tabs");
  await given.visit(profile, async () => {
    const mine = ({ started }) => started.filter((name) => name === "progression_tracker").length;
    assert.equal(mine(await next("/told")), 1);
    const tools = await debugged(profile, given.address);
    try {
      plays("is the second of two tabs");
      await tools.tab(given.address);
      assert.deepEqual(await next("/waits"), { started: [], frames: 0, asleep: true, listed: false });
      assert.ok(await tools.run('document.querySelectorAll("iframe").length') > 0);
      await tools.closes();
      assert.equal(mine(await next("/told")), 1);
    } finally {
      tools.close();
    }
  }, { start: forDebugging(program(), 2000) });
});
