import { createHash } from "node:crypto";
import { existsSync, readFileSync, readdirSync } from "node:fs";
import { describe, expect, test } from "vitest";
import { textForChecksum } from "../src/book.js";
import type { Database, FileError, LeafPeek, Plugin } from "../src/index.js";
import { readYaml } from "../src/yaml.js";
import { event, play, playBook, playBookInTurn, playInTurn, state } from "../src/testing.js";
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
  expect(() => playBook(counts, changedAt(0, { database: {} }), { sha256 })).toThrow("line 2 has a database: playBook waits for nothing, and a plugin with a database does. Use: await playBookInTurn(plugin, text, { database: ");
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
    await refuses(3, { database: {} }, "line 3 has a database: playBookInTurn needs to know which file of the plugin it is");
    await refuses(3, { laid: { "scans.sqlite3": { database: {} } } }, "line 3 has a database: playBookInTurn needs to know which file of the plugin it is");
    await refuses(3, { laid: { "a.txt": { bytes: "0" } } }, "line 3: a.txt is of a kind that is not known here");
    await refuses(3, { laid: { "../a.txt": "x" } }, 'line 3: "../a.txt" cannot be the name of a plugin\'s file');
    await refuses(3, { given: undefined }, "line 3 lacks run, given or answer");
    await expect(playBookInTurn(counts, book(LINES))).rejects.toThrow("line 10 has a checksum for an answer: playBookInTurn needs a function sha256");
    await expect(playBookInTurn(keeps, "")).rejects.toThrow("no answer book of format 1");
  });
});

