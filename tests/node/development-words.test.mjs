// tools/development-words.mjs: the words that nothing given out may hold, and the command that looks for them.
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { KIND, SOURCES, WORDS } from "../../tools/development-words.mjs";
import { TREE } from "../../tools/program-parts.mjs";

const TOOL = join(TREE, "tools", "development-words.mjs");
const look = (...folders) => spawnSync(process.execPath, [TOOL, ...folders], { encoding: "utf8" });

function folderFor(t) {
  const folder = mkdtempSync(join(tmpdir(), "leafpeek-tools-"));
  t.after(() => rmSync(folder, { recursive: true, force: true }));
  return folder;
}

test("each word still stands whole in the source that it was taken from, outside of its comments and tests", () => {
  assert.ok(Object.keys(SOURCES).length >= 4);
  for (const [word, source] of Object.entries(SOURCES)) {
    const code = readFileSync(join(TREE, source), "utf8").split("#[cfg(test)]")[0].split("\n").filter((line) => !line.trimStart().startsWith("//")).map((line) => line.split(" // ")[0]);
    assert.ok(code.some((line) => line.includes(word)), `${source} no longer says ${JSON.stringify(word)}. Put its new words into tools/development-words.mjs`);
  }
});

test("the site and the tools call a reader for development by the same word", () => {
  assert.ok(readFileSync(join(TREE, "tools", "build-reader.mjs"), "utf8").includes("-${KIND}-"));
  assert.ok(readFileSync(join(TREE, "official-web-app", "shared", "reader-files.ts"), "utf8").includes(`/-${KIND}-[0-9a-f]{12}$/`));
});

test("the command finds each word in any file below its folders, and says where", (t) => {
  const folder = folderFor(t), clean = join(folder, "clean"), other = join(folder, "other", "deeper");
  for (const one of [clean, other]) mkdirSync(one, { recursive: true });
  writeFileSync(join(clean, "a.js"), "nothing of it");
  assert.deepEqual([look(clean).status, look(clean).stderr], [0, ""]);
  for (const word of WORDS) {
    writeFileSync(join(other, "b.wasm"), Buffer.concat([Buffer.from([0, 255]), Buffer.from(`x${word}y`)]));
    const { status, stderr } = look(clean, join(folder, "other"));
    assert.equal(status, 1, word);
    assert.ok(stderr.includes(`${join("deeper", "b.wasm")} holds ${JSON.stringify(word)}.`), stderr);
  }
});

test("a folder that is empty or not there, and no folder at all, are no proof that all is well", (t) => {
  const folder = folderFor(t);
  for (const folders of [[folder], [join(folder, "nowhere")], []]) assert.notEqual(look(...folders).status, 0, folders.join());
});
