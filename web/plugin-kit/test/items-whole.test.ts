// The item table reads an item only when it is asked for. Here every item of the table is asked for in every way, and each answer is what the kit gave when it still read all of them at once.
import { readFileSync } from "node:fs";
import { afterEach, expect, test, vi } from "vitest";
import { itemsTable, namedItems } from "../src/items.js";
import { play, state, tableTexts } from "../src/testing.js";
import { oneByte } from "../../../tools/plugin-files.mjs";
import { readWhole } from "./read-whole.js";

const text = (file: string): string => readFileSync(new URL(`../../../leafpeek/tables/${file}`, import.meta.url), "utf8").replaceAll("\r\n", "\n"); // Git can check it out so on Windows
const TABLE = text("items.json");
const { items: LINES } = JSON.parse(TABLE) as { items: { id: number; name: string }[] };
const NAMES = [...new Set(LINES.map(({ name }) => name))];
const [shared, pictures] = [text("shared-icons.json"), text("pictures.json")];
const CATEGORIES = [null, "Equip", "Use", "Setup", "Etc", "Cash"] as const, TABS = [null, "equip", "use", "setup", "etc", "cash", "deco"] as const;

/** Every answer about every item, in each way of asking. In the order of the table, so that a list in another order is another answer. */
function everything(named: ReturnType<typeof namedItems>): unknown[] {
  const table = itemsTable(named, shared, pictures);
  const curly = NAMES.filter((name) => name.includes("'")).map((name) => name.replaceAll("'", "\u2019")), none = ["", " ", "No such item", "No such item\u2019s", ...NAMES.slice(0, 500).map((name) => `${name} `)];
  return [
    ...[...NAMES, ...curly, ...NAMES.map((name) => name.replaceAll("\u2019", "'")), ...none].map((name) => [name, table.allNamed(name), CATEGORIES.map((category) => table.named(name, category)), table.several(name), table.npcPrice(name),
      table.pictureKnown(name), TABS.map((tab) => table.lookAlikes(name, tab))]),
    ...[...LINES.map(({ id }) => id), 0, -1, 999, 2 ** 40].map((id) => [id, table.byId(id)]),
  ];
}
const plain = (what: unknown): unknown => JSON.parse(JSON.stringify(what));
const before = plain(everything(readWhole(TABLE)));

afterEach(() => void vi.restoreAllMocks());

test("the table has what is easily mistaken", () => {
  expect(LINES.length).toBeGreaterThan(5000);
  expect(NAMES.filter((name) => name.includes("\u2019")).length).toBeGreaterThan(3);
  expect(NAMES.filter((name) => name.includes('"')).length).toBeGreaterThan(50);
  expect(LINES.length - NAMES.length).toBeGreaterThan(100); // names that several have
});

test("every item, asked for in every way, is what it was when the whole table was read at once", () => {
  expect(plain(everything(namedItems(TABLE)))).toEqual(before);
});

test("so it is with one byte a letter, as a web page gets the text", () => {
  expect(oneByte(TABLE)).not.toMatch(/[^\0-\xff]/);
  expect(plain(everything(namedItems(oneByte(TABLE))))).toEqual(before);
});

const { items } = JSON.parse(TABLE) as { items: Record<string, unknown>[] };
const OTHERWISE: Record<string, string> = {
  "all on one line": JSON.stringify({ items }),
  "a field on each line": JSON.stringify({ items }, null, 1),
  "two items on some lines": TABLE.replaceAll(/("cash": false\}),\n  (\{"id": 2)/g, "$1, $2"),
  "the name after the other fields": TABLE.replaceAll(/("name": "(?:[^"\\]|\\.)*"), ("category": "\w+")/g, "$2, $1"),
  "Windows' ends of lines": TABLE.replaceAll("\n", "\r\n"),
  "another end": TABLE.replace(/\n \]\n\}\n$/, "]}"),
  "more behind the list": TABLE.replace(/\n \]\n\}\n$/, '\n ],\n "more": [1]\n}\n'),
};
test.each(Object.entries(OTHERWISE))("a table in another form gives the same answers: %s", (_, other) => {
  expect(other).not.toBe(TABLE);
  expect(plain(everything(namedItems(other)))).toEqual(before);
});

