// LeafPeek's own plugins answer what they did before they were written in TypeScript: every message of their answer books, by their sources as they are now and by the file that is built from them. Here are Party Quester and the
// Progression Tracker; the Debugger is in debugger-book.test.ts.
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { type PlayedBook, playBook, playBookInTurn, tableTexts } from "@leafpeek/plugin-kit/testing";
import { describe, expect, test } from "vitest";
import { textForChecksum } from "../../web/plugin-kit/src/book.js";
import { withoutOldRows } from "../../web/plugin-kit/src/old-rows.js";
import quester from "../party_quester/index.js";
import tracker from "../progression_tracker/index.js";
import { BOOK as TRACKERS, type Line, NOT_AWAY, bookOf, wholeRun } from "./trackers-book.js";

/** A line of the Tracker's book where it answers otherwise. */
interface Otherwise {
  line: number;
  run: string;
  reason: string;
  /** What of the book's line before is still shown: all of it, since a click on Start or Clear takes effect only at the next drawing, or that there is a notice or none. */
  shows?: "the drawing before" | "the notice before";
  /** The card's last words, where the click also ended the wait for the inventory: the row that asks for it is gone from the panel as well. */
  card?: string;
  files?: Record<string, unknown>;
}

interface Part { pieces?: { text?: string; button?: string }[]; [more: string]: unknown }
interface Drawing { panel: Part[]; overview: Part[]; data: unknown; [more: string]: unknown }
const isNotice = ({ pieces }: Part): boolean => pieces?.[0]?.text?.startsWith("could not save the session: ") ?? false;

/** What the Tracker answers there: made of the book's answer and the one before it. */
function otherwise({ shows, card }: Otherwise, book: Drawing, before: Drawing): Drawing {
  if (shows === "the drawing before") {
    if (card === undefined) return before;
    const last: Part = { ...before.overview.at(-1)!, pieces: [{ text: card }] };
    return { ...before, panel: before.panel.filter(({ pieces }) => !pieces?.some(({ button }) => button === "Finish")), overview: [...before.overview.slice(0, -1), last] };
  }
  const panel = book.panel.filter((row) => !isNotice(row)), at = before.panel.findIndex(isNotice);
  if (at >= 0) panel.splice(at, 0, before.panel[at]!);
  return { ...book, panel, overview: [...book.overview.slice(0, -1), before.overview.at(-1)!] }; // the card has one line for a notice and for what else it says
}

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

