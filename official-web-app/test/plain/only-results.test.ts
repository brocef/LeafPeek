// Who may have something saved in development mode, before a byte of it is read (app/only-ours.ts, shared/results.ts) and in the route. An ordinary server stands in Next.js's place, and hands each request to the route.
import { once } from "node:events";
import { createServer, request, type IncomingMessage, type Server } from "node:http";
import type { AddressInfo } from "node:net";
import { networkInterfaces } from "node:os";
import { Readable } from "node:stream";
import { afterAll, afterEach, beforeAll, beforeEach, expect, it, vi } from "vitest";
import { takeOnlyOurs } from "../../app/only-ours.ts";
import { GET, POST } from "../../app/reader/[...path]/route.reader.ts";
import * as keeper from "../../shared/keeper.ts";
import { MOST, RUN, shared } from "../../shared/results.ts";
import { GOOD } from "../settings.ts";

const SECRET = "the-secret-of-this-run", PATH = "/reader/0.1.0-development-0123456789ab/development-results";
const NAME = "0b9f3c52-1a55-4a53-9a55-2f6f9f5d7c11";
const SAVED = '{"answers": [{"type": "collected", "status": "saved"}]}';
let server: Server, port: number, address: string;
const asked = vi.spyOn(keeper, "collected");
beforeAll(async () => {
  takeOnlyOurs();
  server = createServer(async (its, answer) => {
    const { method, url } = its, headers = new Headers(Object.entries(its.headers) as [string, string][]);
    if (url === "/not-ours") return void answer.writeHead(404).end();
    const given = new Request(`http://${its.headers.host}${url}`, { method, headers, ...(method === "POST" && { body: Readable.toWeb(its) as ReadableStream, duplex: "half" }) });
    const said = await (method === "POST" ? POST : GET)(given).catch(() => new Response(null, { status: 500 }));
    answer.writeHead(said.status, Object.fromEntries(said.headers)).end(await said.text());
  }).listen(0);
  await once(server, "listening");
  port = (server.address() as AddressInfo).port;
  address = `http://localhost:${port}`;
});
afterAll(() => { server.close(); });
beforeEach(() => {
  asked.mockReset().mockResolvedValue(SAVED);
  for (const [name, value] of Object.entries({ ...GOOD, LEAFPEEK_ADDRESS: address, NODE_ENV: "test", LEAFPEEK_NAME_SIGN_IN: "", [RUN]: JSON.stringify({ secret: SECRET, keeper: "none", data: "" }) })) vi.stubEnv(name, value);
  vi.spyOn(process.stdout, "write").mockImplementation(() => true);
});
afterEach(() => { vi.unstubAllEnvs(); });

type Headers_ = Record<string, string | undefined>;
const without = (headers: Headers_) => Object.fromEntries(Object.entries(headers).filter(([, value]) => value !== undefined)) as Record<string, string>;
const reads = async (answer: IncomingMessage) => (await answer.setEncoding("utf8").toArray()).join("");
/** Sends the right request but for these headers. Without `body` only the head is sent, so an answer came before the body. */
function sends(method: string, changed: Headers_ = {}, { host = "localhost", path = PATH, body }: { host?: string; path?: string; body?: string } = {}) {
  const right: Headers_ = method === "GET" ? { "sec-fetch-site": "same-origin" } : { origin: address, "x-leafpeek-development": SECRET, "x-leafpeek-request": NAME, "content-length": "5" };
  const its = request({ host, port, path, method, agent: false, headers: without({ host: `localhost:${port}`, ...right, ...changed }) });
  if (body !== undefined) its.end(body);
  else its.flushHeaders();
  const answer = (once(its, "response") as Promise<[IncomingMessage]>).then(async ([got]) => ({ status: got.statusCode, text: await reads(got), headers: got.headers }));
  return { its, answer };
}
async function got(...call: Parameters<typeof sends>) {
  const { its, answer } = sends(...call);
  const { status, text } = await answer.catch(() => ({ status: 0, text: "" }));
  its.on("error", () => undefined).destroy();
  return [status, text];
}

it("the page gets the secret and has something saved", async () => {
  const { answer } = sends("GET", {}, { body: "" });
  const { status, text, headers } = await answer;
  expect([status, text, headers["cache-control"], headers["access-control-allow-origin"]]).toEqual([200, SECRET, "no-store", undefined]);
  expect(await got("POST", {}, { body: "bytes" })).toEqual([200, SAVED]);
  expect(new TextDecoder().decode(asked.mock.calls[0]![3])).toBe("bytes");
  expect(asked.mock.calls[0]![2]).toBe(NAME);
});

it("the route takes nothing that was not let in before", async () => {
  const its = (place: Record<string, string>) => POST(new Request(`${address}${PATH}`, { method: "POST", headers: { origin: address, "x-leafpeek-development": SECRET, "x-leafpeek-request": NAME, ...place }, body: "bytes" }));
  expect([(await its({})).status, (await its({ "x-leafpeek-place": "made up" })).status]).toEqual([404, 404]);
  expect(asked).not.toHaveBeenCalled();
});

