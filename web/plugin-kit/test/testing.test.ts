import { createHash } from "node:crypto";
import { existsSync, readFileSync, readdirSync } from "node:fs";
import { describe, expect, test } from "vitest";
import { textForChecksum } from "../src/book.js";
import type { FileError, Plugin } from "../src/index.js";
import { readYaml } from "../src/yaml.js";
import { event, play, playBook, playBookInTurn, state } from "../src/testing.js";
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
const book = (lines: unknown[], head: object = {}): string => [{ book: "made up", format: 1, ...head }, ...lines].map((line) => JSON.stringify(line)).join("\n") + "\n";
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
  expect(() => playBook(counts, changedAt(0, { laid: {} }), { sha256 })).toThrow("line 2 has laid: playBook waits for nothing, and a plugin with files does. Use: await playBookInTurn(plugin, text)");
  expect(() => playBook(counts, changedAt(0, { database: {} }), { sha256 })).toThrow("line 2 has database: a book with a database cannot be played yet");
  expect(() => playBook(counts, changedAt(0, { given: undefined }), { sha256 })).toThrow("line 2 lacks run, given or answer");
  for (const text of ["", '{"book": "x", "format": 2}']) expect(() => playBook(counts, text)).toThrow("no answer book of format 1");
});

test("a book of which a part is missing is refused", async () => {
  expect(playBook(counts, book(LINES, { runs: 2, messages: 10 }), { sha256 }).different).toEqual([]);
  for (const [lines, head, why] of [[LINES.slice(0, -1), { runs: 2, messages: 10 }, "the book's first line says 10 messages, and it has 9"], [LINES.slice(0, 8), { runs: 2 }, "the book's first line says 2 runs, and it has 1"]] as const) {
    expect(() => playBook(counts, book([...lines], head), { sha256 })).toThrow(why);
    await expect(playBookInTurn(counts, book([...lines], head), { sha256 })).rejects.toThrow(why);
  }
});

/** Keeps a count in a file and a list in another, and says so when it cannot. */
const keeps: Plugin = async ({ files, on, draw, end, clicked }) => {
  clicked(() => { count = 0; });
  let count = 0, notice = "", over = "";
  const reasonOf = (error: unknown): string => (error as FileError).reason;
  try {
    const kept = await files.read("count.json");
    if (kept !== null) ({ count } = JSON.parse(kept));
  } catch (error) {
    if (reasonOf(error) === undefined || reasonOf(error) === "no text") await files.move("count.json", "count-damaged.json");
    else notice = `the count could not be opened (${reasonOf(error)}); it stays`;
  }
  on("died", async () => {
    count += 1;
    await files.write("count.json", JSON.stringify({ count, by: ["x"] }));
  });
  on("revived", async () => {
    try {
      await files.append("list.jsonl", `${JSON.stringify({ count })}\n`);
      notice = "";
    } catch (error) {
      notice = `could not save the session: ${reasonOf(error)}`;
    }
  });
  on("stint_started", () => files.remove("list.jsonl"));
  end(() => { over = "over"; void files.write("over.txt", over); });
  draw(() => [{ type: "row", pieces: [{ text: `count ${count}` }, { button: "Reset", id: "reset" }], mono: true, mark: "none", tone: "neutral" }, notice !== "" && { type: "row", pieces: [{ text: notice }], mono: true, mark: "none", tone: "bad" }]);
};

