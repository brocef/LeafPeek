import { createHash } from "node:crypto";
import { existsSync, readFileSync, readdirSync } from "node:fs";
import { expect, test } from "vitest";
import { textForChecksum } from "../src/book.js";
import type { Plugin } from "../src/index.js";
import { readYaml } from "../src/yaml.js";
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
  expect(play(counts, [message], { where: "program" })).toEqual({ drawings: [null], last: null, log: [], ended: expect.any(Promise) });
});

test("the clocks of a test go on together, and give the date that a time stands for", () => {
  const told: unknown[] = [];
  const plugin: Plugin = ({ clock, on, draw }) => {
    on("died", ({ time }) => told.push([clock.seconds(), clock.date(), clock.secondsOf(time)]));
    draw(({ time }) => { told.push([clock.seconds(), clock.date(), clock.secondsOf(time)]); return []; });
  };
  play(plugin, [event("died", {}, 5), state({}, { time: 60 }), event("died", {}, 59)], { date: "2026-12-29T23:59:30-05:00" });
  const start = Date.parse("2026-12-29T23:59:30-05:00") / 1000;
  expect(told).toEqual([[start + 5, "2026-12-29T23:59:35-05:00", start + 5], [start + 60, "2026-12-30T00:00:30-05:00", start + 60], [start + 60, "2026-12-30T00:00:30-05:00", start + 59]]);
  expect(() => play(plugin, [], { date: "2026-12-29T23:59:30" })).toThrow("has its zone");
});

test("a drawing that LeafPeek would refuse is told, once while it stays so", () => {
  let text: unknown = 5;
  const { log, last } = play((leafpeek) => {
    leafpeek.on("died", () => { text = "x"; });
    leafpeek.draw(() => [{ type: "notice", text: text as string }]);
  }, [state(), state(), event("died"), state()]);
  expect(log).toEqual(["LeafPeek would refuse this drawing. panel 1, notice: text is a number, not text. Write String(…) around it"]);
  expect(last?.panel).toEqual([{ type: "notice", text: "x" }]);
});

const file = (name: string): URL => new URL(`plugins/${name}.js`, import.meta.url);

test("a plugin's file is played with the manifest at its head", () => {
  const { last, log } = play(file("told"), [event("died"), state({ level: 3 })]);
  expect(last?.panel).toEqual([{ type: "notice", text: "1 of 5 at 3" }]);
  expect(log).toEqual(['the plugin uses state.values.shop, which it never gets: the manifest does not name shop under "reads"']);
  expect(play(file("told"), [state()], { settings: { goal: 7 } }).last?.panel).toEqual([{ type: "notice", text: "0 of 7 at undefined" }]);
  expect(() => play(file("told"), [state()], { manifest: "reads: []" })).toThrow('asks for "died", which the manifest does not name');
  expect(() => play({} as never, [])).toThrow("play takes a plugin's file");
  expect(() => play(new URL("../answers/checksum.json", file("told")), [])).toThrow("does not begin with a manifest");
});

test("a manifest that names no panels, or a strange one, is told", () => {
  const start = (manifest: string) => () => play(() => {}, [], { manifest });
  expect(start("name: a")).toThrow('the manifest needs "reads"');
  expect(start("reads: [shops]")).toThrow('the manifest\'s reads name "shops", which is no panel. The panels are status_bar, ');
  expect(start("reads: []\nevents: died")).toThrow("the manifest's events are not a list of names");
  expect(start("reads: [")).toThrow("line 1 of the manifest: a [ is not closed");
});

test("the YAML of a manifest is read as LeafPeek reads it", () => {
  expect(readYaml(`
# a comment
name: 'it''s'   # another
title: "a: \\"b\\" \\u00e9"
version: 1.0.0
events:
- died
- value_changed:map
reads: [shop, "to_sell",
  inventory]
empty:
more:
  deep: {type: number, default: -1.5, words: [a, b], description: "x, y: z"}
  # between
  yes_or_no: true
long: >
  one
  two
lines: |
  a # b

  c
folded: one
  two
url: http://a.example/#b
`)).toEqual({
    name: "it's", title: 'a: "b" é', version: "1.0.0", events: ["died", "value_changed:map"], reads: ["shop", "to_sell", "inventory"], empty: null,
    more: { deep: { type: "number", default: -1.5, words: ["a", "b"], description: "x, y: z" }, yes_or_no: true }, long: "one two", lines: "a # b\n\nc", folded: "one two", url: "http://a.example/#b",
  });
  // What it does not know it says, with the line, and does not guess
  for (const [text, why] of [["a: 1\nb: &x 2", "line 2 of the manifest: a value that begins with &"], ["a: 1\na: 2", "line 2 of the manifest: its name stands there twice"], ["a\n", "line 1 of the manifest: it has no name"], ["- a: 1", "line 1"], ["a: 'x", "a quote is not closed"],
    ["a: 1\n   b: 2\n c: 3", "of the manifest"], ['a: "x" y', "something stands after the value"], ["", "no list of names"]] as const) expect(() => readYaml(text), text).toThrow(why);
});

test("the manifests of LeafPeek's own plugins can be read", () => {
  const folder = new URL("../../../leafpeek/plugins/", import.meta.url);
  const manifests = readdirSync(folder).map((name) => new URL(`${name}/plugin.yaml`, folder)).filter((manifest) => existsSync(manifest));
  expect(manifests.length).toBeGreaterThanOrEqual(4);
  for (const manifest of manifests) {
    const { title, reads, events, settings } = readYaml(readFileSync(manifest, "utf8"));
    expect([typeof title, reads === "all" || Array.isArray(reads), Array.isArray(events ?? []), typeof (settings ?? {})], String(manifest)).toEqual(["string", true, true, "object"]);
  }
});
