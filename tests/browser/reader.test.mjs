// LeafPeek's whole reader in a web page, in a real browser with a made picture. A canvas stands in for the game's window, so nothing of a screen is taken. It shows what it read, keeps a player's files though the browser is
// killed, lets one tab take them over from another, gives nobody else a picture with a name in it, and reaches nothing but its own files. What a kill in the middle of a save does is in store.test.mjs.
import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";
import { gunzipSync } from "node:zlib";
import { PAGE, everything, listening, serverOf } from "../../tools/reader-page.mjs";
import { TESTS, afterwards, closed, filesOf, folderFor, givenOut, noBrowser, noLibrary, noReader, pageWith, picture, played, reader, script, scripts } from "./page.mjs";
import { pixelsOf } from "../../tools/pixels.mjs";

const skip = noBrowser() || noLibrary() || noReader();
const LIMIT = 180; // seconds for one visit
const { version, files: READER } = skip ? {} : reader();
const LIBRARY = filesOf("lib/");
/** The reader's files under this version, with more beside them. */
const under = (name, more = {}) => Object.fromEntries(Object.entries({ ...READER, ...more }).map(([file, data]) => [`reader/${name}/${file}`, data]));

test("the small page reads a canvas and shows what it read", { skip: skip || (existsSync(join(PAGE, "index.html")) ? false : "the small page is not built: npm run build:reader-page") }, async (t) => {
  const files = everything(PAGE, version, READER), page = files["index.html"].toString("utf8");
  assert.ok(page.includes("</body>"));
  Object.assign(files, { "index.html": page.replace("</body>", '<script type="module" src="/try.js"></script></body>'), "picture.png": picture("canvas.png"), "try.js": script("try.js") });
  const seen = await played(t, files, folderFor(t));
  assert.match(seen.overview, /41/);
  assert.deepEqual(seen.troubles, []);
  // Only what a plugin that is on needs is read
  const leftOut = "not read, since no plugin that is on needs it";
  const panels = JSON.parse(readFileSync(join(TESTS, "..", "web", "library", "src", "read", "panels.json"), "utf8")).map((panel) => panel.shown_as);
  assert.deepEqual(Object.keys(seen.needed).sort(), panels.sort());
  assert.ok(!Object.values(seen.needed).includes(leftOut), JSON.stringify(seen.needed));
  assert.deepEqual(Object.keys(seen.unneeded).filter((panel) => seen.unneeded[panel] === leftOut), ["Gain messages"]); // Party Quester, which is on, reads the inventory and shops
  assert.ok(seen.debuggerPage.includes("Blue Moon") && seen.debuggerPage.includes("Kerning City"));
  assert.match(seen.numbers, /^\d\.\d pictures a second · \d+ ms for the last · 2560 × 1440/);
  assert.deepEqual(seen.links, { "the list": ["packages.json", READER["packages.json"].toString()], "the texts of their licences": ["licences.txt", READER["licences.txt"].toString()] });
  assert.deepEqual([seen.after, seen.shares], ["Ready.", 2]);
  assert.deepEqual(seen.share, { surface: "window" }); // from the share kit through the worker into LeafPeek, and back in the view
});

test("the reader's worker reaches nothing but what lies beside it", { skip: noBrowser() }, async (t) => {
  // The browser's policy is that of the file that a worker was loaded from, so another worker beside the reader's shows it
  const other = serverOf({ open: "open" }), port = await listening(other);
  afterwards(t, () => closed(other));
  const ways = ["/index.html", "/reader.json", "/reader/2-0/worker.js", "/reader/1-0/../2-0/worker.js", `http://127.0.0.1:${port}/open`, "https://example.invalid/", `ws://127.0.0.1:${port}/open`];
  const { beside, ...found } = await played(t, {
    "index.html": pageWith("/doors-page.js"), ...scripts("doors-page.js"), "reader.json": "{}", "doors.json": JSON.stringify({ worker: "/reader/1-0/doors.js", beside: "/reader/1-0/packages.json", ways }),
    "reader/1-0/doors.js": script("doors.js"), "reader/1-0/packages.json": "[]", "reader/2-0/worker.js": "// another version" }, folderFor(t));
  assert.equal(beside, "open");
  assert.deepEqual(Object.keys(found).sort(), [...ways, "script"].sort());
  assert.ok(!Object.values(found).includes("open"), JSON.stringify(found));
});

