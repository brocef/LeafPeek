// The check of the function for tests takes and refuses what LeafPeek's own does. The cases are those by which LeafPeek itself is tested (rust/types/tests/every_element.rs).
import { readFileSync } from "node:fs";
import { expect, test } from "vitest";
import { refusalOf } from "../src/check.js";
import type { Draw } from "../src/protocol.js";

interface Case {
  name: string;
  message: Draw;
  place?: string;
  marker: string;
}
const cases = (file: string): Case[] => JSON.parse(readFileSync(new URL(`../../../tests/ui_parts/${file}.json`, import.meta.url), "utf8")).cases;
const isOld = (value: unknown): boolean => typeof value === "object" && value !== null && (("parts" in value && !("type" in value)) || ("shape" in value && ["box", "text"].includes(value.shape as string)) || Object.values(value).some(isOld));
/** The groups of the cases, as the manifest of the made-up plugin has them there. */
const GROUPS = ["a", "b"];

test("what LeafPeek takes, the check takes, but for the forms from before there were parts", () => {
  const all = cases("valid");
  const taken = all.filter(({ message }) => !isOld(message));
  expect(taken.length).toBe(19);
  for (const { name, message } of all) {
    if (isOld(message)) expect(refusalOf(message), name).toMatch(/a form from before there were parts|has no type/);
    else expect(refusalOf(message), name).toBeUndefined();
  }
});

test("data and a report are held to what LeafPeek takes of them", () => {
  const drawing = (more: object): Draw => ({ type: "draw", shapes: [], panel: [], data: null, ...more });
  const half = "in it, as when an emoji is cut in two";
  for (const text of ["\ud83d", "a\udc00", "\\\ud83d"]) for (const name of ["data", "report"]) expect(refusalOf(drawing({ [name]: { a: [text] } }))).toBe(`its ${name} has half a letter ${half}`);
  expect(refusalOf(drawing({ data: { ["\ud83d"]: 1 } }))).toContain(half);
  // A whole one, and a text that only looks like the way in which JSON writes a half
  for (const text of ["\u{1F600}", "\\ud83d"]) expect(refusalOf(drawing({ data: text, report: text }))).toBeUndefined();
  const large = "x".repeat(300_000);
  expect([refusalOf(drawing({ data: large })), refusalOf(drawing({ report: large }))]).toEqual([expect.stringMatching(/^too much data: /), expect.stringMatching(/^too large a report: /)]);
});

test("what LeafPeek refuses, the check refuses, at the same place", () => {
  const all = cases("refused");
  expect(all.length).toBeGreaterThan(190);
  for (const { name, message, place, marker } of all) {
    const why = refusalOf(message, GROUPS);
    expect(why, name).toBeDefined();
    if (isOld(message)) continue;
    if (place) expect(why?.startsWith(place), `${name}: ${why}`).toBe(true);
    // The name of a field that LeafPeek does not know is said, since it is most likely a misspelt one
    if (!why?.includes("it has a field")) expect(why, name).not.toContain(marker);
  }
});

test("only a manifest says which groups there are", () => {
  const drawing: Draw = { type: "draw", shapes: [], panel: [{ type: "notice", text: "x", when: { rows: true } }], data: null };
  expect(refusalOf(drawing)).toBeUndefined();
  expect(refusalOf(drawing, ["rows"])).toBeUndefined();
  expect(refusalOf(drawing, [])).toBe(`panel 1: its when names a group that the manifest does not declare under "groups"`);
});

test("the data and the whole message have a limit in bytes", () => {
  const drawing = (data: unknown): Draw => ({ type: "draw", shapes: [], panel: [], data });
  // In UTF-8 each é is two bytes, and the quotes are two more
  expect(refusalOf(drawing("é".repeat(99_999)))).toBeUndefined();
  expect(refusalOf(drawing("é".repeat(99_999) + "a"))).toBe("too much data: more than 200000 bytes");
  expect(refusalOf(drawing("a".repeat(1_000_000)))).toMatch(/^the drawing was too long/);
});

test("an entry of explains counts as many as it tells, and one that tells nothing counts one", () => {
  const drawing = (parts: number, empty: number, told: number): Draw => ({
    type: "draw", shapes: [], panel: Array.from({ length: parts }, () => ({ type: "notice" as const, text: "x" })), data: null,
    explains: [...Array.from({ length: empty }, () => ({ at: 0, of: [] })), ...Array.from({ length: told }, () => ({ at: 0, of: [["shop", "price", "unread"] as [string, string, string]] }))],
  });
  for (const [parts, empty, told] of [[1499, 1, 0], [1, 1499, 0], [1, 1000, 499]] as const) expect(refusalOf(drawing(parts, empty, told)), `${parts}, ${empty}, ${told}`).toBeUndefined();
  for (const [parts, empty, told] of [[1500, 1, 0], [1, 1500, 0], [1, 1000, 500]] as const) expect(refusalOf(drawing(parts, empty, told)), `${parts}, ${empty}, ${told}`).toMatch(/^too much to draw: 1501 panel entries, and at most 1500/);
});
