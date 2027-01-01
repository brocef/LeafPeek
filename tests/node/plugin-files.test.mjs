// tools/plugin-files.mjs: the files by which a plugin runs shut in a page. What the browser makes of them is asked in tests/browser/plugin-ways-out.test.mjs.
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { test } from "node:test";
import { readFileSync, readdirSync } from "node:fs";
import { withoutHead } from "../../tools/made-of.mjs";
import { FRAME, TABLE_FILES, frameOf, framePolicy, oneByte, pluginFiles } from "../../tools/plugin-files.mjs";
import { TABLE_FILES as TAKEN } from "../../web/library/src/reader/plugins/tables.ts";
import { OWN, fileOf } from "../../web/library/src/reader/plugins/own.ts";

test("the frame's file holds one script, and names its checksum in its own policy and in the server's", () => {
  const file = String(pluginFiles()[FRAME]), [, script, ...more] = file.split(/<script>|<\/script>/);
  assert.deepEqual([more.length, file.match(/<script/g).length], [1, 1]);
  const own = /<meta http-equiv="Content-Security-Policy" content="([^"]*)">/.exec(file)[1];
  assert.equal(own, `default-src 'none'; script-src 'sha256-${createHash("sha256").update(script).digest("base64")}' blob:; worker-src blob:`);
  assert.equal(framePolicy(file), `${own}; frame-ancestors 'self'; sandbox allow-scripts`);
  assert.ok(file.indexOf("<meta http-equiv") < file.indexOf("<script"));
});

test("a script that would end its element is refused, and one with a word of the form in it is not", () => {
  for (const script of ["'</script>'", "'</SCRIPT '", "'<!-- '"]) assert.throws(() => frameOf("POLICY<script>SCRIPT</script>", script), /would end the element/);
  assert.ok(frameOf("POLICY<script>SCRIPT</script>", "$& POLICY").endsWith("<script>$& POLICY</script>"));
  assert.throws(() => framePolicy("<!doctype html>"), /holds no script/);
});

test("every table that the kit can ask for is among them", () => {
  assert.deepEqual([...new Set(Object.values(TAKEN).flat())].sort(), TABLE_FILES);
  for (const name of TABLE_FILES) JSON.parse(String(pluginFiles()[`table-${name}`]));
});

test("a page gets each table as it is, in letters of one byte", () => {
  let other = 0;
  for (const name of TABLE_FILES) {
    const given = String(pluginFiles()[`table-${name}`]), own = readFileSync(new URL(`../../leafpeek/tables/${name}`, import.meta.url), "utf8");
    assert.doesNotMatch(given, /[^\0-\xff]/, name);
    assert.deepEqual(JSON.parse(given), JSON.parse(own), name);
    other += /[^\0-\xff]/.test(own);
  }
  assert.ok(other > 0, "no table has such a letter any more, so this test shows nothing");
  assert.deepEqual(JSON.parse(oneByte('"\u2019 \u{1f341} \\\\ é"')), "\u2019 \u{1f341} \\ é"); // the last one has a single byte as it is
});

/** Built already, and not asked for by any page: the Debugger of the pages is still the one in the program. */
const NOT_YET = ["debugger"];

test("LeafPeek's own plugins that are built are the ones that the reader's worker asks for, each whole, with its manifest first", () => {
  const files = pluginFiles(), built = readdirSync(new URL("../../plugins/built/", import.meta.url)).filter((name) => name.endsWith(".js"));
  assert.deepEqual(Object.keys(files).filter((name) => name.startsWith("own-")).sort(), [...OWN, ...NOT_YET].map(fileOf).sort());
  assert.deepEqual(built.sort(), [...OWN, ...NOT_YET].map((name) => `${name}.js`).sort());
  for (const name of NOT_YET) assert.ok(!OWN.includes(name), `${name} is asked for now: take it out of NOT_YET`);
  for (const name of [...OWN, ...NOT_YET]) assert.ok(String(files[fileOf(name)]).startsWith(`/* leafpeek-plugin\nname: ${name}\n`), name);
});

test("a script without a head stops the build", () => {
  assert.equal(withoutHead("// a\r\n// b the rest of this file\r\ncode\r\n"), "code\n");
  assert.throws(() => withoutHead("code"), /does not say what it is made of/);
});
