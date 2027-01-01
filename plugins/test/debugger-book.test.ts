// The Debugger answers what its Rust version did: every message of its two answer books, by the sources as they are now and by the file that is built from them.
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { gunzipSync } from "node:zlib";
import { type PlayedBook, playBook, tableTexts } from "@leafpeek/plugin-kit/testing";
import { describe, expect, test } from "vitest";
import { changed } from "../../web/plugin-kit/src/book.js";
import { PANELS_OF_READERS, PANELS_OF_VALUES } from "../../web/plugin-kit/src/panels.js";
import theDebugger from "../debugger/index.js";
import { inOldForms } from "./old-forms.js";

const read = (path: string): Buffer => readFileSync(new URL(`../../${path}`, import.meta.url));
const tables = tableTexts(["items"], (file) => read(`leafpeek/tables/${file}`).toString("utf8"));
const sha256 = (text: string): string => createHash("sha256").update(text).digest("hex");

interface Line {
  run: string;
  given: { type?: string; values?: object; unread?: { reader: string }[] };
  answer: { sha256?: string } | null;
}

/** Whether a message names a value or a reader that LeafPeek does not have. */
const isStrange = ({ values = {}, unread = [] }: Line["given"]): boolean => Object.keys(values).some((name) => !Object.hasOwn(PANELS_OF_VALUES, name)) || unread.some(({ reader }) => !Object.hasOwn(PANELS_OF_READERS, reader));

/**
 * The book without the runs in which a message is strange, and how many runs and messages those are. The file says what it reads, and then neither LeafPeek nor the kit hands over what they do not know. Each line stands for itself
 * here, since it can be a change of one that is left out.
 */
function withoutStrange(book: string): { text: string; runs: number; messages: number } {
  const [head = "", ...lines] = book.split("\n").filter((line) => line !== "");
  let [given, answer]: unknown[] = [null, null];
  const strange = new Set<string>();
  const whole = lines.map((text) => {
    const line = JSON.parse(text) as Line;
    const message = changed(given, line.given) as Line["given"];
    if (message.type === "state" || message.type === "now") given = message;
    if (isStrange(message)) strange.add(line.run);
    if (line.answer !== null && line.answer.sha256 === undefined) line.answer = (answer = changed(answer, line.answer)) as Line["answer"];
    return { ...line, given: message };
  });
  const kept = whole.filter(({ run }) => !strange.has(run));
  const { book: name, format } = JSON.parse(head) as { book: string; format: number };
  return { text: [JSON.stringify({ book: name, format, runs: new Set(kept.map(({ run }) => run)).size, messages: kept.length }), ...kept.map((line) => JSON.stringify(line))].join("\n"), runs: strange.size, messages: whole.length - kept.length };
}

const BOOKS = [
  { name: "the first book", text: read("rust/books/debugger.jsonl").toString("utf8").replaceAll("\r\n", "\n"), turned: inOldForms, runs: 387, messages: 1676, strange: { runs: 35, messages: 542 } },
  { name: "the book of pictures between two looks", text: gunzipSync(read("rust/books/debugger-pictures.jsonl.gz")).toString("utf8"), turned: undefined, runs: 422, messages: 3259, strange: { runs: 35, messages: 1049 } },
];

describe.each(BOOKS)("$name", ({ text, turned, runs, messages, strange }) => {
  const played = (plugin: typeof theDebugger | URL, book: string): PlayedBook => playBook(plugin, book, { sha256, tables, turned });

  test("every answer of the sources is the book's", () => {
    expect(played(theDebugger, text)).toEqual({ runs, messages, different: [] });
  }, 60_000);

  test("every answer of the built file is the book's, but for the runs that name what LeafPeek does not have", () => {
    const { text: kept, ...left } = withoutStrange(text);
    expect(left).toEqual(strange);
    expect(played(new URL("../built/debugger.js", import.meta.url), kept)).toEqual({ runs: runs - left.runs, messages: messages - left.messages, different: [] });
  }, 60_000);
});