const FOREIGN: [string, Headers_][] = [["another name that leads to this computer", { host: "rebound.example" }], ["through a proxy", { "x-forwarded-for": "10.0.0.1" }], ["through a tunnel", { via: "1.1 tunnel" }]];
it.each([
  ...FOREIGN.flatMap(([name, headers]) => ["GET", "POST"].map((method) => [`${method}, ${name}`, method, headers, 404, ""] as const)),
  ["GET, another port of this computer", "GET", { "sec-fetch-site": "same-site" }, 403, "another page asked"],
  ["GET, another site", "GET", { "sec-fetch-site": "cross-site" }, 403, "another page asked"],
  ["GET, not said from where", "GET", { "sec-fetch-site": undefined }, 403, "another page asked"],
  ["POST, another port of this computer", "POST", { origin: "http://localhost:1" }, 403, "another page asked"],
  ["POST, a plugin's frame", "POST", { origin: "null" }, 403, "another page asked"],
  ["POST, not said from where", "POST", { origin: undefined }, 403, "another page asked"],
  ["POST, the secret of an earlier run", "POST", { "x-leafpeek-development": "the-secret-of-that-run" }, 403, "the site was started again"],
  ["POST, a secret of other letters", "POST", { "x-leafpeek-development": "ö" }, 403, "the site was started again"],
  ["POST, no secret", "POST", { "x-leafpeek-development": undefined }, 403, "the site was started again"],
  ["POST, no name", "POST", { "x-leafpeek-request": undefined }, 403, "the request has no name"],
  ["POST, a name too long", "POST", { "x-leafpeek-request": "a".repeat(65) }, 403, "the request has no name"],
  ["POST, no length", "POST", { "content-length": undefined, "transfer-encoding": "chunked" }, 403, "the length is not said"],
  ["POST, one byte too many", "POST", { "content-length": String(MOST + 1) }, 403, "the picture is too large"],
  ["PUT", "PUT", { origin: "http://localhost:1", "content-length": "5" }, 403, "only GET and POST are for this address"],
] as [string, string, Headers_, number, string][])("refused before its body is sent: %s", async (_, method, headers, status, text) => {
  expect(await got(method, headers)).toEqual([status, text]);
  expect(asked).not.toHaveBeenCalled();
  expect(shared().places.size).toBe(0);
});

it("a request from another computer gets no answer", async (test) => {
  const outside = Object.values(networkInterfaces()).flat().find((one) => one && !one.internal && one.family === "IPv4")?.address;
  if (!outside) return test.skip("this computer has no address of its own in a network");
  for (const method of ["GET", "POST"]) expect(await got(method, {}, { host: outside, body: method === "GET" ? "" : "bytes" })).toEqual([0, ""]);
  expect(asked).not.toHaveBeenCalled();
});

it("one is saved and one waits, a third is refused, and after the waiting one has left the next is taken", async () => {
  const under: ((answer: string) => void)[] = [];
  let came = () => {};
  asked.mockImplementation(() => new Promise((settle) => { under.push(settle); came(); }));
  const until = (count: number) => new Promise<void>((settle) => { came = () => { if (under.length >= count) settle(); }; came(); });
  const one = sends("POST", {}, { body: "bytes" });
  await until(1); // else the second could come first
  const two = sends("POST", {}, { body: "bytes" });
  await until(2);
  expect(await got("POST")).toEqual([403, "another one is being saved, and one waits"]);
  const place = asked.mock.calls[1]![1], [, waiting] = [...shared().places.values()];
  expect(waiting).toBe(place);
  const left = new Promise<void>((settle) => { const { places } = shared(), its = places.delete.bind(places); places.delete = (id) => { const was = its(id); settle(); return was; }; });
  two.its.on("error", () => undefined).destroy();
  two.answer.catch(() => undefined);
  await left;
  Reflect.deleteProperty(shared().places, "delete");
  expect(place.gone).toBe(true);
  const three = sends("POST", {}, { body: "bytes" });
  await until(3);
  under.forEach((settle) => settle(SAVED));
  expect([(await one.answer).status, (await three.answer).status]).toEqual([200, 200]);
});

it("whoever writes the headers of ours into a request gets nothing by them", async () => {
  expect(await got("POST", { "x-leafpeek-place": "1", "x-leafpeek-development": undefined })).toEqual([403, "the site was started again"]);
  expect(await got("GET", { "x-leafpeek-refused": "MARKER" }, { body: "" })).toEqual([200, SECRET]);
});

it.each([["without development mode", { [RUN]: undefined }], ["in a build", { NODE_ENV: "production" }]])("%s there is no such address, and no long body is let in", async (_, settings) => {
  for (const [name, value] of Object.entries(settings)) vi.stubEnv(name, value);
  expect((await got("GET", {}, { body: "" }))[0]).toBe(404);
  expect((await got("POST", {}, { body: "bytes" }))[0]).toBe(404);
  expect(await got("POST", { "content-length": "100001" })).toEqual([404, ""]);
  expect(asked).not.toHaveBeenCalled();
});

it("no other address takes a long body", async () => {
  for (const path of ["/reader/v1/development-results/", "/reader/v1/x/development-results", "/reader/development-results", "/development-results"]) expect(await got("POST", { "content-length": "100001" }, { path }), path).toEqual([404, ""]);
});
