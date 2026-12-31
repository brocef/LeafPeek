// The kinds of events and the fields of their data are written by hand in src/events.ts. Here they are held to the code of the core that makes them.
import { readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { expect, test } from "vitest";
import { FIELDS } from "../src/events.js";
import { ANNOUNCED } from "../src/panels.js";

const TREE = fileURLToPath(new URL("../../../", import.meta.url));
const read = (...path: string[]): string => readFileSync(join(TREE, ...path), "utf8").replaceAll("\r\n", "\n");
const sources = (crate: string): string[] => readdirSync(join(TREE, "rust", crate, "src"), { recursive: true, encoding: "utf8" }).filter((name) => name.endsWith(".rs")).map((name) => read("rust", crate, "src", name));
const core = [...sources("engine"), ...sources("helpers")];
/** Where an event is made: its kind, and what stands behind it in the call. */
const CALL = /\b(?:event|make|emit|tell)\(\s*"([a-z_]+)"([^\n]*)/g;
const made = core.flatMap((text) => [...text.matchAll(CALL)].map(([, kind = "", rest = ""]) => ({ kind, rest })));

test("the kinds are those that the core makes", () => {
  // This one is made from the last that is dropped
  expect(core.join("\n")).toContain('Event { kind: "events_dropped"');
  expect([...new Set([...made.map(({ kind }) => kind), "events_dropped"])].sort()).toEqual(Object.keys(FIELDS).sort());
});

test("the fields are those that the core writes", () => {
  let looked = 0;
  for (const { kind, rest } of made) {
    const fields = [...rest.matchAll(/\("([a-z_]+)", /g)].map(([, field]) => field);
    // The data of some are put together before the call
    if (fields.length === 0) continue;
    looked += 1;
    for (const field of fields) expect(FIELDS[kind as keyof typeof FIELDS], kind).toContain(field);
    if (kind !== "problem") expect(fields.sort(), kind).toEqual([...FIELDS[kind as keyof typeof FIELDS]].sort());
  }
  expect(looked).toBeGreaterThan(14);
  // Those that are put together: every field of theirs is written somewhere in the core
  const all = core.join("\n");
  for (const kind of ["value_changed", "whereabouts_changed", "exp_progress", "item_gained", "problem_ended"] as const) for (const field of FIELDS[kind]) expect(all, `${kind}, ${field}`).toContain(`"${field}"`);
});

test("the guide lists each kind with every field", () => {
  const table = /\| Kind \| `data` \|[^]*?\n\n/.exec(read("docs/plugins.md"))?.[0] ?? "";
  const rows = [...table.matchAll(/^\| `(\w+)` \| (.*) \|$/gm)];
  expect(rows.map(([, kind]) => kind).sort()).toEqual(Object.keys(FIELDS).sort());
  for (const [, kind = "", said = ""] of rows) for (const field of FIELDS[kind as keyof typeof FIELDS]) expect(said, kind).toContain(`\`${field}\``);
});

test("the values whose change is told are the core's", () => {
  const listed = /type AnnouncedValue = ([^;]*);/.exec(read("web/plugin-kit/src/events.ts"))?.[1] ?? "";
  expect([...listed.matchAll(/"(\w+)"/g)].map(([, name]) => name).sort()).toEqual([...ANNOUNCED].sort());
});
