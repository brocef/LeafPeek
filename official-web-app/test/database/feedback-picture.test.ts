// Sending the picture of a problem, and deleting it. The database is one that writes as much into its log as Supabase's does, and which knows accounts of its own.
import { randomUUID } from "node:crypto";
import { once } from "node:events";
import { request } from "node:http";
import { afterAll, beforeAll, beforeEach, describe, expect, it } from "vitest";
import { migrate } from "../../database/migrate.ts";
import { PICTURES } from "../../shared/feedback.ts";
import { newPlayer } from "../discord.ts";
import { emptyDatabase, type Database } from "../database.ts";
import { header, part, pngOf, SIGNATURE } from "../picture.ts";
import { startPostgres, type Postgres } from "../postgres.ts";
import { Server } from "../server.ts";
import { accountOn, cookieOf, type Visitor } from "../visitor.ts";

const FORM = { "content-type": "application/x-www-form-urlencoded" };
const PNG = pngOf(40, 30);
let postgres: Postgres;
let database: Database;
let server: Server;
let visitor: Visitor;
let account: string;

beforeAll(async () => {
  postgres = await startPostgres("talkative");
  database = await emptyDatabase(postgres.address("postgres"));
  await database.ask("create schema auth; create table auth.users (id uuid primary key)");
  await migrate(database.address);
  server = await Server.start(database.address);
}, 120_000);
afterAll(async () => {
  await server?.[Symbol.asyncDispose]();
  await database?.[Symbol.asyncDispose]();
  await postgres?.stop();
});

/** Signs in somebody new. */
async function signedIn(): Promise<[Visitor, string]> {
  server.discord.player = newPlayer();
  const one = server.visitor();
  await one.signIn(server.discord);
  const id = accountOn(await one.go("/"))!;
  await database.ask("insert into auth.users (id) values ($1)", [id]);
  return [one, id];
}
beforeEach(async () => {
  await database.ask("truncate players cascade");
  [visitor, account] = await signedIn();
});

/** A report as the page sends it. */
async function report(who = visitor, of = account, kind = "problem"): Promise<string> {
  const id = randomUUID();
  expect((await who.go("/feedback", { method: "POST", headers: FORM, body: String(new URLSearchParams({ account: of, id, kind, words: "MARKER words", details: "{}" })) })).status).toBe(204);
  return id;
}

type Sends = { png?: Buffer; id: string; of?: string | null; who?: Visitor; type?: string; origin?: string | null };
/** What the page sends, as bytes, which `Visitor` does not. */
async function send({ png = PNG, id, of = account, who = visitor, type = "image/png", origin = "https://play.example" }: Sends): Promise<{ status: number; text: string; cookies: string[] }> {
  const asked = request(`${server.address}/feedback/picture`, { method: "POST", agent: false, headers: { "content-type": type, "content-length": png.length, "leafpeek-report": id, ...(of !== null && { "leafpeek-account": of }), ...(origin !== null && { origin }), cookie: cookieOf(who) } });
  asked.on("error", () => undefined); // a refusal can come before all is sent
  const answered = once(asked, "response");
  asked.end(png);
  const [answer] = await answered;
  const text = await answer.setEncoding("utf8").toArray().then((parts: string[]) => parts.join(""), (error: unknown) => {
    if (answer.statusCode === 404) return ""; // too long: the server hangs up while the rest is still on its way, which can cut its answer's text off
    throw error;
  });
  return { status: answer.statusCode, text, cookies: answer.headers["set-cookie"] ?? [] };
}
const drop = (id: string, { who = visitor, of = account, origin }: { who?: Visitor; of?: string; origin?: string | null } = {}) =>
  who.go("/feedback/picture/delete", { method: "POST", headers: FORM, body: `account=${of}&id=${id}`, ...(origin !== undefined && { origin }) });
const kept = () => database.ask("select feedback as id, png, width, height, bytes from feedback_pictures order by created_at");
const ids = async () => (await kept()).map(({ id }) => id);

