// Party Quester answers what version 0.3 did: every message of its answer book, by the sources as they are now and by the file that is built from them.
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { type PlayedBook, playBook, tableTexts } from "@leafpeek/plugin-kit/testing";
import { describe, expect, test } from "vitest";
import { textForChecksum } from "../../web/plugin-kit/src/book.js";
import quester from "../party_quester/index.js";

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
