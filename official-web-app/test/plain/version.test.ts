// The app's version, out of made-up folders of a build. test/two-builds/version.test.ts compares two real builds.
import { mkdirSync, mkdtempSync, renameSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { ourVersion, versionOf } from "../../shared/version.ts";

let build: string;
const write = (path: string, text: string) => {
  mkdirSync(join(build, path, ".."), { recursive: true });
  writeFileSync(join(build, path), text);
};
const routes = (policy: string) => JSON.stringify({ version: 3, headers: [{ source: "/", headers: [{ key: "Content-Security-Policy", value: policy }] }], staticRoutes: [] });

beforeEach(() => {
  build = mkdtempSync(join(tmpdir(), "leafpeek-test-"));
  write("BUILD_ID", "random-one\n");
  write("static/random-one/_buildManifest.js", "of the build random-one");
  write("static/chunks/a.js", "a word on a player's page");
  write("static/chunks/deep/b.css", "a style");
  write("routes-manifest.json", routes("base-uri 'none'"));
  write("server/app/_not-found.html", "There is no such page");
});
afterEach(() => {
  rmSync(build, { recursive: true, force: true });
  vi.unstubAllEnvs();
});

it("is 12 characters, and the same each time", () => {
  expect(versionOf(build)).toMatch(/^[0-9a-f]{12}$/);
  expect(versionOf(build)).toBe(versionOf(build));
});

it.each<[string, () => void]>([
  ["another word on a player's page", () => write("static/chunks/a.js", "another word on a player's page")],
  ["a file with another name", () => renameSync(join(build, "static/chunks/a.js"), join(build, "static/chunks/c.js"))],
  ["one file more, also an empty one", () => write("static/media/mark.svg", "")],
  ["a word that went from one file to the next", () => { write("static/chunks/a.js", "a word on a player's"); write("static/chunks/deep/b.css", " pagea style"); }],
  ["another header of the pages", () => write("routes-manifest.json", routes("base-uri 'self'"))],
])("%s gives another", (_, change) => {
  const before = versionOf(build);
  change();
  expect(versionOf(build)).not.toBe(before);
});

it.each<[string, () => void]>([
  ["another random number of the build", () => {
    write("BUILD_ID", "random-two");
    renameSync(join(build, "static/random-one"), join(build, "static/random-two"));
    write("static/random-two/_buildManifest.js", "of the build random-two");
  }],
  ["another text that only the server draws", () => write("server/app/_not-found.html", "Another text")],
  ["what else Next.js notes about its routes", () => write("routes-manifest.json", routes("base-uri 'none'").replace('"version":3', '"version":4'))],
])("%s gives the same", (_, change) => {
  const before = versionOf(build);
  change();
  expect(versionOf(build)).toBe(before);
});

it("is what container/start.ts said, else `development`", () => {
  vi.stubEnv("LEAFPEEK_VERSION", undefined);
  expect(ourVersion()).toBe("development");
  vi.stubEnv("LEAFPEEK_VERSION", "0123456789ab");
  expect(ourVersion()).toBe("0123456789ab");
});
