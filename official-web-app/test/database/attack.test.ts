// The server, read as somebody who wants another player's account, a session after its end, or a log full of their own words (the
// plan's step 11). What the other files already try is not here: cookies, `Origin`, `state` and the pages' addresses.
import { once } from "node:events";
import { readdirSync } from "node:fs";
import { request, type IncomingMessage } from "node:http";
import { connect } from "node:net";
import pg from "pg";
import { afterAll, beforeAll, beforeEach, describe, expect, it } from "vitest";
import { serverDatabase, waiting, type Database } from "../database.ts";
import { newPlayer } from "../discord.ts";
import { Server } from "../server.ts";
import { cookieOf, markOn, type Visitor } from "../visitor.ts";

const SESSION = "__Host-leafpeek.session_token";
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

const ROUTES = ["/", "/api/auth/callback/discord", "/health", "/news", "/session/renew", "/sign-in", "/sign-in/start", "/sign-out", "/sign-out/everywhere"];

it.each(ROUTES)("a form at %s whose connection is cut off writes nothing into the log", async (path) => {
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
  expect(written()).toMatch(REFUSED);
});

it("the list of routes here is whole", () => {
  const files = readdirSync(new URL("../../app/", import.meta.url), { recursive: true, encoding: "utf8" });
  const routes = files.map((file) => file.replaceAll("\\", "/").match(/^(?:\(player\)\/)?(.*?)\/?(page\.tsx|route\.ts)$/)?.[1]).filter((route) => route !== undefined);
  expect(routes.map((route) => `/${route}`).sort()).toEqual(ROUTES);
});

it("no method of any route does anything for a request from another page", async () => {
  const session = () => database.ask("select * from sign_in_sessions where token = $1", [visitor.cookies.get(SESSION)!.split(".")[0]]);
  const [before, attempts] = [await session(), await database.ask("select id from sign_in_attempts order by id")];
  expect(before).toHaveLength(1);
  for (const path of ROUTES) {
    for (const method of ["GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "TRACE", "PROPFIND"]) {
      const answer = await send({ method, path, headers: { origin: "https://evil.example", cookie: cookieOf(visitor) } });
      expect(answer.headers["set-cookie"], `${method} ${path}`).toBeUndefined();
      expect(answer.headers["access-control-allow-origin"], `${method} ${path}`).toBeUndefined();
    }
  }
  expect(await session()).toEqual(before);
  expect(await database.ask("select id from sign_in_attempts order by id")).toEqual(attempts);
});

it("two accounts' cookies, each with the other's signature, are nobody's", async () => {
  server.discord.player = newPlayer();
  const other = server.visitor();
  await other.signIn(server.discord);
  const [[token, sign], [otherToken, otherSign]] = [visitor, other].map((who) => who.cookies.get(SESSION)!.split(".")) as [string[], string[]];
  for (const cookie of [`${token}.${otherSign}`, `${otherToken}.${sign}`]) {
    const mixed = server.visitor();
    mixed.cookies.set(SESSION, cookie);
    expect(await mixed.go("/")).toMatchObject({ status: 307, to: "/sign-in" });
    for (const path of ["/session/renew", "/news"]) expect((await mixed.go(path, { method: "POST" })).status, path).toBe(401);
  }
});

it("of two sign-ins begun in one browser only the later one ends well", async () => {
  const one = server.visitor();
  const [first, second] = [server.discord.agree(await one.start()), server.discord.agree(await one.start())];
  expect((await one.go(first)).to).toBe("/sign-in?problem=expired");
  const again = server.visitor();
  const [older, newer] = [server.discord.agree(await again.start()), server.discord.agree(await again.start())];
  expect((await again.go(newer)).to).toBe("/");
  expect((await again.go(older)).to).toBe("/sign-in?problem=expired");
  expect((await one.go(second)).to).toMatch(/^\/(sign-in\?problem=expired)?$/);
});

it("an account that is marked as being deleted while its player signs in lets nobody in", async () => {
  const other = server.visitor();
  const back = server.discord.agree(await other.start());
  const locker = new pg.Client({ connectionString: database.address });
  await locker.connect();
  try {
    await locker.query("begin; lock table sign_in_sessions in share mode"); // can be read; the new session waits, after the check of the account
    const answer = other.go(back);
    await expect.poll(() => waiting(database), { timeout: 3000 }).toBe(1);
    await database.ask("update accounts set deleting_since = now() where name = $1", [server.discord.player.global_name]);
    await locker.query("commit");
    expect((await answer).to).toBe("/"); // the check came before the mark
    expect(await other.go("/")).toMatchObject({ status: 307, to: "/sign-in" });
    expect((await other.go("/session/renew", { method: "POST" })).status).toBe(401);
  } finally {
    await locker.end();
  }
});

it("a sign-out while the same session is renewed ends it", async () => {
  await database.ask("update sign_in_sessions set expires_at = now() + interval '5 days'");
  const cookie = visitor.cookies.get(SESSION)!;
  const mark = markOn(await visitor.go("/"));
  await Promise.all([...Array(8)].map((_, turn) => (turn === 4 ? visitor.signOut("/sign-out", mark) : visitor.go("/session/renew", { method: "POST" }))));
  const copy = server.visitor();
  copy.cookies.set(SESSION, cookie);
  expect(await copy.go("/")).toMatchObject({ status: 307, to: "/sign-in" });
});

it("the output holds nothing of a player, nothing a stranger sent, and no stack of an error", () => {
  expect(server.leaks()).toEqual([]);
});
