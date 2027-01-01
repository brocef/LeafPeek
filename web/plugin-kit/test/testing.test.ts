import { createHash } from "node:crypto";
import { existsSync, readFileSync, readdirSync } from "node:fs";
import { expect, test } from "vitest";
import { textForChecksum } from "../src/book.js";
import type { Plugin } from "../src/index.js";
import { readYaml } from "../src/yaml.js";
import { event, play, playBook, state } from "../src/testing.js";
import { manifest } from "./given.js";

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
  expect(() => playBook(counts, changedAt(0, { laid: {} }), { sha256 })).toThrow("line 2 has laid: playBook cannot play a book with files yet");
  expect(() => playBook(counts, changedAt(0, { given: undefined }), { sha256 })).toThrow("line 2 lacks run, given or answer");
  for (const text of ["", '{"book": "x", "format": 2}']) expect(() => playBook(counts, text)).toThrow("no answer book of format 1");
});

test("a book that says how long it is is refused when a part of it is missing", () => {
  const [, ...lines] = book(LINES).split("\n").filter((line) => line !== "");
  const played = (head: object, its: string[]) => playBook(counts, [JSON.stringify({ book: "x", format: 1, ...head }), ...its].join("\n"), { sha256 });
  expect(played({ runs: 2, messages: 10 }, lines).different).toEqual([]);
  expect(() => played({ runs: 2, messages: 10 }, lines.slice(0, -1))).toThrow("the first line tells of 10 messages, and there are 9: a part is missing");
  expect(() => played({ runs: 2, messages: 7 }, lines.slice(0, 7))).toThrow("the first line tells of 2 runs, and there are 1: a part is missing");
});

test("an answer's checksum is that of the books", () => {
  const known = JSON.parse(readFileSync(new URL("answers/checksum.json", import.meta.url), "utf8"));
  expect(sha256(textForChecksum(known.answer)).slice(0, 16)).toBe(known.sha256);
  // Fields by their names, a fraction by its bits, and the data as they are sent
  expect(textForChecksum({ b: 0.1, a: "ä😀\u007f", data: { b: 0.5, a: [1, 2] } })).toBe('{"a":"\\u00e4\\ud83d\\ude00\\u007f","b":{"f64":"3fb999999999999a"},"data":"{\\"b\\": 0.5, \\"a\\": [1, 2]}"}');
});

test("messages for a test are as LeafPeek sends them, and the plugin cannot change the test's", () => {
  expect(state({ level: 3 }, { time: 8, scale: 2 })).toEqual({ type: "state", time: 8, picture_time: 8, new_picture_time: 8, values: { level: { value: 3, read_at: 8, visible: true } }, areas: {}, scale: 2, text_size: 1, unread: [] });
  const message = event("died", { exp_lost: 7 }, 4);
  play((leafpeek) => leafpeek.on("died", (one) => { one.data.exp_lost = 8; }), [message]);
  expect(message).toEqual({ type: "event", event: { kind: "died", stint: 1, time: 4, sequence: 1, data: { exp_lost: 7 } } });
  expect(play(counts, [message], { where: "program" })).toEqual({ drawings: [null], last: null, log: [], files: {}, ended: expect.any(Promise) });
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
  expect(log).toEqual([]);
  expect(play(file("told"), [state()], { settings: { goal: 7 } }).last?.panel).toEqual([{ type: "notice", text: "0 of 7 at undefined" }]);
  expect(() => play(file("told"), [state()], { manifest: manifest("reads: []") })).toThrow('asks for "died", which the manifest does not name');
  expect(() => play({} as never, [])).toThrow("play takes a plugin's file");
  expect(() => play(new URL("../answers/checksum.json", file("told")), [])).toThrow("does not begin with a manifest");
});

