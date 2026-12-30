import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { expect, test } from "vitest";
import { textForChecksum } from "../src/book.js";
import type { Plugin } from "../src/index.js";
import { event, play, playBook, state } from "../src/testing.js";

const sha256 = (text: string): string => createHash("sha256").update(text).digest("hex");

/** Counts events, and draws the count with the map's name. */
const counts: Plugin = (leafpeek) => {
  let count = leafpeek.where === "page" ? 100 : 0;
  leafpeek.on("died", () => { count += 1; });
  leafpeek.on("revived", () => leafpeek.log(`${leafpeek.clock.seconds()} ${leafpeek.clock.date()}`));
  leafpeek.draw(({ values, text_size }) => [
    { type: "row", pieces: [{ text: `${count} ${values.map?.value.name}` }] },
    { type: "stat", label: "Size", value: { number: text_size } },
  ]);
};

const STATE = { type: "state", time: 5.5, picture_time: null, new_picture_time: null, values: { map: { value: { name: "Hut" }, read_at: 1.0, visible: true } }, areas: {}, scale: 1, text_size: { f64: "3fb999999999999a" }, unread: [] };
const DIED = { type: "event", event: { kind: "died", stint: 1, time: 1, sequence: 1, data: {} } };
const REVIVED = { type: "event", event: { ...DIED.event, kind: "revived" } };
const answer = (text: string) => ({ type: "draw", shapes: [], panel: [{ type: "row", pieces: [{ text }] }, { type: "stat", label: "Size", value: { number: { f64: "3fb999999999999a" } } }], data: null });
const change = (text: string) => ({ "~": { panel: { "~": { 0: { "~": { pieces: [{ text }] } } } } } });

const LINES = [
  { run: "one", given: DIED, answer: null },
  { run: "one", given: STATE, answer: answer("1 Hut") },
  { run: "one", given: REVIVED, answer: null, date: "2026-12-29T10:00:00-05:00", log: ["5.5 2026-12-29T10:00:00-05:00"] },
  { run: "one", given: REVIVED, answer: null, clock: 77, log: ["77 2026-12-29T10:00:00-05:00"] },
  { run: "one", given: { "~": { values: { "~": { map: { "~": { value: { name: "Cave" } } } } } } }, answer: change("1 Cave") },
  // The plugin starts anew
  { run: "one", given: { type: "hello", settings: {} }, answer: null },
  { run: "one", given: { "~": {} }, answer: change("0 Cave") },
  { run: "one", given: { "~": { values: {} }, "-": ["areas"] }, answer: change("0 undefined") },
  { run: "two", web: true, given: STATE, answer: { sha256: sha256(textForChecksum({ ...answer("100 Hut"), panel: [answer("100 Hut").panel[0], { type: "stat", label: "Size", value: { number: 0.1 } }] })).slice(0, 16) } },
  { run: "two", given: { type: "click", id: "x" }, answer: answer("100 Hut") },
];
const book = (lines: unknown[]): string => [{ book: "made up", format: 1 }, ...lines].map((line) => JSON.stringify(line)).join("\n") + "\n";
const changedAt = (at: number, fields: object): string => book(LINES.map((line, number) => (number === at ? { ...line, ...fields } : line)));

test("a book is played run by run", () => {
  expect(playBook(counts, book(LINES), { sha256 })).toEqual({ runs: 2, messages: 10, different: [] });
});

test("the first difference of each run is told, with its line and place", () => {
  for (const [at, fields, different] of [
    [1, { answer: answer("2 Hut") }, { line: 3, run: "one", why: 'answer/panel/0/pieces/0/text: "2 Hut" in the book, "1 Hut" now' }],
    [9, { answer: null }, { line: 11, run: "two", why: expect.stringMatching(/^answer: null in the book/) }],
    [1, { answer: { ...answer("1 Hut"), overview: [] } }, { line: 3, run: "one", why: "answer/overview: only in the book" }],
    [2, { log: undefined }, { line: 4, run: "one", why: "log: 0 in the book, 1 now" }],
    [3, { clock: 78 }, { line: 5, run: "one", why: expect.stringMatching(/^log\/0: /) }],
    [8, { answer: { sha256: "0".repeat(16) } }, { line: 10, run: "two", why: expect.stringMatching(/^answer: another checksum/) }],
    [8, { web: false }, { line: 10, run: "two", why: expect.stringMatching(/^answer: another checksum/) }],
  ] as const) expect(playBook(counts, changedAt(at, fields), { sha256 }).different).toEqual([different]);
  const fails: Plugin = () => { throw new Error("no"); };
  expect(playBook(fails, book(LINES), { sha256 }).different).toEqual([{ line: 2, run: "one", why: "the plugin did not start: Error: no" }, { line: 10, run: "two", why: "the plugin did not start: Error: no" }]);
});

test("a book that cannot be played is refused, and not passed", () => {
  expect(() => playBook(counts, book(LINES))).toThrow("line 10 has a checksum");
  expect(() => playBook(counts, changedAt(0, { laid: {} }), { sha256 })).toThrow("line 2 has laid, and the kit has no files yet");
  expect(() => playBook(counts, changedAt(0, { given: undefined }), { sha256 })).toThrow("line 2 lacks run, given or answer");
  for (const text of ["", '{"book": "x", "format": 2}']) expect(() => playBook(counts, text)).toThrow("no answer book of format 1");
});

test("an answer's checksum is that of the books", () => {
  const known = JSON.parse(readFileSync(new URL("answers/checksum.json", import.meta.url), "utf8"));
  expect(sha256(textForChecksum(known.answer)).slice(0, 16)).toBe(known.sha256);
  // Fields by their names, a fraction by its bits, and the data as they are sent
  expect(textForChecksum({ b: 0.1, a: "ä😀\u007f", data: { b: 0.5, a: [1, 2] } })).toBe('{"a":"\\u00e4\\ud83d\\ude00\\u007f","b":{"f64":"3fb999999999999a"},"data":"{\\"b\\": 0.5, \\"a\\": [1, 2]}"}');
});

test("messages for a test are as LeafPeek sends them, and the plugin cannot change the test's", () => {
  expect(state({ level: 3 }, { time: 8, scale: 2 })).toEqual({ type: "state", time: 8, picture_time: 8, new_picture_time: 8, values: { level: { value: 3, read_at: 8, visible: true } }, areas: {}, scale: 2, text_size: 1, unread: [] });
  const message = event("died", { where: "Hut" }, 4);
  play((leafpeek) => leafpeek.on("died", (one) => { one.data.where = "changed"; }), [message]);
  expect(message).toEqual({ type: "event", event: { kind: "died", stint: 1, time: 4, sequence: 1, data: { where: "Hut" } } });
  expect(play(counts, [message], { where: "program" })).toEqual({ drawings: [null], last: null, log: [] });
});
