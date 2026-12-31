// The app's version, out of made-up folders of a build and of the reader. test/two-builds/site.test.ts compares two real builds.
import { mkdirSync, mkdtempSync, renameSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import * as policy from "../../shared/policy.ts";
import * as readerFiles from "../../shared/reader-files.ts";
import { leafpeekVersion, ourVersion, versionOf } from "../../shared/version.ts";
import { makeVersion } from "../reader.ts";

vi.mock(import("../../shared/policy.ts"), { spy: true });
vi.mock(import("../../shared/reader-files.ts"), { spy: true });

let home: string;
let build: string;
let reader: string;
const write = (path: string, text: string) => {
  mkdirSync(join(build, path, ".."), { recursive: true });
  writeFileSync(join(build, path), text);
};
const version = () => versionOf(build, reader);
const routes = (policy: string) => JSON.stringify({ version: 3, headers: [{ source: "/", headers: [{ key: "Content-Security-Policy", value: policy }] }], staticRoutes: [] });

beforeEach(() => {
  home = mkdtempSync(join(tmpdir(), "leafpeek-test-"));
  [build, reader] = [join(home, ".next"), join(home, "reader")];
  makeVersion(reader, "v1", { "worker.js": "x" });
  write("BUILD_ID", "random-one\n");
  write("static/random-one/_buildManifest.js", "of the build random-one");
  write("static/chunks/a.js", "a word on a player's page");
  write("static/chunks/deep/b.css", "a style");
  write("routes-manifest.json", routes("base-uri 'none'"));
  write("server/app/_not-found.html", "There is no such page");
});
afterEach(() => {
  rmSync(home, { recursive: true, force: true });
  vi.mocked(policy.policyFor).mockReset();
  vi.mocked(readerFiles.policyOf).mockReset();
  vi.mocked(readerFiles.frameOf).mockReset();
  vi.unstubAllEnvs();
});

it("is 12 characters, and the same each time", () => {
  expect(version()).toMatch(/^[0-9a-f]{12}$/);
  expect(version()).toBe(version());
});

const OF_THE_READER = readerFiles.policyOf("host", "version");
it.each<[string, () => void]>([
  ["another word on a player's page", () => write("static/chunks/a.js", "another word on a player's page")],
  ["a file with another name", () => renameSync(join(build, "static/chunks/a.js"), join(build, "static/chunks/c.js"))],
  ["one file more, also an empty one", () => write("static/media/mark.svg", "")],
  ["a word that went from one file to the next", () => { write("static/chunks/a.js", "a word on a player's"); write("static/chunks/deep/b.css", " pagea style"); }],
  ["another header of the pages", () => write("routes-manifest.json", routes("base-uri 'self'"))],
  ["another policy of the pages", () => vi.mocked(policy.policyFor).mockImplementation((once) => `script-src 'nonce-${once}'`)],
  ["another version of the reader", () => renameSync(join(reader, "v1"), join(reader, "v2"))],
  ["no reader any more", () => rmSync(join(reader, "v1"), { recursive: true })],
  ["another policy of the reader", () => vi.mocked(readerFiles.policyOf).mockImplementation((host, version) => `default-src 'none'; script-src ${host}/reader/${version}/`)],
  ["another policy of a plugin's frame", () => vi.mocked(readerFiles.policyOf).mockImplementation((host, version, name) => (name === undefined ? OF_THE_READER : `${host} ${version} ${name}`))],
  ["another address of a plugin's frame", () => vi.mocked(readerFiles.frameOf).mockImplementation((host, version) => `${host}/${version}`)],
])("%s gives another", (_, change) => {
  const before = version();
  change();
  expect(version()).not.toBe(before);
});

it.each<[string, () => void]>([
  ["another random number of the build", () => {
    write("BUILD_ID", "random-two");
    renameSync(join(build, "static/random-one"), join(build, "static/random-two"));
    write("static/random-two/_buildManifest.js", "of the build random-two");
  }],
  ["another text that only the server draws", () => write("server/app/_not-found.html", "Another text")],
  ["another project at Supabase", () => vi.stubEnv("SUPABASE_URL", "https://another.supabase.co")],
  ["what lies beside the reader's versions", () => writeFileSync(join(reader, "README.md"), "Another text")],
  ["the rules for the reader's files, which only the official site's build has", () => write("routes-manifest.json", routes("base-uri 'none'").replace("}]}],", "}]},{\"source\":\"/reader/v1/worker.js\",\"headers\":[]}],"))],
  ["what else Next.js notes about its routes", () => write("routes-manifest.json", routes("base-uri 'none'").replace('"version":3', '"version":4'))],
])("%s gives the same", (_, change) => {
  const before = version();
  change();
  expect(version()).toBe(before);
});

it("is what container/start.ts said, else `development`", () => {
  vi.stubEnv("LEAFPEEK_VERSION", undefined);
  expect(ourVersion()).toBe("development");
  vi.stubEnv("LEAFPEEK_VERSION", "0123456789ab");
  expect(ourVersion()).toBe("0123456789ab");
});

it.each([
  ["0.1.0-a6256a30318b", "0.1.0"], ["0.2.0.dev1-0123456789ab", "0.2.0.dev1"], ["1.0-2-0123456789ab", "1.0-2"], ["0.5.0-development-0123456789ab", "0.5.0"], ["0.5.0-dev-development-0123456789ab", "0.5.0-dev"],
  ["", null], [undefined, null], ["v1", null], ["-a6256a30318b", null], ["0.1.0-a6256a3", null],
])("LeafPeek's version in the reader's %s is %s", (reader, version) => {
  vi.stubEnv("LEAFPEEK_READER_VERSION", reader);
  expect(leafpeekVersion()).toBe(version);
});