describe("a book with files", () => {
  const HELLO = { type: "hello", protocol: 1, leafpeek: "0.4.0", data_folder: "/made/up", settings: {} }, STINT = { type: "event", event: { ...DIED.event, kind: "stint_started" } };
  const STATE = { type: "state", time: 1.0, picture_time: null, new_picture_time: null, values: {}, areas: {}, scale: 1, text_size: 1, unread: [] };
  /** Rows as the Rust version sends them. */
  const row = (text: string) => ({ parts: [{ text }, { button: "Reset", id: "reset" }], colour: "#ffe060" }), red = (text: string) => ({ parts: [{ text }], colour: "#FF5050" });
  const draws = (...panel: unknown[]) => ({ type: "draw", shapes: [], panel, data: null });
  const KEEPS = [
    { run: "kept", web: true, given: HELLO, answer: null, laid: { "count.json": '{"count": 4}' } }, // 2
    { run: "kept", given: STATE, answer: draws(row("count 4")) },
    { run: "kept", given: DIED, answer: null, files: { "count.json": '{"by": ["x"], "count": 5.0}' } },
    { run: "kept", given: { "~": {} }, answer: { "~": { panel: [row("count 5")] } } }, // 5
    { run: "kept", given: REVIVED, answer: null, files: { "list.jsonl": '{"count": 5}\n' } },
    { run: "kept", given: REVIVED, answer: null, laid: { "list.jsonl": { folder: true } } },
    { run: "kept", given: { "~": {} }, answer: { "~": { panel: [row("count 5"), red("could not save the session: Is a directory")] } } }, // 8
    { run: "kept", given: REVIVED, answer: null, laid: { "list.jsonl": null }, files: { "list.jsonl": '{"count": 5}\n' } },
    { run: "kept", given: { type: "goodbye" }, answer: null, files: { "over.txt": "over" } }, // 10
    // It starts anew on the folder as it is
    { run: "kept", given: HELLO, answer: null },
    { run: "kept", given: { "~": {} }, answer: { "~": { panel: [row("count 5")] } } }, // 12
    { run: "kept", given: STINT, answer: null, files: { "list.jsonl": null } },
    { run: "no text", web: false, given: HELLO, answer: null, laid: { "count.json": { bytes: "ff00" } }, files: { "count-damaged.json": { bytes: "ff00" }, "count.json": null } }, // 14
    { run: "no text", given: STATE, answer: draws(row("count 0")) },
    { run: "a folder", web: false, given: HELLO, answer: null, laid: { "count.json": { folder: true } } }, // 16
    { run: "a folder", given: STATE, answer: draws(row("count 0"), red("the count could not be opened (Is a directory); it stays")) },
  ];
  const keepsWith = (at: number, fields: object): string => book(KEEPS.map((line, number) => (number === at - 2 ? { ...line, ...fields } : line)));

  test("is played message by message, each once the plugin is done with the one before", async () => {
    expect(await playBookInTurn(keeps, book(KEEPS))).toEqual({
      runs: 3, messages: 16, different: [],
      leftOut: [
        { line: 8, run: "kept", at: "panel/1/pieces/0", book: "Is a directory", now: "failed" },
        { line: 17, run: "a folder", at: "panel/1/pieces/0", book: "Is a directory", now: "failed" },
      ],
    });
  });

  /** Writes this text at each death. */
  const writes = (name: string, text: string): Plugin => ({ files, on }) => on("died", () => files.write(name, text));
  const LAID = '{"a": 1}\n{"b": ';
  test.each<[string, { name: string; laid?: string; book: string; now: string; why?: string }]>([
    ["JSON that is written in another way", { name: "a.json", book: '{"a": 1, "b": 2}', now: '{"b":2.0,"a":1}\n' }],
    ["a text without its quotation marks in a .json", { name: "a.json", book: '"hello"', now: "hello", why: "files/a.json/value: only in the book" }],
    ["a text with quotation marks where the book has none", { name: "a.json", book: "hello", now: '"hello"', why: "files/a.json/no JSON: only in the book" }],
    ["lines that are written in another way", { name: "a.jsonl", book: '{"a": 1}\n{"b": ', now: '{"a":1}\n{"b": ' }],
    ["a text without its quotation marks in a line", { name: "a.jsonl", book: '"hello"\n', now: "hello\n", why: "files/a.jsonl/lines/0/value: only in the book" }],
    ["a last line without its end", { name: "a.jsonl", book: '{"a": 1}\n', now: '{"a": 1}', why: "files/a.jsonl/ended: true in the book, false now" }],
    ["a last line with an end that it should not have", { name: "a.jsonl", book: '{"a": 1}', now: '{"a": 1}\n', why: "files/a.jsonl/ended: false in the book, true now" }],
    ["a new line behind those that were laid", { name: "a.jsonl", laid: LAID, book: `${LAID}\n{"c": 1}\n`, now: `${LAID}\n{"c":1}\n` }],
    ["a laid line that is written in another way", { name: "a.jsonl", laid: LAID, book: `${LAID}\n{"c": 1}\n`, now: '{"a":1}\n{"b": \n{"c":1}\n', why: expect.stringMatching(/^files\/a\.jsonl\/laid: /) }],
    ["a laid line with another end", { name: "a.jsonl", laid: '{"a": 1}\r\n', book: '{"a": 1}\r\n{"c": 1}\n', now: '{"a": 1}\n{"c": 1}\n', why: expect.stringMatching(/^files\/a\.jsonl\/laid: /) }],
    ["a laid list under another name", { name: "b.jsonl", laid: LAID, book: LAID, now: '{"a":1}\n{"b": ', why: expect.stringMatching(/^files\/b\.jsonl\/laid: /) }],
    ["a laid list that the book itself has otherwise", { name: "a.jsonl", laid: LAID, book: '{"a": 2}\n', now: '{"a":2}\n' }],
  ])("compares %s", async (_, { name, laid, book: expected, now, why }) => {
    const { different } = await playBookInTurn(writes(name, now), book([{ run: "x", given: HELLO, answer: null, ...(laid !== undefined && { laid: { "a.jsonl": laid } }) }, { run: "x", given: DIED, answer: null, files: { [name]: expected } }]));
    expect(different).toEqual(why === undefined ? [] : [{ line: 3, run: "x", why }]);
  });

  const KEPT = '{"a": 1, "b": [2]}';
  test.each([
    ["under another name, letter for letter", { "b.json": KEPT, "a.json": null }, KEPT, undefined],
    ["under another name, written in another way", { "b.json": KEPT, "a.json": null }, '{"a":1,"b":[2]}', expect.stringMatching(/^files\/b\.json\/laid: /)],
    ["under another name, where the book has another value there", { "b.json": '{"a": 2}', "a.json": null }, '{"a":2}', undefined],
  ])("a laid .json that is set aside is compared %s", async (_, files, now, why) => {
    const aside: Plugin = ({ files, on }) => on("died", async () => { await files.write("b.json", now); await files.remove("a.json"); });
    const { different } = await playBookInTurn(aside, book([{ run: "x", given: HELLO, answer: null, laid: { "a.json": KEPT } }, { run: "x", given: DIED, answer: null, files }]));
    expect(different).toEqual(why === undefined ? [] : [{ line: 3, run: "x", why }]);
  });

  test("a laid .json that the plugin writes anew in its own place counts by its value", async () => {
    const { different } = await playBookInTurn(writes("a.json", '{"b":[2],"a":1}'), book([{ run: "x", given: HELLO, answer: null, laid: { "a.json": KEPT } }, { run: "x", given: DIED, answer: null }]));
    expect(different).toEqual([]);
  });

  /** Draws a notice in each place that a drawing has for one. */
  const says = (text: string): Plugin => ({ draw, overview, data }) => {
    const rows = () => [{ type: "row" as const, pieces: [{ text }], mono: true, mark: "none" as const, tone: "bad" as const }];
    draw(rows);
    overview(rows);
    data(() => ({ notice: text }));
  };
  const noticed = (text: string, inData: string) => book([{ run: "x", given: STATE, answer: { ...draws(red(text)), overview: [red(text)], data: { notice: inData } } }]);
  test("leaves the system's own words out of a notice alone, and hands them to the test", async () => {
    const found = await playBookInTurn(says("could not save the session: there is no room"), noticed("could not save the session: No space left", "could not save the session: there is no room"));
    expect(found.different).toEqual([]);
    expect(found.leftOut).toEqual(["panel", "overview"].map((place) => ({ line: 2, run: "x", at: `${place}/0/pieces/0`, book: "No space left", now: "there is no room" })));
  });
  test.each([
    ["in the data", "could not save the session: x", "could not save the session: y", "could not save the session: x", "answer/data/notice"],
    ["where there are none", "could not save the session: ", "could not save the session: y", "could not save the session: ", "answer/panel/0/pieces/0/text"],
    ["in the middle of a text", "now it could not save the session: x", "now it could not save the session: y", "now it could not save the session: x", "answer/panel/0/pieces/0/text"],
    ["in brackets that say nothing", "it could not be opened ()", "it could not be opened (x)", "it could not be opened ()", "answer/panel/0/pieces/0/text"],
  ])("other words count %s", async (_, now, expected, inData, at) => {
    const { different, leftOut } = await playBookInTurn(says(now), noticed(expected, at.startsWith("answer/data") ? expected : inData));
    expect(different).toEqual([{ line: 2, run: "x", why: expect.stringContaining(`${at}: `) }]);
    expect(leftOut).toEqual(at.startsWith("answer/data") ? expect.any(Array) : []);
  });

  test.each([
    ["a file with another value", 4, { files: { "count.json": '{"by": ["x"], "count": 6}' } }, { line: 4, run: "kept", why: 'files/count.json/value/count: 6 in the book, 5 now' }],
    ["a file that should have changed", 4, { files: { "count.json": '{"count": 4}' } }, { line: 4, run: "kept", why: "files/count.json/value/count: 4 in the book, 5 now" }],
    ["a file that changed and should not have", 4, { files: undefined }, { line: 4, run: "kept", why: "files/count.json/value/count: 4 in the book, 5 now" }],
    ["a file that the plugin does not write", 5, { files: { "more.txt": "x" } }, { line: 5, run: "kept", why: "files/more.txt: only in the book" }],
    ["a file that is not in the book", 6, { files: undefined }, { line: 6, run: "kept", why: "files/list.jsonl: not in the book" }],
    ["another line of a list", 6, { files: { "list.jsonl": '{"count": 5}\n{"count": 5}\n' } }, { line: 6, run: "kept", why: "files/list.jsonl/lines: 2 in the book, 1 now" }],
    ["a file that should be gone", 13, { files: undefined }, { line: 13, run: "kept", why: "files/list.jsonl: only in the book" }],
    ["what the plugin writes at its end", 10, { files: undefined }, { line: 10, run: "kept", why: "files/over.txt: not in the book" }],
    ["other bytes", 14, { files: { "count-damaged.json": { bytes: "ff01" }, "count.json": null } }, { line: 14, run: "no text", why: 'files/count-damaged.json/bytes: "ff01" in the book, "ff00" now' }],
    ["other bytes that are laid", 14, { laid: { "count.json": '{"count": 2}' }, files: undefined }, { line: 15, run: "no text", why: expect.stringContaining('"count 0" in the book, "count 2" now') }],
    ["a line in the log", 4, { log: ["5"] }, { line: 4, run: "kept", why: "log: 1 in the book, 0 now" }],
    ["an old row of another colour", 3, { answer: draws({ ...row("count 4"), colour: "#00ff00" }) }, { line: 3, run: "kept", why: 'answer/panel/0/tone: "good" in the book, "neutral" now' }],
    ["a word before those of the system", 8, { answer: draws(row("count 5"), red("could not keep the session: Is a directory")) }, { line: 8, run: "kept", why: expect.stringMatching(/^answer\/panel\/1\/pieces\/0\/text/) }],
    ["a word behind those of the system", 17, { answer: draws(row("count 0"), red("the count could not be opened (Is a directory); it goes")) }, { line: 17, run: "a folder", why: expect.stringMatching(/^answer\/panel\/1\/pieces\/0\/text/) }],
  ])("finds %s", async (_, at, fields, different) => {
    expect((await playBookInTurn(keeps, keepsWith(at, fields))).different).toEqual([different]);
  });

  test("a start that fails is told for its run, and the next run is played", async () => {
    const fails: Plugin = async (leafpeek) => { if (leafpeek.where === "page") { await null; throw new Error("no"); } await keeps(leafpeek); };
    expect((await playBookInTurn(fails, book(KEEPS))).different).toEqual([{ line: 2, run: "kept", why: "the plugin did not start: Error: no" }]);
    // Also where the book has no hello before the first message
    expect((await playBookInTurn(keeps, book([{ run: "x", given: STATE, answer: draws(row("count 0")) }]))).different).toEqual([]);
  });

  test("a book without files is played as by playBook", async () => {
    expect(await playBookInTurn(counts, book(LINES), { sha256 })).toEqual({ ...playBook(counts, book(LINES), { sha256 }), leftOut: [] });
    expect((await playBookInTurn(counts, changedAt(1, { answer: answer("2 Hut") }), { sha256 })).different).toEqual(playBook(counts, changedAt(1, { answer: answer("2 Hut") }), { sha256 }).different);
  });

  test("what cannot be played is refused, and not passed", async () => {
    const refuses = (at: number, fields: object, why: string) => expect(playBookInTurn(keeps, keepsWith(at, fields))).rejects.toThrow(why);
    await refuses(3, { database: {} }, "line 3 has database: a book with a database cannot be played yet");
    await refuses(3, { laid: { "scans.sqlite3": { database: {} } } }, "line 3: scans.sqlite3 is of a kind that is not known here");
    await refuses(3, { laid: { "a.txt": { bytes: "0" } } }, "line 3: a.txt is of a kind that is not known here");
    await refuses(3, { laid: { "../a.txt": "x" } }, 'line 3: "../a.txt" cannot be the name of a plugin\'s file');
    await refuses(3, { given: undefined }, "line 3 lacks run, given or answer");
    await expect(playBookInTurn(counts, book(LINES))).rejects.toThrow("line 10 has a checksum for an answer: playBookInTurn needs a function sha256");
    await expect(playBookInTurn(keeps, "")).rejects.toThrow("no answer book of format 1");
  });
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
