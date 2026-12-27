// The server, read as somebody who wants another player's account, a session after its end, or a log full of their own words (the
// plan's step 11). What the other files already try is not here: `Origin`, the code of a sign-in and the pages' addresses.
import { once } from "node:events";
import { readdirSync } from "node:fs";
import { request, type IncomingMessage } from "node:http";
import { connect } from "node:net";
import { afterAll, beforeAll, beforeEach, describe, expect, it } from "vitest";
import { serverDatabase, type Database } from "../database.ts";
import { newPlayer } from "../discord.ts";
import { nobodyGetsInByAnAddress } from "../email.ts";
import { Server } from "../server.ts";
import { cookieOf, type Visitor } from "../visitor.ts";

const REFUSED = /^\S+ a request that did not come from one of our pages was refused\n$/;

let database: Database;
let server: Server;
let visitor: Visitor;

beforeAll(async () => {
  database = await serverDatabase();
  server = await Server.start(database.address);
});
afterAll(async () => {
  await server?.[Symbol.asyncDispose]();
  await database?.[Symbol.asyncDispose]();
});
beforeEach(async () => {
  server.discord.player = newPlayer();
  visitor = server.visitor();
  await visitor.signIn(server.discord);
});

type Hostile = { method: string; path?: string; headers?: Record<string, string>; body?: string };
type Answer = { status: number; headers: IncomingMessage["headers"]; text: string };

/** Asks Next.js for what `fetch` would not send. */
async function send({ method, path = "/sign-in", headers = {}, body = "" }: Hostile): Promise<Answer> {
  const asked = request(server.address, { method, path, headers: { host: "play.example", ...headers }, agent: false });
  asked.end(body);
  const [answer] = await once(asked, "response") as [IncomingMessage];
  let text = "";
  for await (const piece of answer.setEncoding("utf8")) text += piece;
  return { status: answer.statusCode!, headers: answer.headers, text };
}

describe("a request that no page of ours makes is answered 404, and writes nothing into the log", () => {
  const action = '--b\r\nContent-Disposition: form-data; name="$ACTION_ID_MARKER"\r\n\r\nx\r\n--b--\r\n';
  const form = { "content-type": "multipart/form-data; boundary=b" };
  it.each<[string, Hostile]>([
    ["with a made-up Next-Action", { method: "POST", headers: { "next-action": `MARKER${"x".repeat(200)}` }, body: "[]" }],
    ["with a Next-Action that looks right", { method: "POST", headers: { "next-action": "a".repeat(42) }, body: "[]" }],
    ["with a Next-Action at a page that does not exist", { method: "POST", path: "/MARKER", headers: { "next-action": "MARKER" } }],
    ["with a Next-Action at a route", { method: "POST", path: "/sign-out", headers: { "next-action": "MARKER" } }],
    ["with an action in a form", { method: "POST", headers: form, body: action }],
    ["with an action in a form, at /", { method: "POST", path: "/", headers: form, body: action }],
    ["with a form of files in capitals", { method: "POST", headers: { "content-type": "Multipart/Form-Data; boundary=b" }, body: action }],
    ["with a broken form of files", { method: "POST", headers: { "content-type": "multipart/form-data" }, body: "MARKER" }],
    ["with a word of what the page shows that Next.js cannot read", { method: "GET", headers: { rsc: "1", "next-router-state-tree": "MARKER" } }],
    ["for a name that is no text", { method: "GET", path: "/plugins/%E0%A4%AMARKER" }],
    ["with a body of more than 100,000 bytes", { method: "POST", path: "/news?MARKER", body: "x".repeat(100_001) }],
    ["with a body of a length that it does not say", { method: "POST", path: "/news?MARKER", headers: { "transfer-encoding": "chunked" }, body: "x" }],
    ["TRACE at a route", { method: "TRACE", path: "/health" }],
    ["TRACE at a page", { method: "TRACE" }],
    ["for no path", { method: "GET", path: "*" }],
    ["for another host's address", { method: "GET", path: "http://MARKER.example/" }],
    ["for an address that is none", { method: "GET", path: "http://MARKER.example:99999/" }],
  ])("%s", async (_, hostile) => {
    const before = server.next.output.length;
    const answer = await send(hostile);
    expect(answer.status).toBe(404);
    expect(answer.headers.location).toBeUndefined();
    expect(answer.text).not.toContain("MARKER");
    await visitor.go("/sign-out", { method: "POST", origin: null }); // writes one line, after whatever the first request wrote
    const written = () => server.next.output.slice(before);
    await expect.poll(written).toContain("was refused");
    expect(written()).toMatch(REFUSED);
  });
});

it.each(["/", "/news", "/nowhere", "/_next/hmr"])("Next.js opens no WebSocket at %s, and does not keep the connection", async (path) => {
  const asked = request(server.address, { path, headers: { connection: "Upgrade", upgrade: "websocket", "sec-websocket-version": "13", "sec-websocket-key": "A".repeat(22) + "==" } });
  asked.end();
  const [error] = await once(asked, "error", { signal: AbortSignal.timeout(5000) }).catch((late) => [late]);
  asked.destroy();
  expect(error).toMatchObject({ code: "ECONNRESET" });
});