test("settings, a session and a shop are there after the browser was killed, and with another version", { skip }, async (t) => {
  const versions = [version, `${version}-another`], more = scripts("refusing-worker.js"), profile = join(folderFor(t), "profile");
  const files = { "index.html": pageWith("/kept.js", '<script src="/tells.js"></script>'), ...scripts("kept.js", "held-store.js"), "picture.png": picture("canvas.png"), ...LIBRARY, ...under(versions[0], more), ...under(versions[1], more) };
  const page = await givenOut(t, files), told = [];
  for (const [visit, wanted] of [[1, "/kill"], [2, "/told"]]) {
    files["visit.json"] = JSON.stringify({ visit, versions });
    const { where, what } = await page.visit(profile, () => page.get(LIMIT));
    assert.equal(where, wanted, JSON.stringify(what));
    told.push(what);
  }
  const [{ stored, waited, ...first }, { debugger: turned, ...second }] = told;
  // Milliseconds. Usually it is about one second, and on a busy computer more: a save that ends while LeafPeek reads a picture seems to have taken that long too, and the pause is ten times that
  assert.ok(waited < 35_000, `${waited}`); // the longest pause (keeping.ts), and some time for the save itself
  assert.deepEqual(first, { databases: 0, nothing: null, empty: true, taken: { taken: true } });
  assert.equal(stored.format, 2);
  assert.deepEqual(stored.listed, stored.paths);
  for (const path of ["settings/plugins/market_analyzer.yaml", "plugin-data/market_analyzer/scans.sqlite3", "plugin-data/progression_tracker/current.json"]) assert.ok(stored.paths.includes(path), path);
  assert.deepEqual(stored.paths.filter((path) => path.startsWith("logs/") || path.endsWith("-journal")), []);
  const [[off, ...offKept], [again, ...againKept], [still, ...stillKept]] = turned;
  assert.deepEqual([off, again, still], [false, false, true]);
  assert.deepEqual(offKept, [null, "# Mine\n# Whether LeafPeek starts this plugin. (true or false; default: false)\nstarted: false\n"]);
  assert.deepEqual(againKept, stillKept);
  assert.ok(againKept[0] === null && againKept[1].endsWith("default: false)\nstarted: true\n"), againKept[1]);
  assert.deepEqual(second, {
    days: 14, empty: false, session: true, finished: [null, "ended", false], after: 15, again: null,
    refused: { why: "a made-up full disk", stage: "ready", held: true, days: 15 }, waits: { held: true, over: false }, saved: { why: null, stage: "ended", days: 16 },
    copies: Array(2).fill({ gone: null, asked: false, finished: null, days: 16, whole: true }),
    older: { asked: false, finished: null, days: 16, format: 2 },
    chosen: { lost: ["settings/plugins/market_analyzer.yaml"], stage: "loading", older: 3000, has: ["settings/plugins/market_analyzer.yaml"], same: true, state: "on", other: null, finished: null, days: 16, since: false },
    damaged: { lost: ["settings/plugins/market_analyzer.yaml"], stage: "loading", same: true, days: second.damaged.days, finished: null },
    newer: { stage: "loading", state: "off", finished: null, same: true },
    deleted: { why: "the browser has deleted what was kept, or lost it", finished: null, databases: 0, second: null, left: null } });
  assert.ok(![14, 15, 16].includes(second.damaged.days)); // the setting's own value again, since its file was lost
});