it("saves the picture of a problem, without what no picture needs, and says in the list that there is one", async () => {
  const id = await report();
  const more = Buffer.concat([PNG.subarray(0, 33), part("tEXt", Buffer.from("MARKER")), PNG.subarray(33)]);
  expect(await send({ id, png: more })).toEqual({ status: 204, text: "", cookies: [] });
  expect(await kept()).toEqual([{ id, png: PNG, width: 40, height: 30, bytes: PNG.length }]);
  const answer = await visitor.go("/feedback/mine", { method: "POST", headers: FORM, body: `account=${account}` });
  expect(JSON.parse(answer.html)).toMatchObject([{ id, picture: true, words: "MARKER words" }]);
});

it("takes one of nearly 2,600,000 bytes", async () => {
  const id = await report(), png = pngOf(1200, 720, Buffer.concat(Array.from({ length: 720 }, () => Buffer.concat([Buffer.alloc(1), Buffer.alloc(3600, 7)]))), 0);
  expect(png.length).toBeGreaterThan(2_590_000);
  expect((await send({ id, png })).status).toBe(204);
  expect(await kept()).toMatchObject([{ id, bytes: png.length }]);
});

it("a second one for the same report is answered as the first, and changes nothing", async () => {
  const id = await report();
  expect((await send({ id })).status).toBe(204);
  expect((await send({ id, png: pngOf(10, 10) })).status).toBe(204);
  expect(await kept()).toMatchObject([{ id, width: 40 }]);
});

it("an account's fourth is refused with its limit, and the report is there all the same", async () => {
  const all = [];
  for (let index = 0; index <= PICTURES.account; index += 1) all.push(await report());
  const answers = [];
  for (const id of all) answers.push(await send({ id }));
  expect(answers.map(({ status }) => status)).toEqual([204, 204, 204, 429]);
  expect(JSON.parse(answers.at(-1)!.text)).toEqual({ limit: "account" });
  expect(await database.ask("select count(*)::int as reports from feedback")).toEqual([{ reports: 4 }]);
  await database.ask("update feedback_pictures set bytes = $1", [PICTURES.site]);
  const [bob, his] = await signedIn();
  expect(JSON.parse((await send({ id: await report(bob, his), who: bob, of: his })).text)).toEqual({ limit: "site" });
});

it("one after the first was deleted is refused, and the report stays", async () => {
  const id = await report();
  await send({ id });
  await drop(id);
  expect((await send({ id })).status).toBe(409);
  expect([await kept(), await database.ask("select id, had_picture from feedback")]).toEqual([[], [{ id, had_picture: true }]]);
});

it("whether the report may have a picture is looked at before the picture is: bytes that are none get that answer", async () => {
  const [bob, his] = await signedIn(), png = Buffer.from("MARKER"), id = await report();
  for (const other of [await report(bob, his), randomUUID(), await report(visitor, account, "idea")]) expect((await send({ id: other, png })).status).toBe(409);
  expect((await send({ id, png })).status).toBe(422);
  await send({ id });
  expect((await send({ id, png })).status).toBe(204); // it has one
});

