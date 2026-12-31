// LeafPeek's own plugins (plugins/<name>/) are written as another developer's would be: with the kit alone, and without the browser and Node.
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { cpSync, existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, realpathSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, relative, sep } from "node:path";
import { test } from "node:test";

const TREE = join(import.meta.dirname, "..", "..");
const PLUGINS = join(TREE, "plugins");
const TSC = join(TREE, "node_modules", "typescript", "bin", "tsc");
/** The types that the kit gives a plugin, in one file (npm run build:kit). */
const KIT = realpathSync(join(TREE, "web", "plugin-kit", "dist", "plugin-kit.d.ts"));

const names = readdirSync(PLUGINS).filter((folder) => existsSync(join(PLUGINS, folder, "plugin.yaml")));
const sourcesOf = (folder) => readdirSync(folder, { recursive: true }).filter((file) => /\.[cm]?[jt]sx?$/.test(file)).map((file) => join(folder, file));

/** Ways around the check below, which TypeScript itself allows. */
const AROUND = [
  [/@ts-(?:ignore|nocheck|expect-error)/, "switches TypeScript's check off"],
  [/^\s*(?:export\s+)?declare\b/m, "declares a name that the kit does not give"],
  [/\bglobalThis\b/, "names globalThis, by which every name can be reached"],
  [/\bimport\s*\((?!\s*["'])/, "imports what only a running plugin knows"],
];

/** What is wrong with the plugin in this folder: a line for each fault. TypeScript names every file that the plugin's own files take something from, so nothing here has to understand an import. */
function faultsOf(folder) {
  const own = realpathSync(folder);
  const config = join(own, "tsconfig.json"); // beside the copy of a plugin, and never in the repository
  const { compilerOptions } = JSON.parse(readFileSync(join(PLUGINS, "tsconfig.json"), "utf8"));
  writeFileSync(config, JSON.stringify({ compilerOptions: { ...compilerOptions, allowJs: true, paths: { "@leafpeek/plugin-kit": [KIT] } }, files: sourcesOf(own) }));
  const tsc = (...more) => spawnSync(process.execPath, [TSC, "-p", config, ...more], { cwd: own, encoding: "utf8" });
  const isAllowed = (file) => file === KIT || file.startsWith(own + sep) || (/[/\\]lib\.(?:es\w+|decorators)(?:\.\w+)*\.d\.ts$/.test(file) && file.includes(`${sep}node_modules${sep}`));
  const used = tsc("--listFilesOnly").stdout.split(/\r?\n/).filter(Boolean).map((file) => realpathSync(file));
  assert.ok(used.includes(join(own, "index.ts")), "TypeScript did not say which files the plugin uses");
  const checked = tsc();
  return [
    ...used.filter((file) => !isAllowed(file)).map((file) => `takes from ${relative(own, file)}`),
    ...(checked.status === 0 ? [] : checked.stdout.split(/\r?\n/).filter((line) => line.includes("error TS"))),
    ...sourcesOf(own).flatMap((file) => AROUND.filter(([form]) => form.test(readFileSync(file, "utf8"))).map(([, what]) => `${relative(own, file)} ${what}`)),
  ];
}

/** Copies of all plugins in a folder of the test's own, with a line more at the end of this plugin's index.ts. */
function copyWith(t, name, line = "") {
  const folder = mkdtempSync(join(tmpdir(), "leafpeek-plugins-"));
  t.after(() => rmSync(folder, { recursive: true, force: true, maxRetries: 10 }));
  writeFileSync(join(folder, "package.json"), '{"type": "module"}');
  for (const one of names) cpSync(join(PLUGINS, one), join(folder, one), { recursive: true });
  mkdirSync(join(folder, "neighbour"));
  writeFileSync(join(folder, "neighbour", "its.ts"), "export const its = 1;\n");
  const index = join(folder, name, "index.ts");
  writeFileSync(index, `${readFileSync(index, "utf8")}\n${line}\n`);
  return join(folder, name);
}

test("there are plugins to look at", () => assert.ok(names.includes("party_quester")));

for (const name of names) {
  test(`${name} takes from its own folder and the kit alone, and finds nothing of the browser and of Node`, (t) => {
    assert.deepEqual(faultsOf(copyWith(t, name)), []);
  });
}

const testing = JSON.stringify(join(TREE, "web", "plugin-kit", "dist", "testing.js"));
const BREAKS = [
  ['import { its } from "../neighbour/its.js"; console.log(its);', /takes from .*neighbour.its\.ts/],
  ['export { its } from "../neighbour/its.js";', /takes from .*neighbour.its\.ts/],
  ['void import("../neighbour/its.js");', /takes from .*neighbour.its\.ts/],
  [`import type { Played } from ${testing}; export type { Played };`, /takes from .*testing\.d\.ts/],
  ['import { readFileSync } from "node:fs"; console.log(readFileSync);', /TS\d+.*node:fs/],
  ['import { build } from "vite"; console.log(build);', /TS\d+.*vite/],
  ['/// <reference lib="dom" />', /takes from .*lib\.dom\.d\.ts/, "first"],
  ['void fetch("/");', /TS\d+.*'fetch'/],
  ['console.log(document);', /TS\d+.*'document'/],
  ['console.log(process);', /TS\d+.*'process'/],
  ['// @ts-ignore\nvoid fetch("/");', /switches TypeScript's check off/],
  ['declare const fetch: (address: string) => void; fetch("/");', /declares a name/],
  ['console.log((globalThis as any).fetch);', /names globalThis/],
  ['const other = "../neighbour/its.js"; void import(other);', /imports what only a running plugin knows/],
];

test("a line that breaks a rule is found", (t) => {
  for (const [line, expected, where] of BREAKS) {
    const folder = copyWith(t, "party_quester", where === "first" ? "" : line);
    const index = join(folder, "index.ts");
    if (where === "first") writeFileSync(index, `${line}\n${readFileSync(index, "utf8")}`); // it counts only at a file's head
    const faults = faultsOf(folder);
    assert.ok(faults.some((fault) => expected.test(fault)), `${line}\nfound: ${JSON.stringify(faults, null, 1)}`);
  }
});
