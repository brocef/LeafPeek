// What a plugin's file may use, as TypeScript sees it: the kit, and nothing of the browser or of Node.
import { spawnSync } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { afterAll, beforeAll, expect, test } from "vitest";

const KIT = fileURLToPath(new URL("..", import.meta.url));
const TSC = join(KIT, "..", "..", "node_modules", "typescript", "bin", "tsc");
const INDEX = join(KIT, "src", "index.js").replaceAll("\\", "/");

let folder: string;
beforeAll(() => { folder = mkdtempSync(join(tmpdir(), "leafpeek-kit-")); });
afterAll(() => rmSync(folder, { recursive: true, force: true, maxRetries: 10 }));

/** What TypeScript says of files in a plugin's folder, checked as a plugin's are: with the options of the kit itself. */
function said(files: Record<string, string>): string {
  const { compilerOptions } = JSON.parse(readFileSync(join(KIT, "tsconfig.json"), "utf8"));
  delete compilerOptions.rootDir;
  for (const [name, text] of Object.entries(files)) writeFileSync(join(folder, name), text);
  writeFileSync(join(folder, "package.json"), '{"type": "module"}');
  writeFileSync(join(folder, "tsconfig.json"), JSON.stringify({ compilerOptions: { ...compilerOptions, allowJs: true, checkJs: true }, files: Object.keys(files) }));
  return spawnSync(process.execPath, [TSC, "-p", folder], { encoding: "utf8" }).stdout;
}

test("a plugin finds nothing of the browser and nothing of Node", () => {
  const strangers = ["fetch", "document", "window", "self", "localStorage", "indexedDB", "WebSocket", "XMLHttpRequest", "Worker", "importScripts", "navigator", "postMessage", "process", "require", "Buffer", "__dirname"];
  const lines = strangers.map((name) => `  ${name};`).join("\n");
  const found = said({ "plugin.ts": `import type { Plugin } from "${INDEX}";\nconst plugin: Plugin = () => {\n${lines}\n};\nexport default plugin;\n` });
  const unknown = [...found.matchAll(/^plugin\.ts\(\d+,\d+\)|plugin\.ts\((\d+),\d+\): error TS(?:2304|2580|2584|2591|2552|2503|2592|2593|2868)/gm)];
  expect([...found.matchAll(/: error /g)], found).toHaveLength(strangers.length);
  expect(unknown, found).toHaveLength(strangers.length);
}, 60_000);

test("the types take what a plugin may give, and refuse what is easily mistaken", () => {
  const plugin = `import type { Drawn, DrawnPart, Plugin } from "${INDEX}";
export const plugin: Plugin = (leafpeek) => {
  leafpeek.draw(({ values, unread }) => {
    const shop = values.player_shop?.value;
    const row: Drawn = { type: "row", pieces: [{ text: "x" }, { button: "x", action: () => {} }, { button: "x", id: "y" }], explains: unread, when: { details: true } };
    return [
      row,
      shop && { type: "stat", label: "x", value: { button: { text: "x", action: () => {} } } },
      values.level?.value && { type: "notice", text: "x" },
      { type: "input", id: "x", button: "x", action: (text) => text.trim() },
      { type: "chips", choices: [{ id: "a", text: "A", count: 1 }], action: (id) => id.trim() },
      { type: "table", columns: ["x"], rows: [{ cells: ["x", { text: "x", item: 1 }], id: "x", action: () => {} }], id: "x", total: 1, offset: 0, page: (offset) => offset.toFixed() },
      { type: "section", title: "x", parts: [{ type: "row", pieces: [{ button: "x", action: () => {} }] }] },
      { shape: "outline", x: 1, y: 2, width: 3, height: 4, follows: { panel: "player_shop", row: 0, read_at: 1 } },
    ];
  });
  // @ts-expect-error a button needs an action or an id
  leafpeek.draw(() => [{ type: "row", pieces: [{ button: "x" }] }]);
  // @ts-expect-error no such tone, also in a section
  leafpeek.draw(() => [{ type: "section", title: "x", parts: [{ type: "notice", text: "x", tone: "purple" }] }]);
  // @ts-expect-error a stat cannot be used
  const stat: Drawn = { type: "stat", label: "x", value: "x", action: () => {} };
  // @ts-expect-error a list for web pages has no shapes
  leafpeek.webPanel(() => [{ shape: "line", x1: 1, y1: 2, x2: 3, y2: 4 }]);
  // @ts-expect-error nor groups
  const card: DrawnPart = { type: "notice", text: "x", when: { details: true } };
  // @ts-expect-error settings are the player's
  leafpeek.settings.x = 1;
  // @ts-expect-error no such value
  leafpeek.draw(({ values }) => [values.levels]);
};
`;
  // In plain JavaScript an editor knows them too, with one line more
  const plain = `/** @type {import("${INDEX}").Plugin} */
export default (leafpeek) => {
  leafpeek.draw(({ values }) => [{ type: "stat", label: "Level", value: { number: values.level?.value ?? 0 } }]);
  // @ts-expect-error no such function
  leafpeek.paint(() => []);
};
`;
  expect(said({ "taken.ts": plugin, "plain.js": plain })).toBe("");
}, 60_000);