describe("a book with a database", () => {
  const HELLO = { type: "hello", protocol: 1, leafpeek: "0.4.0", data_folder: "/made/up", settings: {} };
  const at = (time: number) => ({ type: "state", time, picture_time: null, new_picture_time: null, values: {}, areas: {}, scale: 1, text_size: 1, unread: [] });
  /** Opens its database, and makes one of these steps at each death. */
  const does = (file: string, ...steps: ((db: Database, leafpeek: LeafPeek, time: number) => void)[]): Plugin => async (leafpeek) => {
    const db = await leafpeek.database.open(file);
    leafpeek.on("died", ({ time }) => steps.shift()?.(db, leafpeek, time));
  };
  const MINE = "mine.sqlite3", DATABASE = { file: MINE }, TABLES = "create table visits (id integer primary key, seller text); create table rows (visit integer, item text, price real)";
  /** Lines of one run: the plugin's start, and a death for each of these. */
  const run = (first: object, ...then: object[]) => [{ run: "x", given: HELLO, answer: null, ...first }, ...then.map((fields) => ({ run: "x", given: DIED, answer: null, ...fields }))];
  const played = async (plugin: Plugin, lines: unknown[], given: Parameters<typeof playBookInTurn>[2] = {}) => (await playBookInTurn(plugin, book(lines), { database: DATABASE, ...given })).different;

  /** A visit with two rows comes, a row gets another price, and the visit goes. */
  const comesAndGoes = () => does(MINE,
    (db) => db.whole(() => {
      db.run(TABLES);
      db.change("insert into visits values (1, 'A')");
      for (const [item, price] of [["Cap", 5], ["Ore", 7]] as const) db.change("insert into rows values (1, ?, ?)", [item, price]);
    }),
    (db) => db.change("update rows set price = 6.5 where item = 'Cap'"),
    () => undefined,
    (db) => db.run("delete from rows; delete from visits"));
  const COMES = [
    { database: { visits: { gone: [], new: [[1, 1, "A"]] }, rows: { gone: [], new: [[1, 1, "Cap", 5.0], [2, 1, "Ore", 7]] } } }, // 3
    { database: { rows: { gone: [[1, 1, "Cap", 5]], new: [[1, 1, "Cap", 6.5]] } } },
    {}, // 5
    { database: { visits: { gone: [[1, 1, "A"]], new: [] }, rows: { gone: [[1, 1, "Cap", 6.5], [2, 1, "Ore", 7]], new: [] } } },
  ];
  const comesWith = (line: number, fields: object) => run({}, ...COMES.map((one, place) => (place === line - 3 ? { ...one, ...fields } : one)));

  test("rows that come, change and go are compared after each message", async () => {
    expect(await playBookInTurn(comesAndGoes(), book(run({}, ...COMES)), { database: DATABASE })).toEqual({ runs: 1, messages: 5, different: [], leftOut: [] });
  });

  const VISIT = { gone: [], new: [[1, 1, "A"]] };
  test.each<[string, number, object, string]>([
    ["a row that the plugin lacks", 3, { database: { visits: VISIT, rows: { gone: [], new: [[1, 1, "Cap", 5], [2, 1, "Ore", 7], [3, 1, "Hat", 7]] } } }, "database/rows/3: only in the book"],
    ["a row too many", 3, { database: { visits: VISIT, rows: { gone: [], new: [[1, 1, "Cap", 5]] } } }, "database/rows/2: not in the book"],
    ["another value", 3, { database: { visits: VISIT, rows: { gone: [], new: [[1, 1, "Cap", 5], [2, 1, "Ore", 7.5]] } } }, "database/rows/2/3: 7.5 in the book, 7 now"],
    ["a number in the place of a text", 3, { database: { visits: { gone: [], new: [[1, "1", "A"]] }, rows: COMES[0]!.database!.rows } }, 'database/visits/1/1: "1" in the book, 1 now'],
    ["a table that only the book has", 3, { database: { ...COMES[0]!.database, more: { gone: [], new: [[1, 1]] } } }, "database/more: 1 rows in the book, 0 now"],
    ["a table that only the plugin has rows in", 3, { database: { visits: VISIT } }, "database/rows: 0 rows in the book, 2 now"],
    ["a row that should have changed", 4, { database: { rows: { gone: [[1, 1, "Cap", 5]], new: [[1, 1, "Cap", 6]] } } }, "database/rows/1/3: 6 in the book, 6.5 now"],
    ["a row that changed without a word of the book", 4, { database: undefined }, "database/rows/1/3: 5 in the book, 6.5 now"],
    ["rows that should be there where nothing changed", 5, { database: { rows: { gone: [], new: [[3, 1, "Hat", 1]] } } }, "database/rows/3: only in the book"],
    ["rows that should have gone", 6, { database: undefined }, "database/visits: 1 rows in the book, 0 now"],
  ])("finds %s", async (_, line, fields, why) => {
    expect(await played(comesAndGoes(), comesWith(line, fields))).toEqual([{ line, run: "x", why }]);
  });

  test("a row that is written one message late is told where it should have come", async () => {
    const late = does(MINE, (db) => db.run(TABLES), (db) => db.change("insert into visits values (1, 'A')"));
    expect(await played(late, run({}, { database: { visits: VISIT } }, {}))).toEqual([{ line: 3, run: "x", why: "database/visits: 1 rows in the book, 0 now" }]);
  });

  const LAID = { schema: [TABLES.split("; ")[0], TABLES.split("; ")[1], "create trigger refuses before insert on visits when new.seller = 'B' begin select raise(abort, 'not this one'); end"], rows: { visits: [[3, 3, "B"]], rows: [[7, 3, "Cap", 2], [9, 3, "Ore", 0.5]] } };
  test("a laid database is there when the plugin starts, whatever the book calls it, and its rows are no news", async () => {
    const first: unknown[] = [];
    const looks: Plugin = async ({ database, on }) => {
      const db = await database.open(MINE);
      first.push(...db.ask("select rowid as number, seller from visits"), ...db.ask("select rowid as number, price from rows"));
      on("died", () => db.change("insert into rows values (3, 'Hat', 1)"));
    };
    const lines = run({ laid: { "scans.sqlite3": { database: LAID } } }, { database: { rows: { gone: [], new: [[10, 3, "Hat", 1]] } } });
    expect(await played(looks, lines)).toEqual([]);
    expect(first).toEqual([{ number: 3, seller: "B" }, { number: 7, price: 2 }, { number: 9, price: 0.5 }]);
    // A plugin that loses what was there
    expect(await played(does(MINE, (db) => db.change("delete from rows where price = 2")), run(lines[0]!, {}))).toEqual([{ line: 3, run: "x", why: "database/rows/7: only in the book" }]);
  });

  test("a laid trigger sees no laid row go in, and refuses the plugin's", async () => {
    const kinds: unknown[] = [];
    const inserts = does(MINE, (db) => { for (const seller of ["B", "C"]) try { db.change("insert into visits (seller) values (?)", [seller]); } catch (error) { kinds.push((error as { kind: string }).kind, (error as Error).message); } });
    expect(await played(inserts, run({ laid: { [MINE]: { database: LAID } } }, { database: { visits: { gone: [], new: [[4, 4, "C"]] } } }))).toEqual([]);
    expect(kinds).toEqual(["refused", "database.change: not this one"]);
  });

  /** The plugin has one table, in which each row of a visit has its place. */
  const OTHER = { file: MINE, asks: { visits: "select distinct visit, seller from mine order by visit", rows: "select visit, item, price from mine order by visit, place" } };
  const other = (...rows: [number, number, string, string, number][]) => (db: Database) => db.whole(() => {
    db.run("create table if not exists mine (visit integer, place integer, seller text, item text, price real, primary key (visit, place)) without rowid");
    for (const row of rows) db.change("insert into mine values (?, ?, ?, ?, ?)", row);
  });
  // The first visit was written again after the second, so its last row has a higher number
  const AGAIN = { database: { visits: { gone: [], new: [[1, 1, "A"], [2, 2, "B"]] }, rows: { gone: [], new: [[1, 1, "Cap", 5], [2, 2, "Ore", 7], [3, 1, "Hat", 1]] } } };
  test("the plugin can have other tables than the book: `asks` finds its rows, and their order counts within one visit", async () => {
    const its = other([1, 1, "A", "Cap", 5], [1, 2, "A", "Hat", 1], [2, 1, "B", "Ore", 7]), swapped = other([1, 1, "A", "Hat", 1], [1, 2, "A", "Cap", 5], [2, 1, "B", "Ore", 7]);
    expect(await played(does(MINE, its), run({}, AGAIN), { database: OTHER })).toEqual([]);
    expect(await played(does(MINE, swapped), run({}, AGAIN), { database: OTHER })).toEqual([{ line: 3, run: "x", why: 'database/rows/0/1: "Cap" in the book, "Hat" now' }]);
    // A row that changes keeps its place, though the book tells of it last
    const dearer = { database: { rows: { gone: [[1, 1, "Cap", 5]], new: [[1, 1, "Cap", 6]] } } };
    expect(await played(does(MINE, its, (db) => db.change("update mine set price = 6 where item = 'Cap'")), run({}, AGAIN, dearer), { database: OTHER })).toEqual([]);
    // A question that gives the number too: then that counts
    const numbered = { file: MINE, asks: { ...OTHER.asks, visits: "select distinct visit as number, visit, seller from mine order by visit desc" } };
    expect(await played(does(MINE, its), run({}, AGAIN), { database: numbered })).toEqual([]);
    expect(await played(does(MINE, its), run({}, AGAIN), { database: { ...numbered, asks: { ...numbered.asks, visits: numbered.asks.visits.replace("visit as number", "3 - visit as number") } } })).toEqual([{ line: 3, run: "x", why: "database/visits/1/1: 1 in the book, 2 now" }]);
    expect(await played(does(MINE, its), run({}, AGAIN), { database: { ...numbered, asks: { ...numbered.asks, visits: "select 1 as number, visit, seller from mine" } } })).toEqual([{ line: 3, run: "x", why: "database/visits: the number 1 stands at two rows now" }]);
  });

  test("a row's number is a whole number: a text that looks like one, or a part of one, is told", async () => {
    const numbered = (...numbers: (number | string | null)[]) => played(does(MINE, (db) => db.whole(() => {
      db.run("create table mine (number, item text)"); // without a type, so that a text stays one
      for (const [place, number] of numbers.entries()) db.change("insert into mine values (?, ?)", [number, ["Cap", "Hat", "Cap"][place]!]);
    })), run({}, { database: { rows: { gone: [], new: [[1, "Cap"], [2, "Hat"]] } } }), { database: { file: MINE, asks: { rows: "select number, item from mine" } } });
    const told = (why: string) => [{ line: 3, run: "x", why: `database/rows: ${why}` }];
    expect(await numbered(1, 2)).toEqual([]);
    expect(await numbered(2, 1)).not.toEqual([]);
    // As an object's key both are alike, so the first would be lost without a word
    expect(await numbered("1", 2, 1)).toEqual(told('a row\'s number is "1" now, which is no whole number'));
    expect(await numbered("1", 2)).toEqual(told('a row\'s number is "1" now, which is no whole number'));
    expect(await numbered(1.5, 2)).toEqual(told("a row's number is 1.5 now, which is no whole number"));
    expect(await numbered(null, 2)).toEqual(told("a row's number is null now, which is no whole number"));
    expect(await numbered(1, 2, 2)).toEqual(told("the number 2 stands at two rows now"));
    // And in the book itself
    for (const number of ["1", 1.5, null]) await expect(played(does(MINE), run({}, { database: { rows: { gone: [], new: [[1, "Cap"], [number, "Hat"]] } } }))).rejects.toThrow(`line 3: the book has a row of rows with the number ${JSON.stringify(number)}, which is no whole number`);
  });

  test("`made` lays the book's rows in the plugin's own form, and what it loses is told", async () => {
    const laid = { schema: LAID.schema, rows: { visits: [[1, 1, "A"]], rows: [[1, 1, "Cap", 5], [2, 1, "Hat", 1]] } };
    const makes = (most: number) => async ({ rows }: { rows: Record<string, unknown[][]> }) => {
      const its = rows.rows!.slice(0, most).map(([, visit, item, price], place) => [visit, place, rows.visits!.find(([, id]) => id === visit)![2], item, price] as [number, number, string, string, number]);
      return (await playInTurn(does(MINE, other(...its)), [event("died")])).files[MINE] as Uint8Array;
    };
    const lines = run({ laid: { "scans.sqlite3": { database: laid } } }, { database: { rows: { gone: [], new: [[3, 1, "Ore", 7]] } } });
    expect(await played(does(MINE, other([1, 5, "A", "Ore", 7])), lines, { database: { ...OTHER, made: makes(9) } })).toEqual([]);
    expect(await played(does(MINE), lines, { database: { ...OTHER, made: makes(1) } })).toEqual([{ line: 2, run: "x", why: "database/rows: 2 in the book, 1 now" }]);
  });

  test("a question that fails or gives other columns is told with its table", async () => {
    const asks = (rows: string) => played(does(MINE, other([1, 1, "A", "Cap", 5], [1, 2, "A", "Hat", 1], [2, 1, "B", "Ore", 7])), run({}, AGAIN), { database: { file: MINE, asks: { ...OTHER.asks, rows } } });
    expect(await asks("select no_such from mine")).toEqual([{ line: 3, run: "x", why: expect.stringMatching(/^database\/rows: it cannot be asked: .*no such column: no_such/) }]);
    expect(await asks("select visit from mine")).toEqual([{ line: 3, run: "x", why: "database/rows: a row has 4 values in the book, its number among them, and 1 now" }]);
  });

  test("a file that is no database, and a folder in its place, are laid as the book says", async () => {
    const kinds: string[] = [];
    const opens: Plugin = async ({ database, files }) => {
      try { await database.open(MINE); } catch (error) { kinds.push((error as { kind: string }).kind); }
      if (kinds.at(-1) === "damaged") await files.move(MINE, "aside.sqlite3");
    };
    expect(await played(opens, [{ run: "x", given: HELLO, answer: null, laid: { "scans.sqlite3": "no database" }, files: { "aside.sqlite3": "no database" } }, { run: "y", given: HELLO, answer: null, laid: { "scans.sqlite3": { folder: true } } }])).toEqual([]);
    expect(kinds).toEqual(["damaged", "refused"]);
  });

  test("`ahead` sets the computer's clock so many seconds before LeafPeek's own", async () => {
    const dated: Plugin = async ({ clock, database, draw }) => {
      const db = await database.open(MINE);
      db.run("create table if not exists times (computers real, leafpeeks real)");
      draw(({ time }) => { db.change("insert into times values (?, ?)", [clock.seconds(), time]); return []; });
    };
    const drawn = { type: "draw", shapes: [], panel: [], data: null };
    const lines = (ahead?: number) => [
      { run: "x", given: HELLO, answer: null, ...(ahead !== undefined && { ahead }) },
      { run: "x", given: at(2.25), answer: drawn, database: { times: { gone: [], new: [[1, 1296000002.25, 2.25]] } } },
      { run: "x", given: at(3), clock: 7, answer: { "~": {} }, database: { times: { gone: [], new: [[2, 7, 3]] } } },
      { run: "y", given: HELLO, answer: null },
      { run: "y", given: at(4), answer: drawn, database: { times: { gone: [], new: [[1, 4, 4]] } } },
    ];
    expect(await played(dated, lines(1296000000))).toEqual([]);
    expect(await played(dated, lines())).toEqual([{ line: 3, run: "x", why: "database/times/1/1: 1296000002.25 in the book, 2.25 now" }]);
    await expect(played(dated, lines(0.5))).rejects.toThrow("line 2 has an ahead that is no whole number");
    await expect(played(dated, lines().map((line, place) => (place === 1 ? { ...line, ahead: 1 } : line)))).rejects.toThrow("line 3 has ahead, which belongs into the first line of a run");
    // Where nothing waits it is the same
    const says: Plugin = ({ clock, draw }) => draw(({ time }) => [{ type: "stat", label: "Time", value: { number: clock.seconds() - time } }]);
    expect(playBook(says, book([{ run: "x", ahead: 9, given: at(2), answer: { ...drawn, panel: [{ type: "stat", label: "Time", value: { number: 9 } }] } }])).different).toEqual([]);
  });

  test("with `ahead` the computer's clock is right from the run's first line on, before any state", async () => {
    const starts: Plugin = async ({ clock, database, on }) => {
      const db = await database.open(MINE), notes = (what: string) => db.change("insert into times values (?, ?)", [what, clock.seconds()]);
      db.run("create table if not exists times (what text, computers real)");
      notes("start");
      on("died", () => notes("died"));
    };
    const lines = (first: object, second: object, seconds: number[]) => [
      { run: "x", given: HELLO, answer: null, ...first, database: { times: { gone: [], new: [[1, "start", seconds[0]]] } } },
      { run: "x", given: event("died"), answer: null, ...second, database: { times: { gone: [], new: [[2, "died", seconds[1]]] } } },
      // The next run has its own, and without one both clocks begin at 0
      { run: "y", given: HELLO, answer: null, database: { times: { gone: [], new: [[1, "start", 0]] } } },
    ];
    expect(await played(starts, lines({ ahead: 1296000000 }, {}, [1296000000, 1296000000]))).toEqual([]);
    expect(await played(starts, lines({ ahead: 1296000000, clock: 1296000007.5 }, {}, [1296000007.5, 1296000007.5]))).toEqual([]);
    expect(await played(starts, lines({ ahead: 1296000000 }, { clock: 5 }, [1296000000, 5]))).toEqual([]);
    // Where nothing waits it is the same
    const began: number[] = [], says: Plugin = ({ clock }) => { began.push(clock.seconds()); };
    playBook(says, book([{ run: "x", ahead: 9, given: HELLO, answer: null }, { run: "y", given: HELLO, answer: null }]));
    expect(began).toEqual([9, 0]);
  });

  test("a change that goes over in pieces is compared after its own message", async () => {
    const LONG = "x".repeat(900), rows = (from: number, many: number) => Array.from({ length: many }, (_, place) => [from + place, LONG]);
    const large = does(MINE, (db) => db.run(`create table a (b); with recursive m(x) as (select 1 union all select x + 1 from m limit 2000) insert into a select '${LONG}' from m`), (db) => db.change("insert into a values (?)", [LONG]));
    expect(await played(large, run({}, { database: { a: { gone: [], new: rows(1, 2000) } } }, { database: { a: { gone: [], new: rows(2001, 1) } } }))).toEqual([]);
  });

  test("a hand-over that was refused is compared when it has gone over", async () => {
    const fills: Plugin = async ({ database, files, on, draw }) => {
      const db = await database.open(MINE), asked: string[] = [];
      db.run("create table a (b)");
      await db.saved();
      await files.write("large.txt", "x".repeat(60_000));
      on("died", () => { db.run("with recursive m(x) as (select 1 union all select x + 1 from m limit 30) insert into a select hex(zeroblob(500)) from m"); db.saved().catch(({ kind }) => asked.push(kind)); });
      on("revived", () => files.remove("large.txt"));
      draw(() => asked.map((text) => ({ type: "notice", text })));
    };
    const drawn = { type: "draw", shapes: [], panel: [{ type: "notice", text: "full" }], data: null }, added = { a: { gone: [], new: Array.from({ length: 30 }, (_, place) => [place + 1, "00".repeat(500)]) } };
    const NO_ROOM = "leafpeek.database: LeafPeek had no room for the last changes of mine.sqlite3, so they are not kept yet, and it takes no others until there is room. It is asked again every 10 seconds";
    const lines = (...told: object[]) => [
      { run: "x", given: HELLO, answer: null, files: { "large.txt": "x".repeat(60_000) } },
      { run: "x", given: DIED, answer: null, log: [NO_ROOM], ...told[0] },
      { run: "x", given: at(1), answer: drawn },
      { run: "x", given: REVIVED, answer: null, files: { "large.txt": null } },
      { run: "x", given: at(5), answer: { "~": {} } },
      { run: "x", given: at(30), answer: { "~": {} }, ...told[1] },
    ];
    expect(await played(fills, lines({}, { database: added }), { room: 80_000 })).toEqual([]);
    expect(await played(fills, lines({ database: added }, {}), { room: 80_000 })).toEqual([{ line: 3, run: "x", why: "database/a: 30 rows in the book, 0 now" }]);
  });

  test("a book that says what cannot be is refused", async () => {
    const refuses = (lines: unknown[], why: string, given = {}) => expect(played(comesAndGoes(), lines, given)).rejects.toThrow(why);
    await refuses(comesWith(4, { database: { rows: { gone: [[8, 1, "Cap", 5]], new: [] } } }), "line 4: the book takes row 8 out of rows, where it is not");
    await refuses(comesWith(4, { database: { rows: { gone: [], new: [[1, 1, "Cap", 5]] } } }), "line 4: the book has row 1 of rows twice");
    await refuses(run({}, ...COMES), "line 3: the book has a table visits, for which `asks` has no question", { database: { file: MINE, asks: { rows: "select 1 as a" } } });
    await refuses(run({ laid: { "scans.sqlite3": { database: { schema: [], rows: { visits: [[1, 1]] } } } } }), "line 2: there are rows for visits, and no statement makes this table");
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
