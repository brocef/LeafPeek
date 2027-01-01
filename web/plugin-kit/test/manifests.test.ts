// The function for tests refuses the manifests that LeafPeek's core refuses, in the same words. rust/host/src/plugins/package.rs asks the core the same.
import { readFileSync } from "node:fs";
import { expect, test } from "vitest";
import { FIELDS, declared } from "../src/declared.js";
import { FIELDS as KINDS } from "../src/events.js";
import { KIT, manifestOf } from "../src/manifest.js";
import { ANNOUNCED, PANELS } from "../src/panels.js";
import { TABLES } from "../src/tables.js";
import { play } from "../src/testing.js";

interface Cases {
  events: string[]; fields: string[]; tables: string[]; panels: string[]; announced: string[]; kit: number; most: Record<"settings" | "default", { count: number; why: string }>;
  files: { file: string; manifest: string | null }[];
  refused: { manifest: string; why: string }[];
  unread: string[];
  taken: { manifest: string; gives: Record<string, string[] | boolean> }[];
}
const cases: Cases = JSON.parse(readFileSync(new URL("../../../tests/plugin-manifests.json", import.meta.url), "utf8"));

test("the core and the kit know the same names", () => {
  const { events, fields, tables, panels, announced, kit } = cases;
  expect({ events, fields, tables, panels, announced, kit }).toEqual({ events: Object.keys(KINDS), fields: FIELDS, tables: TABLES, panels: PANELS, announced: ANNOUNCED, kit: KIT });
});

test("the manifest is found in the same files", () => {
  for (const { file, manifest } of cases.files) expect(manifestOf(file), JSON.stringify(file)).toBe(manifest);
});

test("the same manifests are refused, in the same words", () => {
  expect(cases.refused.length).toBeGreaterThan(90);
  for (const { manifest, why } of cases.refused) {
    let said = "";
    try { play(() => {}, [], { manifest }); } catch (error) { said = (error as Error).message; }
    expect(said, manifest).toBe(`the manifest: ${why}`);
  }
});

test("there are as many settings, and as long a default, as the core takes", () => {
  const looksAt = (settings: string) => () => declared(`name: a\ntitle: A\nversion: 1.0.0\nkit: 1\nreads: []\nsettings:\n${settings}`), { settings, default: usual } = cases.most;
  const many = (count: number) => looksAt(Array.from({ length: count }, (_, number) => `  s${number}: {type: boolean, default: true, description: x}\n`).join(""));
  const long = (count: number) => looksAt(`  a: {type: text, default: "${"\u{1d11e}".repeat(count)}", description: x}\n`);
  expect([many(settings.count)().settings.size, long(usual.count)().settings.size]).toEqual([settings.count, 1]);
  expect(many(settings.count + 1)).toThrow(`the manifest: ${settings.why}`);
  expect(long(usual.count + 1)).toThrow(`the manifest: ${usual.why}`);
});

test("YAML that LeafPeek cannot read is not read here either, and the error is one sentence with the line", () => {
  for (const manifest of cases.unread) expect(() => declared(manifest), JSON.stringify(manifest)).toThrow(/^line \d+ of the manifest: [^\n]+$/);
});

test("the same manifests are taken, and say the same", () => {
  for (const { manifest, gives } of cases.taken) {
    const { events, reads, tables, groups, settings, localSettings: local, database } = declared(manifest);
    expect({ events, reads: [...(reads === "all" ? PANELS : reads)].sort(), tables, groups, settings: [...settings.keys()], local, database }, manifest).toEqual(gives);
  }
});
