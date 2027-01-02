// The build of the official site, which holds the reader's files in public/reader/, beside the build without them. Its version is the same, so that the
// rules for these files announce nothing, and `next start` gives them out as shared/reader-files.ts does it for everybody else. `npm run test:full`
// runs this right after its build: it builds once more in the same place, and puts the first build back for the other tests.
import { cpSync, existsSync, mkdtempSync, readFileSync, rmSync } from "node:fs";
import { request, type IncomingMessage } from "node:http";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { buffer } from "node:stream/consumers";
import { fileURLToPath } from "node:url";
import { afterAll, beforeAll, describe, expect, it } from "vitest";
import { readerAnswer } from "../../shared/reader-files.ts";
import { versionOf } from "../../shared/version.ts";
import { runFile, runNext, type Program } from "../program.ts";
import { makeVersion, NOT_THE_READERS, oneOfEach, REFUSED } from "../reader.ts";
import { GOOD } from "../settings.ts";

const at = (path: string) => fileURLToPath(new URL(`../../${path}`, import.meta.url));
const [BUILD, PUBLIC, READER] = [at(".next"), at("public"), at("public/reader")];
const HOST = new URL(GOOD.LEAFPEEK_ADDRESS).host;
const look = () => ({ number: readFileSync(join(BUILD, "BUILD_ID"), "utf8"), version: versionOf(BUILD, READER) });

let home: string;
let first: ReturnType<typeof look>;
let next: Program | undefined;
let address: URL;
beforeAll(async () => {
  if (existsSync(PUBLIC)) throw new Error("public/ is there already. This test makes it, and takes it away.");
  home = mkdtempSync(join(tmpdir(), "leafpeek-test-"));
  rmSync(join(BUILD, "cache"), { recursive: true, force: true }); // as in the image, where nothing is left of a build before
  cpSync(BUILD, join(home, "first"), { recursive: true });
  for (const version of ["v1", "v2"]) makeVersion(READER, version, oneOfEach(version));
  first = look();
  await using build = runFile("scripts/build.mjs", { LEAFPEEK_ADDRESS: GOOD.LEAFPEEK_ADDRESS });
  expect(await build.ended, build.output).toBe(0);
  next = runNext({ ...GOOD, LEAFPEEK_DATABASE: "postgres://nobody@localhost:1/none" }); // nothing here asks the database, and it starts without one
  await next.line(/Next\.js has started/);
  address = new URL((await next.line(/http:\/\/127\.0\.0\.1:\d+/))[0]);
}, 180_000);
afterAll(async () => {
  await next?.stop();
  if (!home) return;
  rmSync(PUBLIC, { recursive: true, force: true });
  rmSync(BUILD, { recursive: true, force: true });
  cpSync(join(home, "first"), BUILD, { recursive: true });
  rmSync(home, { recursive: true, force: true });
}, 60_000);

/** Asks for this address exactly as it stands here; `fetch` would first make it a tidy one. */
async function ask(path: string, { method = "GET", ...headers }: { method?: string; [header: string]: string | undefined } = {}) {
  const { promise, resolve, reject } = Promise.withResolvers<IncomingMessage>();
  request({ host: address.hostname, port: address.port, path, method, headers: { host: HOST, ...headers } }, resolve).once("error", reject).end();
  const answer = await promise;
  return { status: answer.statusCode, headers: answer.headers, content: await buffer(answer) };
}

const isGone = (answer: Awaited<ReturnType<typeof ask>>) => answer.status === 404 && /\bno-store\b/.test(answer.headers["cache-control"] ?? "");

it("the second build has another random number and the same version", () => {
  const second = look();
  expect(second.number).not.toBe(first.number);
  expect(second.version).toBe(first.version);
});

