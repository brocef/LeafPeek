// What the image's build does to the reader's files (container/compress.mjs): it looks at their names, and compresses what gets smaller.
import { randomBytes } from "node:crypto";
import { mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { brotliDecompressSync } from "node:zlib";
import { afterEach, beforeEach, expect, it } from "vitest";
import { runFile } from "../program.ts";
import { makeVersion } from "../reader.ts";

let folder: string;
beforeEach(() => { folder = mkdtempSync(join(tmpdir(), "leafpeek-test-")); });
afterEach(() => rmSync(folder, { recursive: true, force: true }));

async function compress(): Promise<{ code: number | null; output: string }> {
  await using program = runFile("container/compress.mjs", {}, folder);
  return { code: await program.ended, output: program.output };
}

it("puts a compressed file beside each that becomes at least 5% smaller, and leaves the others alone", async () => {
  const noise = randomBytes(10_000);
  // Brotli needs a few bytes more for noise, and nearly none for the zeros behind it.
  const files = { "worker.js": "a word ".repeat(1000), "noise.data": noise, "nearly.data": Buffer.concat([noise, Buffer.alloc(400)]), "just.data": Buffer.concat([noise, Buffer.alloc(700)]), "empty.txt": "" };
  makeVersion(folder, "v1", files);
  expect(await compress()).toMatchObject({ code: 0 });
  expect(readdirSync(join(folder, "v1")).sort()).toEqual([...Object.keys(files), "just.data.br", "worker.js.br"].sort());
  for (const name of ["worker.js", "just.data"] as const) {
    expect(readFileSync(join(folder, "v1", name)).equals(Buffer.from(files[name]))).toBe(true);
    expect(brotliDecompressSync(readFileSync(join(folder, "v1", `${name}.br`))).equals(Buffer.from(files[name]))).toBe(true);
  }
});

it("has nothing to do without a version", async () => {
  expect(await compress()).toMatchObject({ code: 0 });
  expect(readdirSync(folder)).toEqual([]);
});

it.each<[string, () => void, string]>([
  ["two versions", () => { makeVersion(folder, "v1", { "worker.js": "x" }); makeVersion(folder, "v2", { "worker.js": "x" }); }, "v1, v2: there must be one version"],
  ["a version whose name would not be given out", () => makeVersion(folder, "_v1", { "worker.js": "x" }), "_v1: its name"],
  ["a file beside the version", () => makeVersion(folder, ".", { "worker.js": "x" }), "worker.js: it is no folder"],
  ["a file whose name would not be given out", () => makeVersion(folder, "v1", { "worker.js": "x", "a b.js": "x" }), "v1/a b.js: its name"],
  ["a file that is compressed already", () => makeVersion(folder, "v1", { "worker.js": "x", "a.js.br": "x" }), "v1/a.js.br: its name"],
  ["a folder in the version", () => { makeVersion(folder, "v1", { "worker.js": "x" }); mkdirSync(join(folder, "v1/sub")); }, "v1/sub: it is no file"],
  ["a version without its worker", () => makeVersion(folder, "v1", { "a.js": "x" }), "v1: it has no worker.js"],
])("ends the build with a sentence for %s", async (_, make, sentence) => {
  make();
  const { code, output } = await compress();
  expect(code).toBe(1);
  expect(output).toContain(sentence);
});
