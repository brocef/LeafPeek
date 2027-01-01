// LeafPeek's own plugins answer what they did before they were written in TypeScript: every message of their answer books. Party Quester by its sources as they are now and by the file that is built from them, the Progression Tracker by its
// sources alone, as long as no player has it.
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { type PlayedBook, playBook, playBookInTurn, tableTexts } from "@leafpeek/plugin-kit/testing";
import { describe, expect, test } from "vitest";
import { textForChecksum } from "../../web/plugin-kit/src/book.js";
import quester from "../party_quester/index.js";
import tracker from "../progression_tracker/index.js";
import { BOOK as TRACKERS, type Line, bookOf, wholeRun } from "./trackers-book.js";

const read = (path: string): string => readFileSync(new URL(`../../${path}`, import.meta.url), "utf8");
const tables = tableTexts(["items"], (file) => read(`leafpeek/tables/${file}`));
const sha256 = (text: string): string => createHash("sha256").update(text).digest("hex");
const BOOK = read("rust/books/quester.jsonl").replaceAll("\r\n", "\n").split("\n");
const MESSAGES = 4473;

/**
 * The only answers that are not the book's, each with what Party Quester answers there. A page hands over a whole number that is written with .0. The book refuses it, and JavaScript cannot tell it from the same number
 * without: JSON.parse makes 60 of both. A page in JavaScript never writes one so.
 */
const OTHERWISE = JSON.parse(read("plugins/test/quester-otherwise.json")) as { line: number; run: string; reason: string; answer: Record<string, unknown> }[];

/** The book, only in memory, with these lines changed. Lines are counted from 1. */
const bookWith = (changes: Map<number, (line: string) => string>): string => BOOK.map((line, at) => changes.get(at + 1)?.(line) ?? line).join("\n");
/** A line with this answer in place of the book's, by its checksum: the lines after it stay changes of the answer that the book has before it. */
const answering = (answer: Record<string, unknown>) => (line: string): string => JSON.stringify({ ...JSON.parse(line), answer: { sha256: sha256(textForChecksum(answer)) } });
const named = (without?: number): Map<number, (line: string) => string> => new Map(OTHERWISE.filter(({ line }) => line !== without).map(({ line, answer }) => [line, answering(answer)]));

describe.each([
  ["its sources", (text: string): PlayedBook => playBook(quester, text, { manifest: read("plugins/party_quester/plugin.yaml"), tables, sha256 })],
  ["the built file", (text: string): PlayedBook => playBook(new URL("../built/party_quester.js", import.meta.url), text, { tables, sha256 })],
])("Party Quester's book, by %s", (_, played) => {
  test("every answer is the book's, but for the three that are named, and those are as they are named", () => {
    expect(played(bookWith(named()))).toEqual({ runs: 255, messages: MESSAGES, different: [] });
  }, 60_000);

  test("a page's number with a fraction is refused, as in the book: with .5 in the place of .0 every answer is the book's", () => {
    // The fourth, 2343, is an item that no quest asks for, so nothing shows whether it was taken
    const halves = [[1754, '"age":60.0', '"age":60.5'], [1763, '"ends_in":2.0', '"ends_in":2.5'], [2333, '"count":1.0', '"count":1.5'], [2343, '"item":1.0', '"item":1.5']] as const;
    const changes = new Map(halves.map(([at, whole, half]) => [at, (line: string): string => {
      expect(line).toContain(whole);
      return line.replaceAll(whole, half);
    }]));
    expect(played(bookWith(changes))).toEqual({ runs: 255, messages: MESSAGES, different: [] });
  }, 60_000);
});

test.each(OTHERWISE)("line $line is still another answer than the book's: $reason", ({ line, run }) => {
  expect(JSON.parse(BOOK[line - 1] ?? "")).toMatchObject({ run });
  const { different } = playBook(quester, bookWith(named(line)), { manifest: read("plugins/party_quester/plugin.yaml"), tables, sha256 });
  expect(different.map((one) => [one.line, one.run])).toEqual([[line, run]]);
}, 60_000);

test("no more than three are named", () => expect(OTHERWISE.map(({ line }) => line)).toEqual([1754, 1763, 2333]));

describe("the Progression Tracker's book", () => {
  /** The only answers and files that are not the book's, each with what the Tracker answers and writes there. All have to do with a file whose answer comes later, but for three in which a session was in the list already. */
  const TRACKER_OTHERWISE = JSON.parse(read("plugins/test/tracker-otherwise.json")) as { line: number; run: string; reason: string; answer?: Record<string, unknown>; files?: Record<string, unknown> }[];
  const RUNS = [...new Set(TRACKER_OTHERWISE.map(({ run }) => run))];
  const played = (lines: readonly Line[]) => playBookInTurn(tracker, bookOf(lines), { manifest: read("plugins/progression_tracker/plugin.waiting.yaml"), tables, sha256 });
  /** The lines of a run, with what is otherwise in the place of the book's. */
  function mended(run: string, without?: number): Line[] {
    const from = TRACKERS.lines.findIndex((line) => line.run === run) + 2; // as the book's own lines are counted
    return wholeRun(run).map((line, at) => {
      const other = TRACKER_OTHERWISE.find((one) => one.line === from + at && one.line !== without);
      if (!other) return line;
      expect(other.run).toBe(run);
      return { ...line, ...(other.answer && { answer: { sha256: sha256(textForChecksum(other.answer)) } }), ...(other.files && { files: other.files }) };
    });
  }

  test("has 491 runs with 19,744 messages, and every answer is the book's, but for those that are named", async () => {
    expect([TRACKERS.head.runs, TRACKERS.head.messages]).toEqual([491, 19_744]);
    const { leftOut, ...found } = await played([...TRACKERS.lines.filter(({ run }) => !RUNS.includes(run)), ...RUNS.flatMap((run) => mended(run))]);
    expect(found).toEqual({ runs: 491, messages: 19_744, different: [] });
    // What the system said in Rust, where the kit has words of its own. Each tells what really happened: in the one run a folder lies in the place of current.json, and in the other in the place of both files
    const words = (run: string): string[] => [...new Set(leftOut.filter((one) => one.run === run).map(({ now }) => now))];
    expect([...new Set(leftOut.map(({ run }) => run))].sort()).toEqual(["a kept session that cannot be opened", "a session that cannot be saved"]);
    expect([words("a kept session that cannot be opened"), words("a session that cannot be saved")]).toEqual([["LeafPeek could not read the file"], ["LeafPeek could not write the file"]]);
  }, 60_000);

  test.each(TRACKER_OTHERWISE)("line $line is still otherwise than in the book: $reason", async ({ line, run }) => {
    const first = TRACKERS.lines.findIndex((one) => one.run === run) + 2, { different } = await played(mended(run, line));
    expect(different.map((one) => one.line - 2 + first)).toEqual([line]);
  });

  test("they are in six of the seven runs that the spec names, for the seventh is the book's but for the system's words", () => {
    expect(RUNS).toEqual([
      "the kept session is the last line, which ends in two line ends", "the kept session is the last line, which ends in CR and LF twice", "the kept session is the last line, which ends in LF and CR",
      "another session in the same moment has numbers of its own", "evening 435", "a session that cannot be saved",
    ]);
  });
});