test("a manifest that LeafPeek would not take whole is an error", () => {
  const start = (text: string) => () => play(() => {}, [], { manifest: text });
  const reads = "reads: []";
  for (const [text, why] of [
    ["title: A\nversion: 1.0.0\nkit: 1\nreads: []", 'it needs a "name"'],
    ["name: A b\ntitle: A\nversion: 1.0.0\nkit: 1\nreads: []", 'it needs a "name", of 1 to 40 of the letters a to z, digits, _ and -'],
    ["name: a\nversion: 1.0.0\nkit: 1\nreads: []", 'it needs a "title"'],
    ["name: a\ntitle: A\nkit: 1\nreads: []", 'it needs a "version" of three numbers, such as 1.0.0'],
    ["name: a\ntitle: A\nversion: 1.0\nkit: 1\nreads: []", 'it needs a "version" of three numbers'],
    ["name: a\ntitle: A\nversion: 1.0.0\nreads: []", 'it needs the number of the kit that the plugin is written for: "kit: 1"'],
    ["name: a\ntitle: A\nversion: 1.0.0\nkit: 7\nreads: []", 'the plugin needs a newer LeafPeek: it says "kit: 7", and this one has 1'],
    [manifest(), 'it needs "reads": a list of the panels that the plugin reads, if only as [], or all'],
    [manifest("reads: [shops]"), 'its "reads": there is no panel "shops". Did you mean "shop"?'],
    [manifest(reads, "events: died"), 'its "events" has to be a list of names, such as [exp_received]'],
    [manifest(reads, "events: [exp_recieved]"), 'its "events": there is no event "exp_recieved". Did you mean "exp_received"?'],
    [manifest(reads, "events: [session_started]"), "the event session_started is now called stint_started"],
    [manifest(reads, "events: [value_changed:shop]"), "there is no value whose change is told of this name"],
    [manifest(reads, "evnets: []"), 'there is no field "evnets". Did you mean "events"?'],
    [manifest(reads, "command: [python, main.py]"), 'it has a "command"'],
    [manifest(reads, "every_picture: 1"), 'its "every_picture" has to be true or false'],
    [manifest(reads, 'on: "x"'), 'its "on" has to be true or false'],
    [manifest(reads, "short_title: Much too long a title"), 'its "short_title" has to be a text of at most 16 letters'],
    [manifest(reads, "groups:", "  a: {shown: true}"), 'under "groups", a: it needs a "description"'],
    [manifest(reads, "groups:", "  a: {description: x, hidden: true}"), 'under "groups", a: there is no field of this name'],
    [manifest(reads, "groups:", ...Array.from({ length: 9 }, (_, at) => `  g${at}: {description: x}`)), 'it has more than 8 "groups"'],
    ["reads: [", "line 1 of the manifest: a [ is not closed"],
  ] as const) expect(start(text), text).toThrow(why);
  for (const text of [manifest(reads, "on: false", "every_picture: true", "short_title: Kills", "events: [died, value_changed:map]", "groups:", "  a: {description: x, shown: false}"), manifest("reads: all", "tables: []")]) expect(start(text)).not.toThrow();
});