describe("no picture is saved", () => {
  it.each<[string, number, (id: string) => Partial<Sends> | Promise<Partial<Sends>>]>([
    ["for nobody signed in", 401, () => ({ who: server.visitor() })],
    ["from another origin", 403, () => ({ origin: "https://evil.example" })],
    ["from no origin", 403, () => ({ origin: null })],
    ["for another account than the cookie's", 409, () => ({ of: randomUUID() })],
    ["for no account", 409, () => ({ of: null })],
    ["for another account's report", 409, async () => { const [bob, his] = await signedIn(); return { id: await report(bob, his) }; }],
    ["for a report that there is not", 409, () => ({ id: randomUUID() })],
    ["for an idea", 409, async () => ({ id: await report(visitor, account, "idea") })],
    ["for a report from more than an hour ago", 409, async (id) => { await database.ask("update feedback set created_at = now() - interval '61 minutes' where id = $1", [id]); return {}; }],
    ["for a report that is dealt with", 409, async (id) => { await database.ask("update feedback set state = 'done' where id = $1", [id]); return {}; }],
    ["for an id that is none", 422, () => ({ id: "MARKER" })],
    ["of another type", 415, () => ({ type: "image/jpeg" })],
    ["in a form", 415, () => ({ type: "application/x-www-form-urlencoded" })],
    ["that is none", 422, () => ({ png: Buffer.from("MARKER") })],
    ["of nothing", 422, () => ({ png: Buffer.alloc(0) })],
    ["with see-through pixels", 422, () => ({ png: Buffer.concat([SIGNATURE, header(40, 30, [8, 6, 0, 0, 0]), PNG.subarray(33)]) })],
    ["with more than 10,000,000 pixels", 422, () => ({ png: pngOf(4000, 2501) })],
    ["with something behind its end", 422, () => ({ png: Buffer.concat([PNG, Buffer.from("MARKER")]) })],
    ["of 2,600,001 bytes", 404, () => ({ png: Buffer.concat([PNG, Buffer.alloc(PICTURES.bytes + 1 - PNG.length)]) })],
  ])("%s", async (_, status, change) => {
    const id = await report();
    expect((await send({ id, ...await change(id) })).status).toBe(status);
    expect(await kept()).toEqual([]);
  });

  it("at any other address, whose answer is the type's or the length's", async () => {
    const id = await report();
    for (const path of ["/feedback", "/feedback/mine", "/feedback/picture/delete", "/delete-account", "/sign-out"]) {
      const headers = { "content-type": "image/png", origin: "https://play.example", cookie: cookieOf(visitor), "leafpeek-report": id, "leafpeek-account": account };
      const answers = [PNG, Buffer.alloc(100_001)].map((body) => fetch(server.address + path, { method: "POST", headers, body: new Uint8Array(body), redirect: "manual" }).then(({ status }) => status));
      expect(await Promise.all(answers), path).toEqual([415, 404]);
    }
    expect(await kept()).toEqual([]);
  });

  it("by a GET", async () => {
    for (const path of ["/feedback/picture", "/feedback/picture/delete"]) expect((await visitor.go(path)).status).toBe(405);
  });
});

describe("a player deletes a picture", () => {
  it("of their own, and the report stays; once more is answered the same", async () => {
    const id = await report(), other = await report();
    for (const one of [id, other]) await send({ id: one });
    for (let time = 0; time < 2; time += 1) expect(await drop(id)).toMatchObject({ status: 204, html: "", cookies: [] });
    expect([await ids(), await database.ask("select count(*)::int as reports from feedback")]).toEqual([[other], [{ reports: 2 }]]);
  });

  it("and nobody else does", async () => {
    const id = await report();
    await send({ id });
    const [bob, his] = await signedIn();
    expect((await drop(id, { who: bob, of: his })).status).toBe(204); // it says nothing of whether there is one
    expect((await drop(id, { who: bob })).status).toBe(409);
    expect((await drop(id, { who: server.visitor() })).status).toBe(401);
    expect((await drop(id, { origin: "https://evil.example" })).status).toBe(403);
    expect((await drop("MARKER")).status).toBe(422);
    expect(await ids()).toEqual([id]);
  });
});

it("neither the server's log nor Postgres's holds an account, a report's id or a part of a picture", async () => {
  const told = () => server.next.output + postgres.program.output.split("\n").filter((line) => !/DETAIL: +Key \((id|account)\)=/.test(line)).join("\n");
  const id = await report();
  await send({ id, png: Buffer.concat([PNG, Buffer.from("MARKER")]) });
  await send({ id });
  await database.ask("alter table feedback_pictures rename to elsewhere");
  try {
    expect((await send({ id })).status).toBe(503);
    expect((await drop(id)).status).toBe(503);
  } finally {
    await database.ask("alter table elsewhere rename to feedback_pictures");
  }
  expect(server.next.output).toContain("feedback could not be saved or read"); // so it did write of it
  for (const secret of [id, account, "MARKER", PNG.toString("hex").slice(100, 140), PNG.toString("base64").slice(80, 120)]) expect(told().includes(secret), secret).toBe(false);
  expect(server.leaks()).toEqual([]);
});
