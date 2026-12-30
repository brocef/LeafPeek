// web/plugin-kit/src/elements.d.ts: that it is TypeScript, and that it takes what the check takes and refuses what is easily mistaken. It is written from rust/types/src/ui/elements.json.
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { copyFileSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";

const TREE = join(import.meta.dirname, "..", "..");
const KIT = join(TREE, "web", "plugin-kit", "dist", "plugin-kit.d.ts");
const TSC = join(TREE, "node_modules", "typescript", "bin", "tsc");

const USED = `
import type { AtTheTop, Follows, LineShape, OutlineShape, Pair, Part, Piece, Shape, TableRow } from "./elements";

export const taken: [Piece[], Shape[], Part[], Pair, TableRow, Follows[], Shape & AtTheTop] = [
  [{ text: "x" }, { button: "x", id: "a" }],
  [{ shape: "outline", x: 1, y: 2, width: 3, height: 4, thickness: 2 }, { shape: "label", x: 1, y: 2, text: "x", tone: "good", strength: 1 }],
  [{ type: "row", pieces: [] }, { type: "progress", label: "x", fraction: null }, { type: "chart", series: [{ name: "x", points: [[1, 2]] }], clip: { low: 1 } }],
  { label: "x", value: { price: 1 } },
  { cells: ["x", { text: "x", item: 2000000 }] },
  [{ panel: "player_shop", row: 0, read_at: 1 }, { panel: "descriptions", read_at: 1 }],
  { shape: "line", x1: 1, y1: 2, x2: 3, y2: 4, when: { prices: true } },
];

// @ts-expect-error a button has no text beside it
export const both: Piece = { button: "x", id: "a", text: "x" };
// @ts-expect-error a button needs an id
export const without: Piece = { button: "x" };
const cell = { text: "x", item: 1 };
// @ts-expect-error an item stands only in a table's cell
export const item: Pair = { label: "x", value: cell };
// @ts-expect-error nothing between 1 and 2
export const thick: OutlineShape = { shape: "outline", x: 1, y: 2, width: 3, height: 4, thickness: 1.5 };
// @ts-expect-error a line has two ends
export const line: LineShape = { shape: "line", x1: 1, y1: 2 };
// @ts-expect-error a description has no rows
export const row: Follows = { panel: "descriptions", read_at: 1, row: 0 };
// @ts-expect-error not a word of the list
export const tone: Part = { type: "notice", text: "x", tone: "purple" };
`;

test("the plugin kit's types are TypeScript and refuse what they can", (t) => {
  const folder = mkdtempSync(join(tmpdir(), "leafpeek-types-"));
  t.after(() => rmSync(folder, { recursive: true, force: true, maxRetries: 10 }));
  copyFileSync(join(TREE, "web", "plugin-kit", "src", "elements.d.ts"), join(folder, "elements.d.ts"));
  writeFileSync(join(folder, "used.ts"), USED);
  const done = spawnSync(process.execPath, [TSC, "--strict", "--noEmit", "--types", "", "--target", "es2022", "--module", "esnext", "--moduleResolution", "bundler", join(folder, "used.ts")], { encoding: "utf8" });
  assert.equal(done.status, 0, done.stdout + done.stderr);
});

const PLUGIN = `
import type { Event, LeafPeek, Plugin, RateTracker } from "./plugin-kit.js";
// @ts-expect-error a message is no business of a plugin's
import type { Hello } from "./plugin-kit.js";
// @ts-expect-error nor is this
import type { ToPlugin } from "./plugin-kit.js";
// @ts-expect-error nor this
import type { Draw } from "./plugin-kit.js";

let rate: RateTracker | undefined;
const kill = (event: Event<"exp_received">): number => event.data.amount;

// An event is known by its kind too
const mesos = (event: Event): number => (event.kind === "mesos_gained" ? event.data.amount : 0);

const plugin: Plugin = ({ on, draw, format, helpers }: LeafPeek) => {
  rate = new helpers.RateTracker();
  on("exp_received", (event) => { kill(event); mesos(event); });
  on("value_changed:level", ({ data }) => { const level: number | null | undefined = data.new.level; console.log(level); });
  // @ts-expect-error there is no such event
  on("exp_recieved", () => {});
  // @ts-expect-error a change of this is not told
  on("value_changed:shop", () => {});
  // @ts-expect-error there is no such field
  on("died", ({ data }) => { data.amount; });
  setTimeout(() => {}, 5);
  const copy = structuredClone({ a: 1 });
  draw((state) => [{ type: "notice", text: format.number(copy.a) }, state.values.level && { type: "notice", text: "x" }]);
  // @ts-expect-error a plugin cannot reach the internet
  fetch("x");
  // @ts-expect-error nor a page
  document;
};
export default plugin;
`;

test("the types of the kit are those of a plugin's world, and of what index.ts lists", (t) => {
  const folder = mkdtempSync(join(tmpdir(), "leafpeek-types-"));
  t.after(() => rmSync(folder, { recursive: true, force: true, maxRetries: 10 }));
  copyFileSync(KIT, join(folder, "plugin-kit.d.ts"));
  writeFileSync(join(folder, "used.ts"), PLUGIN);
  const tsc = (...libs) => spawnSync(process.execPath, [TSC, "--strict", "--noEmit", "--types", "", "--lib", libs.join(","), "--target", "es2022", "--module", "esnext", "--moduleResolution", "bundler", join(folder, "used.ts")], { encoding: "utf8" });
  const done = tsc("es2022");
  assert.equal(done.status, 0, done.stdout + done.stderr);
  // Beside the types of a browser, as in an editor, the kit's fit in: only what a browser has besides is known then
  writeFileSync(join(folder, "used.ts"), PLUGIN.replace(/ {2}\/\/ @ts-expect-error a plugin cannot[^]*document;\n/, ""));
  const beside = tsc("es2022", "dom");
  assert.equal(beside.status, 0, beside.stdout + beside.stderr);
});