test("a setting that LeafPeek would leave out is an error, and so is a test's that it would never send", () => {
  const declared = (setting: string, name = "goal") => manifest("reads: []", "settings:", `  ${name}: ${setting}`);
  const start = (text: string, settings?: object, where?: "program") => () => play(({ settings: its }) => void ({ ...its }), [state()], { manifest: text, settings: settings as never, where });
  for (const [text, why] of [
    [declared("{type: wholenumber, default: 3, description: x}"), 'under "settings", goal: its "type" has to be one of text, integer, number, boolean, and not wholenumber'],
    [declared("{type: integer, description: x}"), 'it needs a "default"'],
    [declared("{type: integer, default: 1.5, description: x}"), 'its "default" has to be a whole number'],
    [declared("{type: integer, default: 9, maximum: 5, description: x}"), 'its "default" has to be a whole number of at most 5'],
    [declared("{type: integer, default: 9, minimum: 7, maximum: 5, description: x}"), 'its "minimum" is above its "maximum"'],
    [declared("{type: text, default: a, minimum: 7, description: x}"), 'only an integer or a number has a "minimum"'],
    [declared("{type: integer, default: 9}"), 'it needs a "description"'],
    [declared("{type: integer, defualt: 9, description: x}"), 'there is no field "defualt". Did you mean "default"?'],
    [declared("{type: integer, default: 9, description: x}", "Goal"), "a name has lowercase letters"],
    [declared("{type: integer, default: 9, description: x}", "started"), "LeafPeek keeps this name for itself"],
    [declared("5"), "its declaration has to be names and values"],
  ] as const) expect(start(text), text).toThrow(why);
  const goal = declared("{type: integer, default: 3, minimum: 1, maximum: 9, description: x}");
  expect(start(goal, { goal: 9 })).not.toThrow();
  expect(start(goal, { gaol: 9 })).toThrow('the test\'s settings: there is no setting "gaol". Did you mean "goal"?');
  expect(start(goal, { goal: 10 })).toThrow("the test's settings: goal has to be a whole number from 1 to 9");
  expect(start(goal, { goal: "3" })).toThrow("goal has to be a whole number from 1 to 9, and not a text");
  expect(() => play(() => {}, [{ type: "settings", settings: { gaol: 2 } }], { manifest: goal })).toThrow('there is no setting "gaol"');
  // One for the player's own computer is missing in a page, as LeafPeek leaves it out there
  const local = declared("{type: integer, default: 3, local: true, description: x}");
  expect([undefined, "program" as const].map((where) => { let has; play(({ settings }) => { has = "goal" in settings; }, [state()], { manifest: local, where }); return has; })).toEqual([false, true]);
  // To read it there all the same says why it is missing
  const reads = (text: string): string => play(({ settings, draw }) => draw(() => [{ type: "notice", text: String(settings.goal) }]), [state()], { manifest: text }).log[0];
  expect(reads(local)).toBe('TypeError: the setting goal is there only in local development, since the manifest says "local: true" of it, and never in a web page. Ask `"goal" in settings` before you read it');
  expect(reads(manifest("reads: []"))).toBe("TypeError: there is no setting of this name. There are none");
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
    more: { deep: { type: "number", default: -1.5, words: ["a", "b"], description: "x, y: z" }, yes_or_no: true }, long: "one two\n", lines: "a # b\n\nc\n", folded: "one two", url: "http://a.example/#b",
  });
  // What it does not know it says, with the line, and does not guess
  for (const [text, why] of [["a: 1\nb: &x 2", "line 2 of the manifest: a value that begins with &"], ["a: 1\na: 2", "line 2 of the manifest: its name stands there twice"], ["a\n", "line 1 of the manifest: it has no name"], ["- a: 1", "line 1"], ["a: 'x", "a quote is not closed"],
    ["a: 1\n   b: 2\n c: 3", "of the manifest"], ['a: "x" y', "something stands after the value"], ["", "no list of names"],
    // LeafPeek reads YAML 1.1, where each of these is another number than it looks like, or a date
    ...["010", "1:30", "1_000", "0x1F", "1e5", "1.5e+3", ".inf", "2026-12-29", "-.5"].map((word) => [`a: ${word}`, "such a number or date is not known here"] as const)] as const) expect(() => readYaml(text), text).toThrow(why);
});

test("the manifests of LeafPeek's own plugins can be read", () => {
  const folders = ["leafpeek/plugins/", "plugins/"].map((folder) => new URL(`../../../${folder}`, import.meta.url));
  const manifests = folders.flatMap((folder) => readdirSync(folder).map((name) => new URL(`${name}/plugin.yaml`, folder))).filter((manifest) => existsSync(manifest));
  expect(manifests.length).toBeGreaterThanOrEqual(4);
  for (const manifest of manifests) {
    const { title, reads, events, settings } = readYaml(readFileSync(manifest, "utf8"));
    expect([typeof title, reads === "all" || Array.isArray(reads), Array.isArray(events ?? []), typeof (settings ?? {})], String(manifest)).toEqual(["string", true, true, "object"]);
  }
});
