// What LeafPeek shows of what is kept while no game is shared, with the program that is given out. The tests in rust/web/src/page.rs ask the same of all but the Market Analyzer's records: only in this
// program do they lie in memory, as in a browser. This one runs in Node, so it needs no browser. After a fault: after-a-fault.test.mjs.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { readFileSync, readdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";
import { pathToFileURL } from "node:url";
import { TREE } from "../../tools/program-parts.mjs";
import { BUILT, TESTS, folderFor, noLibrary, noReader, reader } from "./page.mjs";
import { rowsOf } from "./records.mjs";

const RECORDS = "plugin-data/market_analyzer/scans.sqlite3";
const to = (message) => ({ plugin: "market_analyzer", ...message });
const SEARCH = to({ type: "input", id: "search", text: "Garnet" }), UNFOLD = to({ type: "click", id: "item 1 Opal" });

/** What version 0.4.0 had kept: path and content. */
function keptBefore() {
  const top = join(TESTS, "from_0_4_0", "folder"), files = readdirSync(top, { recursive: true, withFileTypes: true }).filter((one) => one.isFile()).map((one) => join(one.parentPath, one.name));
  return Object.fromEntries(files.map((file) => [file.slice(top.length + 1).replaceAll("\\", "/"), readFileSync(file).toString("base64")]));
}

const changed = (before, after) => [...new Set([...Object.keys(before), ...Object.keys(after)])].filter((path) => before[path] !== after[path]);
const states = (view) => Object.fromEntries(view.plugins.map(({ name, on, started, without_game }) => [name, { on, started, without_game }]));
const market = (view) => view.plugins.find(({ name }) => name === "market_analyzer");
const section = (view, title) => market(view).web_panel.find((part) => part.title === title);
const recorded = (view) => section(view, "Items recorded").parts.find(({ id }) => id === "items").rows.map(({ id, detail }) => [id, JSON.stringify(detail)]);

test("LeafPeek shows what was recorded, can be searched, runs no other plugin and changes none of their files", { skip: noLibrary() || noReader() }, async (t) => {
  const { OWN } = await import(pathToFileURL(join(BUILT, "reader", "plugins", "own.js")));
  const folder = folderFor(t), kept = keptBefore(), [asked, answer, wasm] = ["what.json", "answer.json", "leafpeek.wasm"].map((name) => join(folder, name));
  writeFileSync(wasm, reader().files["leafpeek.wasm"]);
  writeFileSync(asked, JSON.stringify({ wasm, library: BUILT, kept, plugins: OWN.map((name) => join(TREE, "plugins", "built", `${name}.js`)), types: [UNFOLD, SEARCH] }));
  execFileSync(process.execPath, [join(TESTS, "reader_page", "looking-node.mjs"), asked, answer], { stdio: ["ignore", "inherit", "inherit"], timeout: 120_000 });
  const { first, second, typed, begun } = JSON.parse(readFileSync(answer, "utf8"));

  const held = { on: false, started: true, without_game: undefined };
  const looks = { debugger: held, market_analyzer: { on: true, started: true, without_game: true }, party_quester: held, progression_tracker: held };
  for (const { views, started } of [first, second, typed]) for (const view of views) assert.deepEqual([states(view), started, view.notices], [looks, [], []]);

  // All that stands there is from what was kept
  const [all, unfolded] = typed.views.slice(0, 2).map(recorded);
  assert.deepEqual(all.map(([id]) => id), ["Opal", "Blue Avenger", "Red Potion", "Leaf", "Work Gloves", "Garnet"].map((name) => `item 1 ${name}`));
  assert.match(all[0][1], /Opening/);
  assert.doesNotMatch(unfolded[0][1], /Opening/);
  const found = typed.views[2], price = { price: 1100 };
  assert.ok(section(typed.views[0], "Garnet") === undefined && JSON.stringify(section(found, "Garnet")).includes(JSON.stringify(price).slice(1, -1)));

  // The first opening brings the records up to this version, without losing one. After that nothing changes any more, and no search is kept
  assert.deepEqual(changed(kept, first.after), [RECORDS]);
  const rows = (files) => rowsOf(Buffer.from(files[RECORDS], "base64"));
  assert.deepEqual([rows(first.after).visits.length, rows(first.after).listings.length], [rows(kept).visits.length, rows(kept).listings.length]);
  assert.deepEqual([changed(first.after, second.after), changed(first.after, typed.after)], [[], []]);

  // One that begins runs them all, and its view has the word nowhere
  assert.deepEqual(begun.started, [...OWN]);
  assert.ok(begun.views.every((view) => view.plugins.every(({ on }) => on) && !JSON.stringify(view).includes("without_game")));
});