describe.each([
  ["its sources", (text: string) => playBookInTurn(tracker, text, { manifest: read("plugins/progression_tracker/plugin.yaml"), tables, sha256 })],
  ["the built file", (text: string) => playBookInTurn(new URL("../built/progression_tracker.js", import.meta.url), text, { tables, sha256 })],
])("the Progression Tracker's book, by %s", (_, playedBook) => {
  /**
   * The only answers and files that are not the book's. All have to do with a file whose answer comes later, but for three in which a session was in the list already. None says what the Tracker answers in full: that is made of the
   * book's own lines, so that only what the reason names may differ.
   */
  const TRACKER_OTHERWISE = JSON.parse(read("plugins/test/tracker-otherwise.json")) as Otherwise[];
  const AWAY = [...new Set(NOT_AWAY.lines.map(({ run }) => run))];
  const RUNS = [...new Set(TRACKER_OTHERWISE.map(({ run }) => run))];
  const played = (lines: readonly Line[]) => playedBook(bookOf(lines));
  const entryOf = (line: number): Otherwise => TRACKER_OTHERWISE.find((one) => one.line === line)!;
  /** The lines of a run, with what is otherwise in the place of the book's. */
  function mended(run: string, without?: number): Line[] {
    const from = TRACKERS.lines.findIndex((line) => line.run === run) + 2; // as the book's own lines are counted
    let before: Drawing | null = null;
    return wholeRun(run).map((line, at) => {
      const other = TRACKER_OTHERWISE.find((one) => one.line === from + at && one.line !== without);
      if (other) expect(other.run).toBe(run);
      const answer: unknown = other?.shows ? otherwise(other, withoutOldRows(line.answer) as Drawing, before!) : line.answer;
      if (answer !== null) before = withoutOldRows(answer) as Drawing;
      return { ...line, answer, ...(other?.files && { files: other.files }) };
    });
  }

  test("has 491 runs with 19,744 messages, and in the 479 without a long silence every answer is the book's, but for those that are named", async () => {
    expect([TRACKERS.head.runs, TRACKERS.head.messages]).toEqual([491, 19_744]);
    const { leftOut, ...found } = await played([...TRACKERS.lines.filter(({ run }) => !RUNS.includes(run) && !AWAY.includes(run)), ...RUNS.flatMap((run) => mended(run))]);
    expect(found).toEqual({ runs: 479, messages: 15_280, different: [] });
    // What the system said in Rust, where the kit has words of its own. Each tells what really happened: in the one run a folder lies in the place of current.json, and in the other in the place of both files
    const words = (run: string): string[] => [...new Set(leftOut.filter((one) => one.run === run).map(({ now }) => now))];
    expect([...new Set(leftOut.map(({ run }) => run))].sort()).toEqual(["a kept session that cannot be opened", "a session that cannot be saved"]);
    expect([words("a kept session that cannot be opened"), words("a session that cannot be saved")]).toEqual([["LeafPeek could not read the file"], ["LeafPeek could not write the file"]]);
  }, 60_000);

  test("the 12 others have a book of their own, and each of them is otherwise than in the old one", async () => {
    expect([NOT_AWAY.head.runs, NOT_AWAY.head.messages]).toEqual([12, 4464]);
    const { leftOut: _, ...found } = await played(NOT_AWAY.lines);
    expect(found).toEqual({ runs: 12, messages: 4464, different: [] });
    const { different } = await played(TRACKERS.lines.filter(({ run }) => AWAY.includes(run)));
    expect(different.map(({ run }) => run)).toEqual(TRACKERS.lines.map(({ run }) => run).filter((run, at, all) => AWAY.includes(run) && all.indexOf(run) === at));
  }, 60_000);

  test.each(TRACKER_OTHERWISE)("line $line is still otherwise than in the book: $reason", async ({ line, run }) => {
    const first = TRACKERS.lines.findIndex((one) => one.run === run) + 2, { different } = await played(mended(run, line));
    expect(different.map((one) => one.line - 2 + first)).toEqual([line]);
  });

  test("of an answer that is otherwise only the notice may differ, or all of it is the drawing before: another EXP there is noticed", async () => {
    // Without the entry's own difference the kit would stop at that first, so the book's line is looked at as it was mended
    for (const { line, run, shows } of TRACKER_OTHERWISE.filter((one) => one.shows)) {
      const first = TRACKERS.lines.findIndex((one) => one.run === run) + 2, lines = mended(run), at = line - first, { data, panel } = lines[at]!.answer as Drawing;
      const book = withoutOldRows(wholeRun(run)[at]!.answer) as Drawing;
      if (shows === "the notice before") expect([data, panel.filter((row) => !isNotice(row))]).toEqual([book.data, book.panel.filter((row) => !isNotice(row))]);
      const other = { ...lines[at]!, answer: { ...(lines[at]!.answer as Drawing), data: { ...(data as object), exp: 1 } } };
      const { different } = await played(lines.map((one, place) => (place === at ? other : one)));
      expect(different.map((one) => [one.line - 2 + first, one.why.startsWith("answer/data/exp: ")])).toEqual([[line, true]]);
    }
    expect(entryOf(1087).card).toBe("at least 1 item gained"); // the one whose words no line of the book has
  }, 60_000);

  test("they are in six of the seven runs that the spec names, for the seventh is the book's but for the system's words", () => {
    expect(RUNS).toEqual([
      "the kept session is the last line, which ends in two line ends", "the kept session is the last line, which ends in CR and LF twice", "the kept session is the last line, which ends in LF and CR",
      "another session in the same moment has numbers of its own", "evening 435", "a session that cannot be saved",
    ]);
  });
});
