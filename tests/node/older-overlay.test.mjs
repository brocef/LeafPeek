// What a page of a made-up version 2 of the description sends to an overlay of version 1 (web/library/src/overlay/older.ts). The list of what is new is written by `cargo dev elements` from a changed copy of
// rust/types/src/ui/elements.json, as it would be for a real version 2, and the overlay's own check (`cargo dev check-view`) says whether it takes what is sent. No drawing may be refused, and nothing
// that stays may mean something else.
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { cpSync, existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { homedir, tmpdir } from "node:os";
import { join } from "node:path";
import { after, test } from "node:test";
import { pathToFileURL } from "node:url";
import { older } from "../../web/library/dist/overlay/older.js";

const TREE = join(import.meta.dirname, "..", "..");
const own = join(homedir(), ".cargo", "bin", process.platform === "win32" ? "cargo.exe" : "cargo");
const CARGO = existsSync(own) ? own : "cargo";
const RUST = join(TREE, "rust"); // only there cargo sees which compiler counts
const env = { ...process.env, CARGO_NET_OFFLINE: "true" }; // no test asks the internet
const skip = spawnSync(CARGO, ["--version"], { cwd: RUST, stdio: "ignore" }).status === 0 ? false : "there is no cargo on this computer, which builds the check (CONTRIBUTING.md)";
const dev = (words, input) => spawnSync(CARGO, ["dev", ...words], { cwd: RUST, env, input, encoding: "utf8", maxBuffer: 1 << 28 });

const SOURCE = "rust/types/src/ui/elements.json", LIST = "web/library/src/overlay/elements.ts";
const GOES = { without: "the part goes" }, HARMLESS = { without: "harmless" };
/** What version 2 has besides, as somebody would write it into elements.json. */
function withVersion2(description) {
  const { words, parts, objects, shapes, at_the_top: top } = description, truth = { holds: "truth", default: false, since: 2 };
  description.version = 2;
  words.tones.words.shining = { since: 2, ...HARMLESS };
  words.tones.words.danger = { since: 2, ...GOES };
  Object.assign(words.with_strength.words, { shining: 2, danger: 2 });
  words.label_styles.words.glass = { since: 2, ...HARMLESS };
  words.anchors.words["right-middle"] = { since: 2, ...GOES };
  words.chart_kinds.words.share = { since: 2, ...GOES };
  top.fields.fades = { ...truth, ...HARMLESS };
  parts.row.fields.indent = { ...truth, ...HARMLESS };
  parts.chart.fields.log = { ...truth, ...GOES };
  parts.gauge = { since: 2, kit: "Gauge", fields: { value: { holds: "number", needed: true, since: 2 }, tone: { holds: "word", of: "tones", since: 2 } } };
  objects.value.fields.distance = { holds: "number", figure: true, since: 2, ...GOES };
  objects.value.fields.at_least = { ...truth, ...GOES };
  objects.value.fields.underlined = { ...truth, ...HARMLESS };
  objects.text_piece.fields.about = { ...truth, ...GOES };
  objects.piece.either.push("icon_piece");
  objects.icon_piece = { since: 2, type: "IconPiece", fields: { icon: { holds: "text", needed: true, since: 2 } } };
  shapes.label.fields.shadow = { ...truth, ...HARMLESS };
  shapes.circle = { since: 2, kit: "Circle", fields: { x: { holds: "place", needed: true, since: 2 } } };
  description.rules["a glass label"] = { of: "label", since: 2, says: "A label of glass may have a background." };
}

const folder = mkdtempSync(join(tmpdir(), "leafpeek-version-2-"));
after(() => rmSync(folder, { recursive: true, force: true }));

/** The list as the command writes it for version 2. */
let written;
async function version2() {
  if (written) return written;
  for (const file of [SOURCE, "docs/plugins.md"]) cpSync(join(TREE, file), join(folder, file));
  const description = JSON.parse(readFileSync(join(folder, SOURCE), "utf8")), run = () => {
    writeFileSync(join(folder, SOURCE), JSON.stringify(description));
    return dev(["elements", "--copy", folder]);
  };
  withVersion2(description);
  // The first run says the print of version 2. It says nothing of version 1: all that version 1 has is as it was
  const first = run(), print = /version 2 is not .* it would be ([0-9a-f]{16})\./.exec(first.stderr + first.stdout);
  assert.ok(first.status !== 0 && print, first.stderr);
  description.prints[2] = print[1];
  const second = run();
  assert.equal(second.status, 0, second.stderr);
  written = (await import(pathToFileURL(join(folder, LIST)).href)).ELEMENTS;
  assert.equal(written.version, 2);
  return written;
}

const NEWER = { type: "notice", text: "Needs a newer overlay", tone: "unknown" };
const clone = (value) => structuredClone(value);
const at = (whole, path) => path.reduce((inner, step) => inner[step], whole);
const isObject = (value) => typeof value === "object" && value !== null && !Array.isArray(value);

function view(panel, shapes = [], more = {}) {
  const groups = [...new Set([...panel, ...shapes].flatMap(({ when }) => Object.keys(when ?? {})))].map((name) => ({ name, description: "", shown: true }));
  return { elements: 2, scale: 1, picture: [1366, 768], plugins: [{ name: "tracker", title: "Tracker", on: true, from: "leafpeek", groups, panel, shapes }], ...more };
}

/** What the overlay of version 1 says of each view: null, or why it refuses something. */
function refusals(views) {
  const done = dev(["check-view"], views.map((one) => `${JSON.stringify(one)}\n`).join(""));
  const answers = done.stdout.trim().split("\n").filter(Boolean).map((line) => JSON.parse(line).refused ?? null);
  assert.equal(answers.length, views.length, done.stderr);
  return answers;
}

/** The drawings of version 1 with every element, word and field, as an overlay gets them: the core has put what follows something in its place. */
const drawings = () => JSON.parse(readFileSync(join(TREE, "tests/ui_parts/valid.json"), "utf8")).cases.map(({ name, view: { panel = [], shapes = [] } }) =>
  ({ name, drawing: { panel, shapes: shapes.map(({ follows: _, ...shape }) => shape) } }));

/** Every object of a drawing: its path, the name and the entry of its element, and the path of the part or shape in which it stands. */
function places(drawing, list) {
  const found = [];
  const visit = (path, name, element, besides, whole) => {
    const given = at(drawing, path);
    if (!isObject(given)) return;
    const { fields } = element.either ? element.either.map((one) => list.objects[one]).find((one) => Object.keys(given).every((key) => key in one.fields)) : element;
    found.push({ path, name, fields: { ...fields, ...besides }, whole });
    for (const [key, { of }] of Object.entries(fields).filter(([key, { of }]) => of && key in given)) {
      const inner = [...path, key];
      for (const one of Array.isArray(given[key]) ? given[key].map((_, number) => [...inner, number]) : [inner]) (of === "part" ? part(one, {}) : visit(one, of, list.objects[of], {}, whole));
    }
  };
  // A row from before there were parts has no type. The core passes it on inside another part
  const part = (path, besides) => { const { type } = at(drawing, path); if (type) visit(path, type, list.parts[type], besides, path); };
  drawing.panel.forEach((_, number) => part(["panel", number], list.top));
  drawing.shapes.forEach(({ shape }, number) => visit(["shapes", number], shape, list.shapes[shape], list.top, ["shapes", number]));
  return found;
}

/** The drawing with one new thing in this place, and what has to be left of it: the drawing without the thing, or without its whole part or shape. */
function changed(drawing, { path, whole }, set, without, harmless) {
  const given = clone(drawing), wanted = clone(drawing);
  Object.assign(at(given, path), set);
  for (const name of without) delete at(wanted, path)[name];
  if (harmless) return { given, wanted };
  if (whole[0] === "shapes") wanted.shapes.splice(whole[1], 1);
  else at(wanted, whole.slice(0, -1))[whole.at(-1)] = { ...NEWER, ...(at(drawing, whole).when && { when: at(drawing, whole).when }) };
  return { given, wanted };
}

test("each drawing of version 1 with one new thing in any place of it is taken, and what stays says the same", { skip, timeout: 900_000 }, async () => {
  const list = await version2(), cases = [], tried = new Set();
  const add = (name, what, made) => { cases.push({ name: `${name}: ${what}`, ...made }); tried.add(what); };
  for (const { name, drawing } of drawings()) {
    add(name, "nothing", { given: drawing, wanted: drawing });
    for (const place of places(drawing, list)) {
      for (const [field, { since, word, harmless }] of Object.entries(place.fields)) {
        // A value has one figure already, so a new one has its cases below
        if (since > 1 && field !== "distance") add(name, `${place.name}.${field}`, changed(drawing, place, { [field]: true }, [], harmless));
        for (const [one, { since: came, harmless: alone }] of Object.entries(word && since === 1 ? list.words[word] : {})) {
          if (came === 1) continue;
          // With what version 2 allows only beside the new word, and version 1 refuses without it
          const beside = Object.entries(place.fields).filter(([, other]) => other.beside === field).map(([other]) => other);
          const set = { [field]: one, ...Object.fromEntries(beside.map((other) => [other, other === "strength" ? 2 : "#123456"])) };
          add(name, `${place.name}.${field}: ${one}`, changed(drawing, place, set, [field, ...beside], alone));
        }
      }
    }
  }
  for (const what of ["piece.about", "value.at_least", "value.underlined", "row.indent", "chart.log", "label.shadow", "line.fades", "stat.fades", "value.tone: shining", "label.tone: shining",
    "line.tone: danger", "label.style: glass", "label.anchor: right-middle", "chart.kind: share"]) assert.ok(tried.has(what), `no case has ${what}`);
  assert.ok(cases.length > 500, `${cases.length} cases`);
  const sent = cases.map(({ given }) => older(view(given.panel, given.shapes), 1, list));
  for (const [number, { name, wanted }] of cases.entries()) assert.deepEqual({ panel: sent[number].plugins[0].panel, shapes: sent[number].plugins[0].shapes }, wanted, name);
  for (const [number, refused] of refusals(sent).entries()) assert.equal(refused, null, cases[number].name);
});

test("what is new as a whole becomes the notice or goes, and newer parts beside each other have one notice", { skip, timeout: 900_000 }, async () => {
  const list = await version2(), gauge = { type: "gauge", value: 1, tone: "danger" }, row = { type: "row", pieces: [{ text: "a" }] };
  const table = (cell) => ({ type: "table", columns: ["A", "B"], rows: [{ cells: ["a", cell] }] }), a = { when: { a: true } }, b = { when: { a: false } };
  const cases = [
    [[row, { type: "row", pieces: [{ text: "costs" }, { icon: "meso" }] }, row], [row, NEWER, row]],
    [[{ type: "stat", label: "L", value: { distance: 5, unit: "m" } }], [NEWER]],
    [[table({ distance: 5 }), row, table({ price: 744_000, at_least: true })], [NEWER, row, NEWER]],
    [Array(1500).fill(gauge), [NEWER]],
    [[gauge, gauge, row, gauge, NEWER, gauge], [NEWER, row, NEWER, NEWER, NEWER]], // the one in the middle is the plugin's own
    [[{ ...gauge, ...a }, { ...gauge, ...a, fades: true }, { ...gauge, ...b }, gauge], [{ ...NEWER, ...a }, { ...NEWER, ...b }, NEWER]],
    [[{ type: "section", title: "S", parts: [row, gauge, gauge, { type: "section", title: "T", parts: [gauge, gauge] }] }], [{ type: "section", title: "S", parts: [row, NEWER, { type: "section", title: "T", parts: [NEWER] }] }]],
    [[{ ...table("b"), rows: [{ cells: ["a", "b"], detail: [gauge, gauge] }] }], [{ ...table("b"), rows: [{ cells: ["a", "b"], detail: [NEWER] }] }]],
  ];
  const sent = cases.map(([given]) => older(view(given, [{ shape: "circle", x: 1 }, { shape: "line", x1: 1, y1: 2, x2: 3, y2: 4 }]), 1, list));
  for (const [number, [, wanted]] of cases.entries()) assert.deepEqual(sent[number].plugins[0].panel, wanted, `case ${number + 1}`);
  for (const { plugins: [{ shapes }] } of sent) assert.deepEqual(shapes, [{ shape: "line", x1: 1, y1: 2, x2: 3, y2: 4 }]);
  assert.deepEqual(refusals(sent), cases.map(() => null));
});

test("many newer parts whose groups differ in turn do not make a drawing too long: 20 notices are the most", { skip, timeout: 900_000 }, async () => {
  const list = await version2(), gauge = { type: "gauge", value: 1 }, row = { type: "row", pieces: [{ text: "a" }] }, a = { when: { a: true } }, b = { when: { b: true } };
  const inTurn = Array.from({ length: 1500 }, (_, number) => ({ ...gauge, ...(number % 2 ? b : a) })), section = { type: "section", title: "S", parts: [gauge] };
  const table = { type: "table", columns: ["A"], rows: [{ cells: ["a"], detail: [gauge] }] };
  // Past the limit a section and a row's detail are left empty, which version 1 takes too
  const sent = [[...inTurn, row], [...Array(25).fill(section), row], [...Array(25).fill(table), row]].map((panel) => older(view(panel), 1, list));
  for (const { plugins: [{ panel }] } of sent) assert.deepEqual([JSON.stringify(panel).split(NEWER.text).length - 1, panel.at(-1)], [20, row]);
  assert.deepEqual(sent[0].plugins[0].panel.length, 21);
  assert.deepEqual(refusals(sent), [null, null, null]);
});

test("an overlay of version 2 or later gets the view as it is, and older ones change nothing of it", { skip, timeout: 900_000 }, async () => {
  const list = await version2(), given = view([{ type: "gauge", value: 5 }], [{ shape: "circle", x: 1 }]), before = clone(given);
  for (const known of [2, 3]) assert.equal(older(given, known, list), given);
  older(given, 1, list);
  assert.deepEqual(given, before);
  // So that the overlay's yes above means something
  assert.match(refusals([{ ...given, elements: 1 }])[0], /does not know/);
});