test("a table that is cut off, or holds what is no item, is an error and no wrong answer", () => {
  expect(() => namedItems(TABLE.slice(0, TABLE.length / 2))).toThrow();
  expect(() => namedItems(TABLE.slice(0, TABLE.lastIndexOf("\n ]")))).toThrow();
  for (const end of ["\n ]", "\n ]\n"]) expect(() => namedItems(TABLE.slice(0, TABLE.lastIndexOf("\n ]")) + end)).toThrow(); // the list is whole, and the table is not
  expect(() => namedItems(`${TABLE}x`)).toThrow();
  expect(() => namedItems('{"items": [{"id": 5, "category": "Use", "sub_category": "x"}]}')).toThrow("one without a name");
  expect(() => namedItems('{"items": [{"id": 5, "name": "A", "category": "Use", "sub_category": "x", "more": {}}]}')).toThrow("an object in a field");
  expect(() => namedItems('{"items": [{"id": -5, "name": "A", "category": "Use", "sub_category": "x"}]}')).toThrow("whose ID is no whole number");
  expect(namedItems('{"items": []}').allNamed("A")).toEqual([]);
});

test("a bracket, a quotation mark or a backslash in any text ends no item", () => {
  const all = ["}", "{", '"}', "\\", '\\"}, {', "},"].map((one, at) => ({ id: at + 1, name: `A${one}`, category: "Use", sub_category: `x${one}`, cash: false }));
  const lines = `{\n "items": [\n${all.map((one) => `  {"id": ${one.id}, "name": ${JSON.stringify(one.name)}, "category": "Use", "sub_category": ${JSON.stringify(one.sub_category)}, "cash": false}`).join(",\n")}\n ]\n}\n`;
  for (const text of [lines, JSON.stringify({ items: all })]) {
    const table = namedItems(text);
    expect(all.map(({ id }) => table.byId(id))).toMatchObject(all.map(({ id, name, sub_category }) => ({ id, name, sub_category })));
  }
  expect(lettersRead(() => namedItems(lines))).toBeLessThan(lines.length / 2); // the promised form, so it is not read as a whole
});

test("two names with the same sum are told apart", () => {
  // "Aa" and "BB": 31 times the first letter and the second one come to the same
  const line = (id: number, name: string) => `  {"id": ${id}, "name": "${name}", "category": "Use", "sub_category": "x", "cash": false}`;
  const table = namedItems(`{\n "items": [\n${line(1, "Aa")},\n${line(2, "BB")}\n ]\n}\n`);
  expect(["Aa", "BB", "C#"].map((name) => table.allNamed(name).map(({ id }) => id))).toEqual([[1], [2], []]);
});

/** How many letters are read into objects while `does` runs. */
function lettersRead(does: () => void): number {
  const read = vi.spyOn(JSON, "parse");
  does();
  const letters = read.mock.calls.reduce((sum, [one]) => sum + one.length, 0);
  read.mockRestore();
  return letters;
}

test("a plugin that asks for a few items does not have the whole table read into objects", () => {
  // All of them as objects took each plugin more than 10 MB in the browser, though it asks for a few
  const tables = { ...tableTexts(["items"], text) }, asks = (): void => {
    const { log } = play((leafpeek) => leafpeek.draw(() => [{ type: "notice", text: `${leafpeek.items.lookAlikes("Red Potion").length} ${leafpeek.items.byId(LINES[0]!.id)?.name}` }]), [state(), state()], { tables });
    expect(log).toEqual([]);
  };
  const small = shared.length + pictures.length;
  expect(lettersRead(asks)).toBeLessThan(small + TABLE.length / 10);
  // The same count sees it where the whole is read
  tables["items.json"] = OTHERWISE["all on one line"]!;
  expect(lettersRead(() => namedItems(tables["items.json"]!))).toBeGreaterThan(TABLE.length / 2);
});
