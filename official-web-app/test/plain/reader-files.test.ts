// What is answered under /reader/ (shared/reader-files.ts), in development and in the browser tests. test/container/compose.test.ts asks the
// real proxy for the same, and compares.
import { createHash } from "node:crypto";
import { mkdirSync, mkdtempSync, readFileSync, rmSync, utimesSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { afterAll, beforeAll, describe, expect, it } from "vitest";
import { KIND } from "../../../tools/development-words.mjs";
import { pluginFiles } from "../../../tools/plugin-files.mjs";
import { FRAME, isForDevelopment, latestIn, policyOf, readerAnswer, rulesFor, versionsIn } from "../../shared/reader-files.ts";
import { makeVersion, NOT_THE_READERS, oneOfEach, REFUSED } from "../reader.ts";

let folder: string;
beforeAll(() => {
  folder = mkdtempSync(join(tmpdir(), "leafpeek-test-"));
  makeVersion(folder, "v1", { ...oneOfEach("v1"), "worker.js.br": "compressed", ".hidden": "x" });
  makeVersion(folder, "v2", oneOfEach("v2"));
  makeVersion(folder, "1.0.0-beta_2", { "worker.js": "x" });
  for (const name of [".hidden", "_v"]) makeVersion(folder, name, { "worker.js": "x" });
  mkdirSync(join(folder, "v1/sub"));
  writeFileSync(join(folder, "v1/sub/worker.js"), "x");
  writeFileSync(join(folder, "README.md"), "x");
});
afterAll(() => rmSync(folder, { recursive: true, force: true }));

const ask = (url: string, { method = "GET", host = "play.example", etag }: { method?: string; host?: string; etag?: string } = {}) =>
  readerAnswer(folder, { method, url, headers: { host, "if-none-match": etag } });
const GONE = { status: 404, headers: { "cache-control": "no-store" } };

describe("a file", () => {
  it.each(Object.keys(oneOfEach("v1")).filter((name) => !["worker.js", FRAME].includes(name)))("%s is kept for a year, with the policy of its own folder", (name) => {
    const answer = ask(`/reader/v1/${name}`)!;
    expect(answer).toMatchObject({ status: 200, headers: {
      "cache-control": "public, max-age=31536000, immutable",
      "x-content-type-options": "nosniff",
      "content-security-policy": "default-src 'none'; script-src play.example/reader/v1/ 'wasm-unsafe-eval'; connect-src play.example/reader/v1/",
    } });
    expect(readFileSync(answer.file!)).toEqual(readFileSync(join(folder, "v1", name)));
  });

  it("worker.js has the same, but the browser asks each time whether it is still right", () => {
    expect(ask("/reader/v1/worker.js")!.headers).toMatchObject({ "cache-control": "no-cache", "x-content-type-options": "nosniff",
      "content-type": "text/javascript; charset=utf-8", "content-security-policy": ask("/reader/v1/part.mjs")!.headers["content-security-policy"] });
    expect(ask("/reader/v1/my.worker.js")!.headers["cache-control"]).toContain("immutable");
  });

  it("plugin-frame.html has a policy of its own in the place of the other files', and the browser asks for it each time too", () => {
    const { headers } = ask(`/reader/v1/${FRAME}`)!;
    expect(headers).toMatchObject({ "cache-control": "no-cache", "content-type": "text/html; charset=utf-8", "x-content-type-options": "nosniff",
      "content-security-policy": "default-src 'none'; script-src 'unsafe-inline' blob: 'wasm-unsafe-eval'; worker-src blob:; frame-ancestors 'self'; sandbox allow-scripts" });
    expect(ask(`/reader/v1/${FRAME}?x`)!.headers).toEqual(headers);
  });

  it("plugin-frame.html, as LeafPeek builds it, holds the checksum of its one script, and before it: our header lets any script in the file run, so one that came first would", () => {
    const file = String(pluginFiles()[FRAME]), scripts = [...file.matchAll(/<script\b[^>]*>([^]*?)<\/script/gi)];
    expect(file.match(/<script/gi)).toHaveLength(1);
    const policy = `<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'sha256-${createHash("sha256").update(scripts[0]![1]!).digest("base64")}' blob: 'wasm-unsafe-eval'; worker-src blob:">`;
    expect(file).toContain(policy);
    expect(file.indexOf(policy)).toBeLessThan(scripts[0]!.index);
    expect(file.slice(0, scripts[0]!.index)).not.toMatch(/\son\w+\s*=/i); // an element's own script is one too
  });

  it("the Caddyfile has both policies in the same words, and no third; test/container/compose.test.ts asks Caddy itself", () => {
    const caddy = readFileSync(new URL("../../Caddyfile", import.meta.url), "utf8");
    const theirs = [...caddy.matchAll(/^\s*header (\S+) Content-Security-Policy "(.*)"$/gm)].map(([, which, policy]) => [which, policy]);
    expect(theirs).toEqual([["@frame", policyOf("{hostport}", "{re.version.1}", FRAME)], ["@loads", policyOf("{hostport}", "{re.version.1}")]]);
    expect(caddy.replace(/^\s*#.*$/gm, "").match(/Content-Security-Policy/g)).toHaveLength(2);
  });

  it("when the browser has it already, the answer is 304 with the same headers, and no file", () => {
    const { etag, ...headers } = ask("/reader/v1/worker.js")!.headers;
    expect(etag).toMatch(/^"[^"]+"$/);
    expect(ask("/reader/v1/worker.js", { etag })).toEqual({ status: 304, headers: { etag, ...headers } });
    utimesSync(join(folder, "v1/worker.js"), 1, 1); // as after it was written again
    expect(ask("/reader/v1/worker.js", { etag })).toMatchObject({ status: 200 });
  });

  it("the policy names the version and the host that were asked for, with its port", () => {
    expect(ask("/reader/1.0.0-beta_2/worker.js", { host: "localhost:3000" })!.headers["content-security-policy"])
      .toBe("default-src 'none'; script-src localhost:3000/reader/1.0.0-beta_2/ 'wasm-unsafe-eval'; connect-src localhost:3000/reader/1.0.0-beta_2/");
  });

  it("has its type, where the proxy knows one too", () => {
    const type = (name: string) => ask(`/reader/v1/${name}`)!.headers["content-type"];
    expect(type("code.wasm")).toBe("application/wasm"); // else a browser does not compile it while it loads
    expect(type("UP.JS")).toBe("text/javascript; charset=utf-8");
    expect(type("part.mjs")).toBe("text/javascript; charset=utf-8"); // else it is no module
    for (const name of ["python.data", "numpy-2.0-cp313.whl", "NOTICE", "a.constructor"]) expect(ask(`/reader/v1/${name}`)!.headers, name).not.toHaveProperty("content-type");
  });

  it("is given out whatever stands behind a question mark, and to HEAD too", () => {
    expect(ask("/reader/v1/worker.js?x=/..%2f.br")!.status).toBe(200);
    expect(ask("/reader/v1/worker.js", { method: "HEAD" })!.status).toBe(200);
  });
});

describe("a 404 that nobody keeps", () => {
  it.each(REFUSED)("%s", (url) => expect(ask(url)).toEqual(GONE));

  it.each(["POST", "PUT", "DELETE", "OPTIONS"])("%s, also for a file that is there", (method) => expect(ask("/reader/v1/worker.js", { method })).toEqual(GONE));

  it("everything, when there is no folder or it is empty", () => {
    for (const none of [undefined, "", join(folder, "nowhere")]) expect(readerAnswer(none, { url: "/reader/v1/worker.js", headers: {} }), String(none)).toEqual(GONE);
  });
});

describe("the rules of next.config.mjs", () => {
  const rules = () => rulesFor(folder, "https://play.example");
  const headers = (source: string) => Object.fromEntries(rules().find((rule) => rule.source === source)!.headers.map(({ key, value }) => [key, value]));

  it("are one for each file that is given out, by its name, with the headers of the answer above", () => {
    const names = Object.keys(oneOfEach("v1")).map((name) => `/reader/v1/${name}`);
    expect(rules().map(({ source }) => source).filter((source) => source.startsWith("/reader/v1/")).sort()).toEqual(names.sort());
    for (const source of ["/reader/v1/worker.js", `/reader/v1/${FRAME}`, "/reader/v1/code.wasm", "/reader/1.0.0-beta_2/worker.js"]) {
      const { etag: _, ...ours } = ask(source)!.headers;
      expect(headers(source), source).toEqual(ours);
    }
  });

  it("name a type also where nobody here knows one", () => {
    expect(headers("/reader/v1/numpy-2.0-cp313.whl")["content-type"]).toBe("application/octet-stream");
  });

  it("are none without files, and need the site's address with them", () => {
    expect(rulesFor(join(folder, "nowhere"), undefined)).toEqual([]);
    expect(() => rulesFor(folder, undefined)).toThrow("LEAFPEEK_ADDRESS");
  });
});

it.each(NOT_THE_READERS)("%s is left to Next.js", (url) => expect(ask(url)).toBeUndefined());

it("the versions of a folder are its folders with such a name", () => {
  expect(versionsIn(folder)).toEqual(["1.0.0-beta_2", "v1", "v2"]);
});

it("a reader for development is told by the word before the checksum, and is never taken for one for players", () => {
  const own = mkdtempSync(join(tmpdir(), "leafpeek-test-"));
  const [players, development] = ["0.5.0-0123456789ab", "0.5.0-development-0123456789ab"];
  try {
    makeVersion(own, development, { "worker.js": "x" });
    expect([latestIn(own), latestIn(own, true)]).toEqual([undefined, development]);
    makeVersion(own, players, { "worker.js": "x" });
    utimesSync(join(own, players), 10, 10);
    utimesSync(join(own, development), 20, 20); // made later
    expect([latestIn(own), latestIn(own, true)]).toEqual([players, development]);
    rmSync(join(own, development), { recursive: true });
    expect(latestIn(own, true)).toBeUndefined();
  } finally {
    rmSync(own, { recursive: true, force: true });
  }
  expect(isForDevelopment(`0.5.0-${KIND}-0123456789ab`)).toBe(true); // the tools' own word for it
  for (const [name, is] of [[development, true], ["0.5.0-dev-development-0123456789ab", true], [players, false], ["0.5.0-dev-0123456789ab", false], ["development", false], ["v1", false]] as const) expect(isForDevelopment(name), name).toBe(is);
});

it("the latest version is the one that was made last, whatever its name, and none where there is no folder", () => {
  const own = mkdtempSync(join(tmpdir(), "leafpeek-test-"));
  try {
    expect(latestIn(own)).toBeUndefined();
    expect(latestIn(join(own, "nowhere"))).toBeUndefined();
    for (const [name, second] of [["v1", 20], ["v2", 30], ["v3", 10], [".new", 40]] as const) {
      makeVersion(own, name, { "worker.js": "x" });
      utimesSync(join(own, name), second, second);
    }
    writeFileSync(join(own, "README.md"), "x");
    expect(latestIn(own)).toBe("v2");
  } finally {
    rmSync(own, { recursive: true, force: true });
  }
});
