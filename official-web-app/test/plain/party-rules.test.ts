// What a page may send of a party, and what becomes of it (shared/party.ts).
import { describe, expect, it } from "vitest";
import { codeFrom, codeText, ITEMS, noCount, readCode, readCounts, readName } from "../../shared/party.ts";

const [DUST, COUPON, PASS] = ITEMS;
const dust = { item: DUST, count: 12, age: 3, how: "read", at_least: false };
const sent = (change: object = {}) => [{ ...dust, ...change }, noCount(COUPON), noCount(PASS)];

describe("a code", () => {
  it("has 8 of 32 letters, none of which looks like another, and each byte gives one", () => {
    const letters = new Set(Array.from({ length: 32 }, (_, at) => codeFrom(new Uint8Array(8).fill(at))[0]!));
    expect(letters.size).toBe(32);
    expect([...letters].join("")).not.toMatch(/[IO01]/);
    expect(codeFrom(new Uint8Array(8).fill(255))).toBe(codeFrom(new Uint8Array(8).fill(31)));
    expect(codeText("K7QM3XWD")).toBe("K7QM-3XWD");
  });

  it.each(["K7QM-3XWD", "k7qm3xwd", " k7qm – 3xwd ", "K7QM 3XWD\n"])("typed as %j is read", (typed) => expect(readCode(typed)).toBe("K7QM3XWD"));
  it.each(["", "K7QM-3XW", "K7QM-3XWDD", "K7QM-3XW0", "K7QM-3XWI", "K7QM'3XWD", "x".repeat(10_000)])("%j is none", (typed) => expect(readCode(typed)).toBeUndefined());
});

describe("a name", () => {
  it.each([
    ["Ann", "Ann"], ["  Ann \n Bee ", "Ann Bee"], ["a\u202Eb\u200Bc\u0000d\u2066e\uFEFF\u00AD", "abcde"], ["<b>x</b>", "<b>x</b>"], ["\u{1F341}".repeat(20), "\u{1F341}".repeat(20)], ["\uD83Cx", "x"], ["Jos\u00E9", "Jos\u00E9"],
  ])("%j becomes %j", (typed, name) => expect(readName(typed)).toBe(name));
  it.each(["", "  ", "\u200B\u202E", "\u3164", "x".repeat(21), "\u{1F341}".repeat(21), "x".repeat(201)])("%j is refused", (typed) => expect(readName(typed)).toBeUndefined());
});

describe("the numbers", () => {
  it("are the three items in their order, each with a number or none", () => {
    expect(readCounts(sent())).toEqual(sent());
    expect(readCounts([...sent({ count: 0, how: "typed", at_least: true })].reverse())).toEqual(sent({ count: 0, how: "typed", at_least: true }));
    expect(readCounts(sent({ count: 9999, age: 86_400 }))).toBeDefined();
  });
  it("of an item without one keep nothing else that was said", () => {
    expect(readCounts([{ item: DUST, count: null, age: 5, how: "read", at_least: true }, noCount(COUPON), noCount(PASS)])).toEqual(ITEMS.map(noCount));
  });
  it.each<[string, unknown]>([
    ["a negative number", sent({ count: -1 })], ["10,000", sent({ count: 10_000 })], ["a fraction", sent({ count: 1.5 })], ["a text", sent({ count: "12" })], ["a fourth item", [...sent(), { ...dust, item: 2000000 }]],
    ["another item", sent({ item: 2000000 })], ["an item twice", [dust, dust, noCount(PASS)]], ["two items", sent().slice(1)], ["an unknown field", sent({ level: 41 })], ["an unknown field beside none", [{ ...noCount(DUST), map: "x" }, ...sent().slice(1)]],
    ["no age", sent({ age: null })], ["an age of more than a day", sent({ age: 86_401 })], ["another way", sent({ how: "MARKER" })], ["no mark", sent({ at_least: undefined })], ["nothing", null], ["a list of nothing", [null, null, null]], ["an object", { ...sent() }],
  ])("%s is refused", (_, what) => expect(readCounts(what)).toBeUndefined());
});