const ROUTES = ["/", "/agreement", "/agreement/decline", "/delete-account", "/feedback", "/feedback/mine", "/feedback/picture", "/feedback/picture/delete", "/health", "/licences", "/llms.txt", "/news", "/party", "/party/close", "/party/join", "/party/leave", "/party/make", "/privacy", "/robots.txt", "/sign-in", "/sign-in/end", "/sign-in/start", "/sign-out", "/sign-out/everywhere", "/terms"];

it.each(ROUTES)("a form at %s whose connection is cut off writes nothing of what it holds into the log", async (path) => {
  const before = server.next.output.length;
  const { hostname, port } = new URL(server.address);
  const cut = connect(Number(port), hostname);
  cut.resume();
  // The end of what it sends makes the server close the connection, so the server knows by then that the rest will not come.
  cut.end(`POST ${path} HTTP/1.1\r\nHost: play.example\r\nOrigin: https://play.example\r\nContent-Type: application/x-www-form-urlencoded\r\nContent-Length: 900\r\n\r\naccount=x`);
  await once(cut, "close", { signal: AbortSignal.timeout(5000) });
  await visitor.go("/sign-out", { method: "POST", origin: null }); // writes one line, after whatever the cut one wrote
  const written = () => server.next.output.slice(before);
  await expect.poll(written).toContain("was refused");
  // Next.js itself writes that it was cut off, since proxy.ts comes before each page.
  expect(written().replace(/^Error: aborted\n(\s+at .*\n)+  code: 'ECONNRESET'\n\}\n/, "")).toMatch(REFUSED);
});

it("the list of routes here is whole", () => {
  const files = readdirSync(new URL("../../app/", import.meta.url), { recursive: true, encoding: "utf8" });
  const routes = files.map((file) => file.replaceAll("\\", "/").match(/^(?:\(player\)\/)?(.*?)\/?(page\.tsx|route\.ts)$/)?.[1]).filter((route) => route !== undefined);
  expect(routes.map((route) => `/${route}`).sort()).toEqual(ROUTES);
});

it("no method of any route does anything for a request from another page", async () => {
  for (const path of ROUTES) {
    for (const method of ["GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "TRACE", "PROPFIND"]) {
      const answer = await send({ method, path, headers: { origin: "https://evil.example", cookie: cookieOf(visitor) } });
      expect(answer.headers["set-cookie"], `${method} ${path}`).toBeUndefined();
      expect(answer.headers["access-control-allow-origin"], `${method} ${path}`).toBeUndefined();
    }
  }
  expect((await visitor.go("/news", { method: "POST" })).status).toBe(204);
});

describe("a cookie that is none of ours is nobody's", () => {
  const encoded = (text: string) => `__Host-leafpeek=base64-${Buffer.from(text).toString("base64url")}`;
  /** The visitor's own, with another pass in it. */
  const withPass = (change: (parts: string[]) => string[]) => encoded(JSON.stringify({ ...visitor.session!, access_token: change(visitor.session!.access_token.split(".")).join(".") }));
  const claims = (text: string) => Buffer.from(JSON.stringify({ ...JSON.parse(Buffer.from(text, "base64url").toString()), sub: "00000000-0000-4000-8000-000000000000" })).toString("base64url");

  it.each<[string, () => string]>([
    ["with another signature", () => withPass(([head, body]) => [head!, body!, "A".repeat(43)])],
    ["with another account in the pass", () => withPass(([head, body, sign]) => [head!, claims(body!), sign!])],
    ["that says it needs none", () => withPass(([, body]) => [Buffer.from('{"alg":"none","typ":"JWT"}').toString("base64url"), body!, ""])],
    ["planted by a neighbouring host, behind the byte A0", () => cookieOf(visitor).replace(/^|(?<=; )/g, "\xA0")],
    ["in small letters", () => cookieOf(visitor).replaceAll("__Host-", "__host-")],
    ["with a session that is empty", () => encoded("{}")],
    ["that is empty", () => "__Host-leafpeek="],
    ["that is no JSON", () => encoded("MARKER")],
    ["that is no text", () => "__Host-leafpeek=%E0%A4%A"],
  ])("%s", async (_, make) => {
    const headers = { cookie: make() };
    expect(await server.visitor().go("/news", { method: "POST", headers })).toMatchObject({ status: 401, news: { account: null } });
    expect(await server.visitor().go("/", { headers })).toMatchObject({ status: 307, to: "/sign-in" });
  });
});

it("of two sign-ins begun in one browser only the later one ends well", async () => {
  const one = server.visitor();
  const older = await server.discord.agree(await one.start());
  const newer = await server.discord.agree(await one.start());
  const cookies = new Map(one.cookies);
  expect((await one.go(older)).to).toBe("/sign-in?problem=expired");
  const again = server.visitor();
  for (const [name, value] of cookies) again.cookies.set(name, value);
  expect((await again.go(newer)).to).toBe("/");
});

it("whoever puts the e-mail address back into what Discord is asked for gets into nobody else's account", () => nobodyGetsInByAnAddress(server.discord, server.visitor));

it("the output holds nothing of a player, nothing a stranger sent, and no stack of an error", () => {
  expect(server.leaks()).toEqual([]);
});
