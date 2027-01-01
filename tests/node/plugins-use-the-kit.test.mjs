// LeafPeek's own plugins (plugins/<name>/) are written as another developer's would be: with the kit alone, and without the browser and Node.
//
// This is an early warning for who writes a plugin, and no protection: somebody who wants to can hide a name from it. What really shuts a plugin in is its frame in the browser (docs/browser-reader.md, "How a plugin is shut in").
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { cpSync, existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, realpathSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, relative, sep } from "node:path";
import { test } from "node:test";
import { parseSync } from "vite";

const TREE = join(import.meta.dirname, "..", "..");
const PLUGINS = join(TREE, "plugins");
const TSC = join(TREE, "node_modules", "typescript", "bin", "tsc");
/** The types that the kit gives a plugin, in one file (npm run build:kit). */
const KIT = realpathSync(join(TREE, "web", "plugin-kit", "dist", "plugin-kit.d.ts"));

/** The second is that of a plugin which is being written: no tool finds it by that name, and so no player gets it yet. */
const MANIFESTS = ["plugin.yaml", "plugin.waiting.yaml"];
const names = readdirSync(PLUGINS).filter((folder) => MANIFESTS.some((manifest) => existsSync(join(PLUGINS, folder, manifest))));
const isSource = (file) => file.endsWith(".ts");
/** The files of a plugin's folder, but for its manifest and what Finder and Explorer leave there. */
const filesOf = (folder) => readdirSync(folder, { recursive: true, withFileTypes: true }).filter((one) => one.isFile() && ![...MANIFESTS, ".DS_Store", "Thumbs.db"].includes(one.name)).map((one) => join(one.parentPath, one.name));

/** Names by which a plugin reaches every other name. `constructor` is one, since that of any function makes functions from texts. */
const REACHES_ALL = ["globalThis", "Function", "eval", "constructor"];

/** Ways around TypeScript's check, which TypeScript itself allows. The code is taken apart, so that the same words in a comment or in a text for players are no fault; only a text that is one of the names and nothing else counts. */
function waysAround(file) {
  const { program, comments, errors } = parseSync(file, readFileSync(file, "utf8"));
  assert.deepEqual(errors, []);
  const found = new Set(comments.some(({ value }) => /@ts-(?:ignore|nocheck|expect-error)/.test(value)) ? ["switches TypeScript's check off"] : []);
  const look = (node) => {
    if (typeof node !== "object" || node === null) return;
    if (node.type === "ImportExpression" && typeof node.source.value !== "string") found.add("imports what only a running plugin knows");
    // A field of a class can be declared too, which brings no name
    if (node.declare === true && node.type !== "PropertyDefinition") found.add("declares a name that the kit does not give");
    const name = node.type === "Identifier" ? node.name : node.type === "Literal" ? node.value : undefined;
    if (REACHES_ALL.includes(name)) found.add(`names ${name}, by which every name can be reached`);
    // The constructor of a class of the plugin's own is written with that name
    for (const [field, inside] of Object.entries(node)) if (!(node.type === "MethodDefinition" && node.kind === "constructor" && field === "key")) look(inside);
  };
  look(program);
  return [...found];
}

/** What is wrong with the plugin in this folder: a line for each fault. TypeScript names every file that the plugin's own files take something from, so nothing here has to understand an import. */
function faultsOf(folder) {
  const own = realpathSync(folder);
  const files = filesOf(own), sources = files.filter(isSource);
  const config = join(own, "..", "tsconfig.json"); // beside the copy of a plugin, and never in the repository
  const { compilerOptions } = JSON.parse(readFileSync(join(PLUGINS, "tsconfig.json"), "utf8"));
  writeFileSync(config, JSON.stringify({ compilerOptions: { ...compilerOptions, paths: { "@leafpeek/plugin-kit": [KIT] } }, files: sources }));
  const tsc = (...more) => spawnSync(process.execPath, [TSC, "-p", config, ...more], { cwd: own, encoding: "utf8" });
  const isAllowed = (file) => file === KIT || file.startsWith(own + sep) || (/[/\\]lib\.(?:es\w+|decorators)(?:\.\w+)*\.d\.ts$/.test(file) && file.includes(`${sep}node_modules${sep}`));
  const used = tsc("--listFilesOnly").stdout.split(/\r?\n/).filter(Boolean).map((file) => realpathSync(file));
  assert.ok(used.includes(join(own, "index.ts")), "TypeScript did not say which files the plugin uses");
  const checked = tsc();
  return [
    ...used.filter((file) => !isAllowed(file)).map((file) => `takes from ${relative(own, file)}`),
    ...(checked.status === 0 ? [] : checked.stdout.split(/\r?\n/).filter((line) => line.includes("error TS"))),
    ...files.filter((file) => !isSource(file)).map((file) => `${relative(own, file)} is no file in TypeScript (.ts), and nothing else is looked at`),
    ...sources.flatMap((file) => waysAround(file).map((what) => `${relative(own, file)} ${what}`)),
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

test("there are plugins to look at", () => assert.deepEqual(["party_quester", "progression_tracker"].filter((name) => !names.includes(name)), []));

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
  ['void import("node:" + "fs");', /imports what only a running plugin knows/],
  ['void import(`node:${"fs"}`);', /imports what only a running plugin knows/],
  ['console.log(Function("return this")());', /names Function/],
  ['console.log((0, eval)("this"));', /names eval/],
  ['console.log((() => 1).constructor("return this")());', /names constructor/],
  ['console.log((() => 1)["constructor"]("return this")());', /names constructor/],
  ['const { constructor: made } = () => 1; console.log(made("return this")());', /names constructor/],
  ...["const fetch: any", "let fetch: any", "var fetch: any", "function fetch(address: string): void", "global { var fetch: any }", 'module "node:fs" { export const a: 1 }', "namespace Node { const a: 1 }", "class Worker {}", "abstract class Worker {}", "enum Kind { a }"]
    .map((what) => [`const own = 1; declare ${what}`, /declares a name/]),
  ['import { readFileSync } from "node:fs"; readFileSync("/");', /helper\.js is no file in TypeScript/, "helper.js"],
  ['fetch("/"); console.log(document, process);', /helper\.js is no file in TypeScript/, "helper.js"],
  ['fetch("/");', /helper\.mts is no file/, "helper.mts"],
];

test("a line that breaks a rule is found", (t) => {
  const missed = [];
  for (const [line, expected, where = "last"] of BREAKS) {
    const folder = copyWith(t, "party_quester", where === "last" ? line : "");
    const index = join(folder, "index.ts");
    if (where === "first") writeFileSync(index, `${line}\n${readFileSync(index, "utf8")}`); // it counts only at a file's head
    else if (where !== "last") writeFileSync(join(folder, where), `${line}\n`);
    const faults = faultsOf(folder);
    if (!faults.some((fault) => expected.test(fault))) missed.push({ line, faults });
  }
  assert.deepEqual(missed, []);
});

test("the same words in a comment, in a text for players and in a class of the plugin's own are no fault", (t) => {
  const line = `// Declare nothing here: declare const x; eval, Function, globalThis, import(name)
console.log("Point at it; declare const, eval(x), Function() and import(y) are only words. The constructor too");
class Own { declare its: number; constructor(readonly evaluated = 1) {} }
console.log(new Own().evaluated);`;
  assert.deepEqual(faultsOf(copyWith(t, "party_quester", line)), []);
});