test("one reader takes the data over from another, and no two have them at once", { skip }, async (t) => {
  // With a setting that was changed a moment before, when two ask at once and in either order, after a kill in the middle of a save, and from a reader that still loads
  const { seen: { afterAKill, ...seen }, notes } = await played(t, { "index.html": pageWith("/takeover.js"), ...scripts("takeover.js"), "visit.json": JSON.stringify({ version }), ...LIBRARY,
    ...under(version, scripts("noting-worker.js")) }, folderFor(t));
  assert.ok([18, 19].includes(afterAKill), `${afterAKill}`); // the save that was cut short is there whole or not at all
  const [order] = seen.atOnce; // when two ask in the same moment, either order is right
  assert.ok(["stood in line", "gave them on"].includes(order), order);
  // How the one that is not left with the data gave way, the setting, and how many hold the data
  assert.deepEqual(seen, { before: [false, "waiting"], taken: [true, 15], atOnce: [order, 16, 1], whileTheFirstWaits: ["stood in line", 17, 1], onceTheFirstHasThem: ["gave them on", 18, 1], whileLoading: [true, true] });
  const spans = Object.values(Object.groupBy(notes, ({ who }) => who)).map((its) => ({ begins: its[0].at, ends: its.at(-1).at, whats: its.map(({ what }) => what) }));
  assert.equal(spans.length, order === "stood in line" ? 9 : 10); // of eleven readers: one that only stood in line never had the data
  for (const { whats } of spans) assert.ok(whats[0] === "got" && whats.slice(1).every((what, n) => ["saves", "saved"].includes(what) || (what === "frees" && n === whats.length - 2)), `${whats}`); // it saves only while it has the part
  const clocks = 1; // millisecond: each worker's clock is rounded by itself
  spans.sort((one, other) => one.begins - other.begins);
  assert.ok(spans.slice(1).every(({ begins }, n) => spans[n].ends <= begins + clocks), JSON.stringify(spans));
});

test("a picture for somebody else holds no known name", { skip }, async (t) => {
  // Pixel for pixel from the whole reader: the worker's canvas, LeafPeek's places and the page. What is made of two pictures that differ in the names alone is the same
  const asked = [["/names-1.png", "window"], ["/names-2.png", "window"], ["/names-1.png", "monitor"]];
  const [one, other, wholeScreen] = await played(t, { "index.html": pageWith("/taken.js"), ...scripts("taken.js"), "what.json": JSON.stringify({ worker: `/reader/${version}/worker.js`, pictures: asked }),
    "names-1.png": picture("names-1.png"), "names-2.png": picture("names-2.png"), ...LIBRARY, ...under(version) }, folderFor(t));
  assert.deepEqual([wholeScreen.taken, wholeScreen.why], [false, "not a window"]);
  for (const made of [one, other]) {
    assert.deepEqual([made.taken, made.found, made.level], [true, true, 41]);
    assert.ok(made.waited >= 1000, `${made.waited}`);
  }
  const drawn = [1, 2].map((names) => pixelsOf(picture(`names-${names}.png`)));
  assert.ok(!Buffer.from(drawn[0].data.buffer).equals(Buffer.from(drawn[1].data.buffer)));
  // The same parts as Python covered, whatever the canvas does to their colours. The first picture is of a single colour with the shown parts, the second one is the whole, both with the hidden parts covered last
  const { colour, places } = JSON.parse(gunzipSync(readFileSync(join(TESTS, "browser", "python.json.gz"))));
  const { data, width, height } = drawn[0], cover = Buffer.from([...colour, 255]), whole = Buffer.from(data.buffer), alone = Buffer.alloc(whole.length, cover);
  const each = ([x, y, wide, high], does) => { for (let row = y; row < y + high; row += 1) does((row * width + x) * 4, (row * width + x + wide) * 4); };
  for (const place of places.shown) each(place, (from, to) => whole.copy(alone, from, from, to));
  for (const place of places.hidden) each(place, (from, to) => [alone, whole].forEach((its) => its.fill(cover, from, to)));
  for (const [which, expected] of [["covered", alone], ["nearlyWhole", whole]]) {
    const [mine, its] = [one, other].map((made) => pixelsOf(Buffer.from(made[which], "base64")));
    assert.deepEqual([mine.width, mine.height], [width, height]);
    assert.ok(Buffer.from(mine.data.buffer).equals(Buffer.from(its.data.buffer)), `${which}: a name can be told from what is given out`);
    let otherwise = 0, far = 0;
    for (let at = 0; at < expected.length; at += 4) {
      const parts = [0, 1, 2];
      if (parts.every((part) => mine.data[at + part] === colour[part]) !== parts.every((part) => expected[at + part] === colour[part])) otherwise += 1;
      for (const part of parts) far = Math.max(far, Math.abs(mine.data[at + part] - expected[at + part]));
    }
    assert.ok(otherwise < (width * height) / 10_000, `${which}: ${otherwise} pixels are covered here and not there`);
    assert.ok(far <= 6, `${which}: a colour is ${far} away`);
  }
});
