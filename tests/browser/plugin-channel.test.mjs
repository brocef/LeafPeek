// What goes between a plugin that runs shut in and the reader, in a real browser: plugins that do as they should, plugins that cannot start, and hostile ones that go around the kit, once behind the guard and once without it, since
// the reader checks again. tests/reader_page/plugin-channel.js plays them.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";
import { TREE } from "../../tools/program-parts.mjs";
import { folderFor, noBrowser, noLibrary, played } from "./page.mjs";
import { filesWith } from "./plugins.mjs";

const NO_TEXT = "it sent something that is no text", HANDED = "it handed something along with a message", EARLY = "it sent something before it was ready", MESSAGES = "it sent more than 200 messages in a second";
/** Why each ends, and how much was heard of it before. */
const ENDS = {
  "an object": [1, NO_TEXT], "an object with a getter": [1, NO_TEXT], "a list": [1, NO_TEXT], "a number": [1, NO_TEXT], "nothing": [1, NO_TEXT], "a text as an object": [0, NO_TEXT], "the guard's own words": [1, NO_TEXT],
  "bytes": [1, NO_TEXT], "bytes that can grow": [1, NO_TEXT], "a picture": [1, NO_TEXT], "a text with a channel": [1, HANDED], "an object with a channel": [1, HANDED], "a text of 1,000,001 letters": [1, "it sent a text of more than 1,000,000 letters"],
  "something before it is ready": [0, EARLY], "ready twice": [1, "it said twice that it is ready"], "something after it failed": [0, { why: "made up", log: [] }],
};

test("the reader hears a plugin's texts and nothing else, and ends one that sends more", { skip: noBrowser() || noLibrary() }, async (t) => {
  const files = { ...filesWith("plugin-channel.js"), "kill-counter.js": readFileSync(join(TREE, "examples", "plugins", "kill-counter.js")) };
  const said = await played(t, files, folderFor(t));

  assert.deepEqual([said.counter.type, said.counter.panel], ["draw", [{ type: "stat", label: "Kills", value: { number: 1 } }]]);
  assert.deepEqual([said.table.panel, said.uncaught], [[{ type: "notice", text: "known" }], { type: "log", line: "Error: nobody caught this" }]);
  assert.deepEqual(said.goodbye, [{ type: "log", line: "ends" }, { type: "bye" }]);

  const { "no JavaScript": wrong, "an import": imports, "an error": error, ...others } = said.failures;
  assert.deepEqual(Object.values(others).map(({ why }) => why.split("\n")[0]), ["TypeError: the plugin's file gives no function as its default", "TypeError: the plugin's file gives no function as its default",
    "TypeError: the plugin's function is async: it has to give LeafPeek its functions at once"]);
  assert.match(wrong.why, /^SyntaxError: /);
  assert.match(imports.why, /^TypeError: /);
  assert.deepEqual([error.why.split("\n")[0], error.log], ["Error: made up", ["a line"]]);
  assert.match(error.why, /made_up\.js:1:/); // the trace names the plugin's file

  assert.ok(said.lines >= 100 && said.lines <= 201, `${said.lines} lines`); // of 10,000 at its start and while it draws, or once more as many where a second passed between the two; and the plugin goes on
  assert.deepEqual(said.answers, [7, 7, "draw"]);

  const { "small texts without a pause": flood, "large texts": large, "a text of 500,000,000 letters": longest, "small texts without a pause, before it is ready": early, "an error": broke, ...guarded } = said.guarded;
  const expected = Object.fromEntries(Object.entries(ENDS).map(([name, [heard, how]]) => [name, { heard, how }]));
  assert.deepEqual(guarded, expected);
  assert.deepEqual([flood, early, broke], [{ heard: 200, how: MESSAGES }, { heard: 0, how: EARLY }, { heard: 1, how: "its worker broke" }]);
  assert.deepEqual(longest, { heard: 1, how: "it sent a text of more than 1,000,000 letters" });
  assert.deepEqual(large, { heard: 5, how: "it sent more than 4,000,000 letters in a second" }); // ready, and four texts of 900,000

  // Without a guard "the guard's own words" could be the plugin's, so the reader takes only those that a guard says
  const { "2,001 texts": many, ...unguarded } = said.unguarded;
  assert.deepEqual(unguarded, expected);
  assert.deepEqual(many, { heard: 2000, how: MESSAGES });

  assert.deepEqual([said.frames, said.left], [[5, 4, 0], []]);
});
