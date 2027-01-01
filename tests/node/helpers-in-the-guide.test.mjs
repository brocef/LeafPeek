// Every example in docs/plugins.md, "The kit's helpers", runs with the kit as it is built (npm run build:kit), and shows what the guide says of it.
import assert from "node:assert/strict";
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { after, test } from "node:test";
import { pathToFileURL } from "node:url";
import { event, play, state, tableTexts } from "@leafpeek/plugin-kit/testing";

const TREE = join(import.meta.dirname, "..", "..");
const guide = /\n## The kit's helpers\n([^]*?)\n## /.exec(readFileSync(join(TREE, "docs", "plugins.md"), "utf8").replaceAll("\r\n", "\n"))[1];
/** The example of each section, by the section's title. */
const examples = new Map(guide.split("\n### ").slice(1).map((section) => {
  const blocks = [...section.matchAll(/```js\n([^]*?)```/g)].map(([, code]) => code);
  const needs = /\nThe manifest needs (.*)\.\n/.exec(section)?.[1] ?? "";
  return [section.split("\n", 1)[0], { blocks, manifest: [...needs.matchAll(/`([^`]+)`/g)].map(([, line]) => line).join("\n") }];
}));

const folder = mkdtempSync(join(tmpdir(), "leafpeek-helpers-"));
after(() => rmSync(folder, { recursive: true, force: true, maxRetries: 10 }));
writeFileSync(join(folder, "package.json"), '{"type": "module"}');

const run = new Set();
/** What the panel shows after each message, and the shapes. With the lines of the manifest that the guide names, `play` tells of an event or a panel that they lack, and of a drawing that LeafPeek would refuse. */
function shown(title, messages, given) {
  const { blocks: [code, ...others], manifest } = examples.get(title);
  assert.deepEqual(others, [], `${title} has more than one example`);
  run.add(title);
  const file = join(folder, `${run.size}.js`);
  writeFileSync(file, `/* leafpeek-plugin\nname: example\ntitle: Example\nversion: 1.0.0\nkit: 1\n${manifest}\n*/\n${code}`);
  const { drawings, log } = play(pathToFileURL(file), messages, given);
  assert.deepEqual(log, [], title);
  return drawings.filter(Boolean);
}
const texts = ({ panel }) => panel.map((part) => part.text ?? part.pieces?.[0].text ?? part.value);
const at = (time, values = {}, more = {}) => state(values, { time, ...more });

const row = (name, place) => ({ name, id: null, category: null, count: 1, per_bundle: 1, price: 5, sold: false, place: [5, 156 + 40 * place, 199, 36] });
const shop = (rows, more = {}) => ({ title: "Wares", seller: "Ann", rows, covered: rows.map(() => null), price_end_covered: rows.map(() => false), text_in_view: rows.map(() => false), first_row_visible: true,
  last_row_visible: true, scroll_position: 0, own_open: null, buy_item: true, seller_unread: null, seller_letters: [], seller_info: true, ...more });

test("a rate, and time that does not count", () => {
  const gained = (time) => event("exp_progress", { amount: 100 }, time);
  const drawings = shown("A rate, and time that does not count", [gained(0), gained(20), at(20), gained(60), at(60), event("capture_paused", {}, 60), at(500), event("capture_resumed", {}, 1000), at(1000), at(1060)]);
  assert.deepEqual(drawings.map((drawing) => texts(drawing)[0]), ["not yet", { number: 12_000 }, { number: 12_000 }, { number: 12_000 }, { number: 6000 }]);
  // Begun anew in a pause: the pause goes on, and what comes after it counts from there
  const paused = event("capture_paused", {}, 20);
  const anew = shown("A rate, and time that does not count", [gained(0), paused, at(100), { type: "click", id: "Reset" }, event("capture_resumed", {}, 1000), gained(1000), gained(1060), at(1060)]);
  assert.deepEqual(texts(anew.at(-1))[0], { number: 6000 });
});

test("whether the player is there", () => {
  const still = Array.from({ length: 31 }, (_, number) => at(4 * number, { exp: 1 }));
  const drawings = shown("Whether the player is there", [...still, at(124, { exp: 2 })]);
  assert.deepEqual([29, 30, 31].map((number) => texts(drawings[number])), [["0 s"], ["Nobody seems to be there", "0 s"], ["124 s"]]);
});

test("the rows of a player's shop", () => {
  const [first, second] = [row("Leaf", 0), row("Red Potion", 1)];
  const areas = Object.fromEntries(["player_shop", "descriptions"].map((name) => [name, { x: 0, y: 0, width: 900, height: 900, reason: "", scale: 1 }]));
  const over = (name) => ({ equipment_numbers: [{ name, stats: null, enhancements: null, type: null, improved: null, gender: null, place: [100, 170, 200, 300], at_edge: false, mouse: [90, 165] }] });
  const covered = (time, values = {}) => at(time, { player_shop: shop([null, second]), ...values }, { areas });
  const tables = tableTexts(["items"], (file) => readFileSync(join(TREE, "leafpeek", "tables", file), "utf8"));
  // The leaf is sold while the mouse is on its place: a description of another item comes, twice before it counts
  const drawings = shown("The rows of a player's shop", [at(1, { player_shop: shop([first, second]) }, { areas }), covered(2), ...[3, 4, 5].map((time) => covered(time, over("Red Potion"))), at(6), at(9)], { tables });
  const known = ["page 1 of 1", "1: Leaf", "2: Red Potion"];
  assert.deepEqual(drawings.slice(0, 2).map(texts), [known, known]);
  assert.deepEqual(drawings[1].panel.map(({ tone }) => tone), [undefined, "remembered", "neutral"]);
  assert.deepEqual(drawings.slice(4).map(texts), [["page 1 of 1", "1: covered", "2: Red Potion"], [], []]);
});

test("a copy for a picture between two looks", () => {
  const [first, second, misread] = [row("Leaf", 0), row("Red Potion", 1), row("Blue Potion", 1)];
  const areas = { player_shop: { x: 0, y: 0, width: 900, height: 900, reason: "", scale: 1 } };
  const now = (time, rows, look) => ({ ...at(time, { player_shop: shop(rows) }, { areas }), type: "now", look });
  // The second row is misread between two looks, and the mouse covers both in the next one
  const drawings = shown("A copy for a picture between two looks", [now(1, [first, second], true), now(1.1, [first, misread], false), now(1.2, [null, second], true), now(1.3, [null, null], false)]);
  assert.deepEqual(drawings.map(texts), [["Leaf", "Red Potion"], ["Leaf", "Blue Potion"], ["Leaf", "Red Potion"], ["Leaf", "Red Potion"]]);
});

test("any other list under the mouse", () => {
  const slot = (name, count) => ({ name, count, id: null, empty: false, place: null, covered: name === null ? true : null, could_be: [] });
  const inventory = (...slots) => ({ inventory: { tab: "use", slots, mesos: null }, inventory_part: "whole" });
  const drawings = shown("Any other list under the mouse", [at(1, inventory(slot("Leaf", 3), slot("Red Potion", 9))), at(2, inventory(slot(null, null), slot("Red Potion", 9))), at(3), at(4, inventory(slot(null, null), slot("Red Potion", 9)))]);
  assert.deepEqual(drawings.map(texts), [["3 Leaf", "9 Red Potion"], ["3 Leaf", "9 Red Potion"], [], ["9 Red Potion"]]);
  assert.deepEqual(drawings[1].panel.map(({ tone }) => tone), ["remembered", "neutral"]);
});

test("places in the shop's window", () => {
  const areas = { player_shop: { x: 100, y: 50, width: 400, height: 900, reason: "", scale: 2 } };
  const [drawing] = shown("Places in the shop's window", [at(1, { player_shop: shop([]) }, { areas })]);
  assert.deepEqual(drawing.shapes, [{ shape: "line", x1: 110, y1: 522, x2: 110, y2: 594, tone: "good" }]);
});

test("whether a look is new", () => {
  const seen = (time, newest) => at(time, { player_shop: shop([]) }, { new_picture_time: newest });
  const drawings = shown("Whether a look is new", [at(1), seen(2, 2), seen(3, 2), seen(4, 4)]);
  assert.deepEqual(drawings.map((drawing) => texts(drawing)[0].number), [0, 1, 1, 2]);
});

test("the world and the channel in words", () => {
  const changed = (server, channel) => [event("whereabouts_changed", { server, channel, since: null }), at(1)];
  const drawings = shown("The world and the channel in words", [...changed("Windia", 3), ...changed("Windia", 5), ...changed(null, null)]);
  assert.deepEqual(drawings.map(texts), [["world Windia, channel 3"], ["channel 5"], ["the world is not known any more"]]);
});

test("names of players", () => {
  const seen = (seller, seller_letters = []) => at(1, { player_shop: shop([], { seller, seller_letters }), character_name_folded: "llona" });
  const drawings = shown("Names of players", [seen(null), seen("Ilona"), seen(null, [["W", 40]]), seen("Ann")]);
  assert.deepEqual(drawings.map((drawing) => texts(drawing)[0]), ["Whose shop is this?", "Your own shop", "Whose shop is this?", "Somebody else's shop"]);
});

test("no example of the guide was left out", () => {
  assert.deepEqual([...run].sort(), [...examples.keys()].sort());
});
