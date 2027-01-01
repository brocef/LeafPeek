// What the plugin kit makes of a plugin's lists is what LeafPeek's own check takes, and `room` counts as that check does. `leafpeek-dev check-drawing` is the check.
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { existsSync, readFileSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { play, state } from "@leafpeek/plugin-kit/testing";
import { TONES_OF_COLOURS, withoutOldRows } from "../../web/plugin-kit/src/old-rows.ts";
import everyPart from "../../web/plugin-kit/test/plugins/every-part.js";

const TREE = join(import.meta.dirname, "..", "..");
const own = join(homedir(), ".cargo", "bin", process.platform === "win32" ? "cargo.exe" : "cargo");
const CARGO = existsSync(own) ? own : "cargo";
const RUST = join(TREE, "rust"); // only there cargo sees which compiler counts
const env = { ...process.env, CARGO_NET_OFFLINE: "true" }; // no test asks the internet
const skip = spawnSync(CARGO, ["--version"], { cwd: RUST, stdio: "ignore" }).status === 0 ? false : "there is no cargo on this computer, which builds the check (CONTRIBUTING.md)";

/** What the check says of each drawing. */
function checked(drawings, groups = []) {
  const input = drawings.map((drawing) => `${JSON.stringify(drawing)}\n`).join("");
  const done = spawnSync(CARGO, ["dev", "check-drawing", ...groups], { cwd: RUST, env, input, encoding: "utf8", maxBuffer: 1 << 26 });
  const answers = done.stdout.trim().split("\n").filter(Boolean).map((line) => JSON.parse(line));
  assert.equal(answers.length, drawings.length, `the check gave ${answers.length} answers of ${drawings.length} and ended with ${done.signal ?? done.status}: ${done.stderr}`);
  assert.equal(done.status, answers.some((answer) => "refused" in answer) ? 1 : 0, done.stderr);
  return answers;
}

test("a row from before there were parts becomes in an answer book what LeafPeek makes of it", { skip, timeout: 900_000 }, () => {
  const old = (colour, parts = [{ text: "EXP gained" }, { button: "Pause", id: "Pause" }]) => ({ parts, colour });
  const words = readFileSync(join(RUST, "types", "src", "ui", "check", "words.rs"), "utf8");
  const colours = [.../COLOUR_TONES[^=]*= \[([^\]]*)\]/.exec(words)[1].matchAll(/"(#\w+)"/g)].map(([, colour]) => colour);
  assert.equal(colours.length, 9);
  assert.deepEqual(Object.keys(TONES_OF_COLOURS).sort(), [...colours].sort());
  const rows = [...colours.map((colour) => old(colour)), old("#FFE060"), old("#123456"), old("#ffffff", []), { type: "notice", text: "x" }];
  const drawing = { type: "draw", shapes: [], panel: rows, web_panel: rows.slice(0, 3), overview: rows.slice(3, 6), data: { parts: 1 } };
  const [{ drawn }] = checked([drawing], ["--drawn"]);
  const { panel, web_panel, overview, data } = withoutOldRows(drawing);
  assert.deepEqual({ panel, web_panel, overview, data }, { panel: drawn.panel, web_panel: drawn.web_panel, overview: drawn.overview, data: drawn.data });
  assert.equal(panel[0].type, "row");
});

const SETS = ["web_panel", "overview"];
const NOTHING = { shapes: 0, entries: 0, points: 0, letters: 0, ids: 0, buttons: 0 };

/** What `room` says of a drawing, its lists together. */
function roomOf({ shapes, panel, explains = [], ...drawing }) {
  const first = [...shapes, ...panel.map((part, at) => ({ ...part, explains: explains.filter((one) => one.at === at).flatMap(({ of }) => of) }))];
  let found;
  play((leafpeek) => {
    const rooms = [first, ...SETS.map((name) => drawing[name] ?? [])].map(leafpeek.room);
    found = rooms.reduce((all, one) => Object.fromEntries(Object.entries(all).map(([name, count]) => [name, count + one[name]])), NOTHING);
  }, [state()]);
  return found;
}

test("LeafPeek takes what the plugin with every part draws, and counts it as the kit does", { skip, timeout: 900_000 }, () => {
  const used = [state(), { type: "input", id: "search", text: "Item 11" }, { type: "page", id: "listings", offset: 50 }, { type: "click", id: "large" }];
  const [few, many] = [false, true].map((many_rows) => play(everyPart, used, { settings: { many_rows } }));
  assert.deepEqual([few.log, many.log], [[], []]);
  const drawings = [...few.drawings, ...many.drawings];
  const answers = checked(drawings);
  assert.deepEqual(answers, drawings.map(roomOf));
  // With many rows it is just under the limits, so that a kit that sends more than it should is refused
  const most = answers.at(-3);
  assert.ok(most.entries > 1450 && most.points > 3950 && most.letters > 19_000 && most.ids > 190, JSON.stringify(most));
});

test("the check refuses what is wrong, so that its yes means something", { skip, timeout: 900_000 }, () => {
  const draw = (panel) => ({ type: "draw", shapes: [], panel, data: null });
  const { last } = play(everyPart, [state()]);
  const [part, price, group, fine] = checked([draw([...last.panel, { type: "gauge" }]), draw([{ type: "stat", label: "x", value: { price: -1 } }]), draw([{ type: "notice", text: "x", when: { b: true } }]),
    draw([{ type: "notice", text: "x", when: { a: true } }])], ["a"]);
  assert.match(part.refused, /a part LeafPeek does not know$/);
  assert.match(price.refused, /^panel 1, stat, value: a price below 0$/);
  assert.match(group.refused, /names a group/);
  assert.equal(fine.entries, 1);
});

test("room counts every kind of drawing as LeafPeek does", { skip, timeout: 900_000 }, () => {
  const { cases } = JSON.parse(readFileSync(join(TREE, "tests", "ui_parts", "valid.json"), "utf8"));
  const facts = [["descriptions", "stat", "value_unread", { box: 1, stat: "STR" }], ["player_shop", "seller", "unread"]];
  cases.push({ name: "a part that explains one stat alone", message: { type: "draw", shapes: [], panel: [{ type: "notice", text: "x" }], explains: [{ at: 0, of: facts }], data: null } });
  const messages = cases.map(({ message }) => message);
  const groups = [...new Set(messages.flatMap(({ shapes, panel }) => [...shapes, ...panel].flatMap(({ when }) => Object.keys(when ?? {}))))];
  const answers = checked(messages, groups);
  // The forms from before there were parts are not the kit's: they have `parts` without a type, `box` and `text`
  const isOld = (value) => typeof value === "object" && value !== null && (("parts" in value && !("type" in value)) || ["box", "text"].includes(value.shape) || Object.values(value).some(isOld));
  let compared = 0;
  for (const [at, message] of messages.entries()) {
    assert.ok(!("refused" in answers[at]), `${cases[at].name}: ${answers[at].refused}`);
    if (isOld(message)) continue;
    compared += 1;
    assert.deepEqual(roomOf(message), answers[at], cases[at].name);
  }
  assert.ok(compared >= 20, `${compared} of ${messages.length} compared`);
});
