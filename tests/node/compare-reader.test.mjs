// tools/compare-reader.mjs, with a made-up program in the place of the reader: that a difference is found and told, and that nothing which was read is told with it.
import assert from "node:assert/strict";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { crc32, deflateSync } from "node:zlib";
import { compared, differences, isGood, lines } from "../../tools/compare-reader.mjs";
import { pixelsOf } from "../../tools/pixels.mjs";

/** A PNG of these rows, each a kind of filter and the bytes after it. */
function png(width, kind, rows) {
  const part = (name, data) => {
    const inside = Buffer.concat([Buffer.from(name), data]), around = Buffer.alloc(8);
    around.writeUInt32BE(data.length);
    around.writeUInt32BE(crc32(inside), 4);
    return Buffer.concat([around.subarray(0, 4), inside, around.subarray(4)]);
  };
  const head = Buffer.from([0, 0, 0, width, 0, 0, 0, rows.length, 8, kind, 0, 0, 0]), packed = deflateSync(Buffer.from(rows.flat()));
  return Buffer.concat([Buffer.from("\x89PNG\r\n\x1a\n", "latin1"), part("IHDR", head), part("IDAT", packed.subarray(0, 5)), part("IDAT", packed.subarray(5)), part("IEND", Buffer.alloc(0))]);
}

test("a picture's pixels are read, whichever way each row is packed", () => {
  const plain = [[10, 20, 30, 250, 20, 30], [11, 22, 33, 5, 6, 7], [1, 2, 3, 200, 100, 50]].map((row) => [...row]);
  const wanted = plain.flatMap(([a, b, c, d, e, f]) => [a, b, c, 255, d, e, f, 255]), byte = (value) => value & 255;
  const packed = {
    0: (row) => row, 1: (row) => row.map((one, n) => byte(one - (row[n - 3] ?? 0))), 2: (row, above) => row.map((one, n) => byte(one - above[n])),
    3: (row, above) => row.map((one, n) => byte(one - (((row[n - 3] ?? 0) + above[n]) >> 1))),
    4: (row, above) => row.map((one, n) => {
      const [left, up, corner] = [row[n - 3] ?? 0, above[n], above[n - 3] ?? 0], guess = left + up - corner;
      return byte(one - [left, up, corner].sort((x, y) => Math.abs(guess - x) - Math.abs(guess - y))[0]); // of equals the first, as the standard has it
    }),
  };
  for (const how of [0, 1, 2, 3, 4]) {
    const found = pixelsOf(png(2, 2, plain.map((row, n) => [how, ...packed[how](row, plain[n - 1] ?? Array(6).fill(0))])));
    assert.deepEqual([found.width, found.height, [...found.data]], [2, 3, wanted], `way ${how}`);
  }
  assert.deepEqual([...pixelsOf(png(1, 6, [[0, 1, 2, 3, 4]])).data], [1, 2, 3, 4]);
  assert.throws(() => pixelsOf(png(1, 0, [[0, 1]])), /a kind of PNG that this does not read/);
});

const ANSWER = { readings: { hp: { value: 5, reason: "" }, name: { value: "Secretname", reason: "" }, mp: { value: null, reason: "covered" } }, areas: { hp_text: [1, 2, 3, 4] }, unread: [] };

test("what differs between two answers is named, and not what was read", () => {
  assert.deepEqual(differences(ANSWER, structuredClone(ANSWER)), []);
  assert.deepEqual(differences(ANSWER, { readings: { ...ANSWER.readings, name: { value: "Another", reason: "" } }, areas: {}, unread: ["a"] }), ["readings name", "areas hp_text", "unread"]);
});

test("a book is compared line by line, with its own panels, and only counts are told", (t) => {
  const folder = mkdtempSync(join(tmpdir(), "leafpeek-tools-")), asked = [];
  t.after(() => rmSync(folder, { recursive: true, force: true }));
  writeFileSync(join(folder, "Secretname.png"), png(1, 2, [[0, 1, 2, 3]]));
  const line = (what) => `${JSON.stringify(what)}\n`, shown = { picture: "Secretname.png", browser: true, letters: "windows", ...ANSWER };
  const book = Buffer.from(line({ book: "made up", panels: ["shop"] }) + line(shown) + line(shown) + line({ function: "one" }) + line({ function: "two" }) + line({ function: "engine_samples" }) + JSON.stringify({ function: "three" }));
  const program = {
    lookFor: (panels) => asked.push(panels),
    picture: ({ width, height }, { browser, letters }) => {
      asked.push([width, height, browser, letters]);
      return asked.length === 3 ? { ...ANSWER, readings: { ...ANSWER.readings, name: { value: "Secretname2", reason: "" } } } : ANSWER;
    },
    line: (bytes) => {
      const { function: name } = JSON.parse(bytes);
      return name === "two" ? { failed: "Secretname" } : { function: name, verdict: { one: "allowed", three: "different", engine_samples: "different" }[name] };
    },
  };
  const found = compared(program, book, folder), told = [...lines("made up", found)];
  assert.deepEqual(asked, [["shop"], [1, 1, true, "windows"], [1, 1, true, "windows"]]);
  assert.deepEqual(told, ["made up: 2 pictures, 4 values read, 3 cases of single functions", "  different, a line that it does not know: 1 (line 5)", "  different, readings name: 1 (line 3)", "  different, three, different: 1 (line 7)"]);
  assert.equal(isGood(found), false);
  assert.deepEqual([...lines("other", compared(program, Buffer.from(line({ book: "other" }) + line({ picture: "Secretname.png", screen: "log in" })), folder))], ["other: nothing to compare", "  different, a line that it does not know: 1 (line 2)"]);
  const nothing = compared(program, Buffer.from(line({ book: "empty" })), folder);
  assert.deepEqual([isGood(nothing), [...lines("empty", nothing)]], [false, ["empty: nothing to compare"]]);
});