describe("a file of the reader", () => {
  const names = Object.keys(oneOfEach("v1"));

  it.each(["v1", "v2"].flatMap((version) => names.map((name) => `/reader/${version}/${name}`)))("%s is given out as shared/reader-files.ts does it", async (path) => {
    const ours = readerAnswer(READER, { url: path, headers: { host: HOST } })!;
    for (const method of ["GET", "HEAD"]) {
      const { status, headers, content } = await ask(path, { method });
      const { etag: _, ...expected } = ours.headers;
      expect({ status, headers }, method).toMatchObject({ status: 200, headers: { "content-type": "application/octet-stream", ...expected } });
      expect(content, method).toEqual(method === "GET" ? readFileSync(ours.file!) : Buffer.alloc(0));
    }
  });

  it("the frame for plugins has one policy and not two", async () => {
    const { headers } = await ask("/reader/v1/plugin-frame.html");
    expect(headers["content-security-policy"]).toBe("default-src 'none'; script-src 'unsafe-inline' blob: 'wasm-unsafe-eval'; worker-src blob:; frame-ancestors 'self'; sandbox allow-scripts"); // Node puts a comma between two
  });

  it("worker.js, asked whether it is still right, comes with its policy and without its content", async () => {
    const { headers } = await ask("/reader/v1/worker.js");
    const again = await ask("/reader/v1/worker.js", { "if-none-match": headers.etag! });
    expect(again).toMatchObject({ status: 304, headers: { "cache-control": "no-cache", "content-security-policy": headers["content-security-policy"] } });
    expect(again.content).toHaveLength(0);
  });
});

describe("all else under /reader/", () => {
  /** The address as a browser would send it: without `.` and `..`, also where they are written as %2e. */
  const tidy = (path: string) => new URL(`http://localhost${path}`).pathname;
  const withDots = REFUSED.filter((path) => tidy(path) !== path.split("?")[0]);
  const encoded = REFUSED.filter((path) => /%2f|%5c/i.test(path));
  /** Next.js itself sends these on to the address without the slash that is too much. */
  const slashes = REFUSED.filter((path) => !withDots.includes(path) && !encoded.includes(path) && /\/\/|\/$/.test(path));
  const rest = REFUSED.filter((path) => ![withDots, encoded, slashes].some((some) => some.includes(path)));

  it("is a 404 that nobody keeps: what is not there, a folder, and an address with an encoded slash", async () => {
    expect([encoded, rest].every((some) => some.length > 5)).toBe(true);
    for (const path of [...encoded, ...rest]) expect(await ask(path), path).toSatisfy(isGone);
  });

  it("holds no address that takes what LeafPeek for development saves, whoever asks and with whatever", async () => {
    for (const method of ["GET", "HEAD", "POST", "PUT"]) {
      const { status } = await ask("/reader/v1/development-results", { method, origin: `http://${HOST}`, "sec-fetch-site": "same-origin" });
      expect(status, method).toBe(404);
    }
  });

  it("with a slash too much, is sent on to the address without it", async () => {
    expect(slashes).toContain("/reader/v1/");
    for (const path of slashes) {
      const { status, headers } = await ask(path);
      expect([status, headers.location], path).toEqual([308, path.replace(/\/+/g, "/").replace(/\/$/, "")]);
    }
    expect(await ask("/reader")).toSatisfy(isGone);
  });

  it("with `..`, is answered as the address that a browser makes of it, with the policy of that one", async () => {
    expect(withDots).toContain("/reader/v1/%2e%2e/v2/worker.js");
    for (const path of withDots) {
      const [got, meant] = [await ask(path), await ask(tidy(path))].map(({ status, headers }) =>
        [status, headers["cache-control"], headers["content-security-policy"]?.toString().replace(/'nonce-[^']*'/, "")]);
      expect(got, path).toEqual(meant);
    }
  });
});

it("what is not the reader's still gets the headers of the pages", async () => {
  for (const path of NOT_THE_READERS) expect((await ask(path)).headers, path).toMatchObject({ "referrer-policy": "same-origin", "content-security-policy": expect.stringContaining("'nonce-") });
});
