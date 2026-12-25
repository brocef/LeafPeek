// Sending feedback, and reading one's own. The database is one that writes as much into its log as Supabase's does, and which knows accounts of its own.
import { randomUUID } from "node:crypto";
import { afterAll, beforeAll, beforeEach, describe, expect, it } from "vitest";
import { migrate } from "../../database/migrate.ts";
import { openPool } from "../../shared/database.ts";
import { LIMITS } from "../../shared/feedback.ts";
import { saveFeedback } from "../../shared/feedback-store.ts";
import { newPlayer } from "../discord.ts";
import { emptyDatabase, type Database } from "../database.ts";
import { startPostgres, type Postgres } from "../postgres.ts";
import { Server } from "../server.ts";
import { stepping } from "../stepping.ts";
import { accountOn, type Answer, type Visitor } from "../visitor.ts";

const FORM = { "content-type": "application/x-www-form-urlencoded" };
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
}, 60_000);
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

type Fields = Partial<Record<"account" | "id" | "kind" | "words" | "details" | "more", string>>;
const body = (fields: Fields) => String(new URLSearchParams({ account, id: randomUUID(), kind: "problem", words: "MARKER words", details: '{"site":"abc"}', ...fields }));
const send = (fields: Fields = {}, who = visitor, more: { origin?: string | null; headers?: Record<string, string> } = {}): Promise<Answer> =>
  who.go("/feedback", { method: "POST", headers: FORM, body: body(fields), ...more });
const mine = (who = visitor, of = account) => who.go("/feedback/mine", { method: "POST", headers: FORM, body: `account=${of}` });
const rows = () => database.ask("select * from feedback order by created_at");

it("saves a problem with its details, and an idea with the site's version alone", async () => {
  const details = { format: 1, site: "abc", stage: "reading", values: { level: { value: 5, age: null } } };
  expect(await send({ details: JSON.stringify({ ...details, notices: "MARKER", stranger: { a: 1 }, plugins: [{ name: "MARKER" }] }) })).toMatchObject({ status: 204, cookies: [] });
  expect(await send({ kind: "idea", details: JSON.stringify(details), words: " an idea\r\n" })).toMatchObject({ status: 204 });
  expect(await rows()).toMatchObject([{ account, kind: "problem", words: "MARKER words", details, state: "new" }, { account, kind: "idea", words: "an idea", details: { format: 1, site: "abc" } }]);
  expect((await rows())[1].details).toEqual({ format: 1, site: "abc" });
});

it("the longest words that are allowed are saved, with large details", async () => {
  const words = "\u{1F341}".repeat(LIMITS.words);
  const places = Object.fromEntries(Array.from({ length: 40 }, (_, index) => [`area_${index}`, [1000, 1000, 1000, 1000]]));
  expect(await send({ words, details: JSON.stringify({ areas: places }) })).toMatchObject({ status: 204 });
  expect(await rows()).toMatchObject([{ words, details: { areas: places } }]);
});

it("the same twice is saved once; another account's id is refused", async () => {
  const id = randomUUID();
  for (let time = 0; time < 2; time += 1) expect((await send({ id })).status).toBe(204);
  const [bob, his] = await signedIn();
  expect((await send({ id, account: his }, bob)).status).toBe(409);
  expect((await rows()).length).toBe(1);
});

it("says which limit is reached", async () => {
  for (let time = 0; time < LIMITS.accountADay; time += 1) expect((await send()).status).toBe(204);
  const answer = await send();
  expect([answer.status, JSON.parse(answer.html)]).toEqual([429, { limit: "account" }]);
  const [bob, his] = await signedIn();
  await database.ask("insert into feedback (id, account, kind, words, details) select gen_random_uuid(), $1, 'idea', 'x', '{}' from generate_series(1, $2::int)", [account, LIMITS.siteADay]);
  const his_ = await send({ account: his }, bob);
  expect([his_.status, JSON.parse(his_.html)]).toEqual([429, { limit: "site" }]);
});

it("a player's list holds their own alone, newest first, as it was typed", async () => {
  const words = "<script>\"'</script>\n\u{1F341}";
  await send({ words: "first" });
  await send({ words, kind: "idea" });
  const [bob, his] = await signedIn();
  await send({ account: his, words: "of somebody else" }, bob);
  const answer = await mine();
  expect(answer.status).toBe(200);
  expect(JSON.parse(answer.html)).toEqual([{ id: expect.any(String), picture: false, day: expect.stringMatching(/^\d{4}-/), kind: "idea", words, state: "new" }, { id: expect.any(String), picture: false, day: expect.any(String), kind: "problem", words: "first", state: "new" }]);
  expect(await mine(bob)).toMatchObject({ status: 409, html: "" });
});

describe("nothing is saved, and nothing told,", () => {
  it.each<[string, number, Fields]>([
    ["for another account than the cookie's", 409, { account: randomUUID() }], ["for no account", 409, { account: "" }], ["for a kind that is none", 422, { kind: "MARKER" }], ["for no words", 422, { words: " \n" }],
    ["for 2,001 letters", 422, { words: "x".repeat(2001) }], ["for a zero character", 422, { words: "MARKER\0" }], ["for an escape", 422, { words: "MARKER\u001b[2J" }], ["for an id that is none", 422, { id: "MARKER" }],
    ["for an id in capitals", 422, { id: randomUUID().toUpperCase().replace(/^./, "A") }], ["for details that are no JSON", 422, { details: "{MARKER" }], ["for no details", 422, { details: "" }], ["for a form of more than 60,000 bytes", 413, { more: "x".repeat(60_000) }],
    ["for a form of more than 100,000 bytes", 404, { more: "x".repeat(100_000) }],
  ])("%s", async (_, status, fields) => {
    const answer = await (status === 404 ? raw(fields) : send(fields).then(({ status }) => status));
    expect(answer).toBe(status);
    expect(await rows()).toEqual([]);
  });
  /** What Next.js never sees has not our headers, which `Visitor` looks for. */
  const raw = async (fields: Fields) => (await fetch(`${server.address}/feedback`, { method: "POST", headers: { ...FORM, origin: "https://play.example" }, body: body(fields) })).status;

  it("without a sign-in, or with one that has ended", async () => {
    const { session } = visitor;
    expect((await send({}, server.visitor())).status).toBe(401);
    expect((await mine(server.visitor())).status).toBe(401);
    await visitor.signOut();
    visitor.session = session;
    expect([(await send()).status, (await rows()).length]).toEqual([401, 0]);
  });

  it.each(["https://evil.example", "null", null])("to a page of %s", async (origin) => {
    expect(await send({}, visitor, { origin })).toMatchObject({ status: 403, cookies: [] });
    expect(await visitor.go("/feedback/mine", { method: "POST", origin, headers: FORM, body: `account=${account}` })).toMatchObject({ status: 403, html: "" });
    expect(await rows()).toEqual([]);
  });

  it("for another type than a form's, or a GET", async () => {
    expect((await send({}, visitor, { headers: { "content-type": "application/json" } })).status).toBe(415);
    for (const path of ["/feedback", "/feedback/mine"]) expect((await visitor.go(path)).status).toBe(405);
    expect(await rows()).toEqual([]);
  });

  it("for an account that is deleted at that moment: its page hears that nobody is signed in", async () => {
    await database.ask("delete from auth.users where id = $1", [account]);
    expect((await send()).status).toBe(401);
    expect(await database.ask("select from players")).toEqual([]);
  });
});

it("answers 503 within 3 seconds while somebody else holds the lock, and saves nothing", async () => {
  const pool = openPool(database.address, 5000);
  const holder = await pool.connect();
  try {
    await holder.query("begin");
    await holder.query("select pg_advisory_xact_lock(5323276)");
    const began = performance.now();
    expect((await send()).status).toBe(503);
    expect(performance.now() - began).toBeLessThan(3000);
  } finally {
    await holder.query("rollback");
    holder.release();
    await pool.end();
  }
  expect(await rows()).toEqual([]);
  expect((await send()).status).toBe(204);
});

it("neither the server's log nor Postgres's holds what was sent, or whose it is", async () => {
  // The other refusal: the account goes when its player is known already, between two questions.
  const pool = openPool(database.address, 5000);
  const gone = () => database.ask("delete from auth.users where id = $1", [account]);
  await send();
  const slow = stepping(pool, (question) => (question.startsWith("insert into feedback") ? gone() : undefined));
  expect(await saveFeedback(slow, { id: randomUUID(), account, kind: "idea", words: "MARKER", details: { format: 1 } })).toBe("gone");
  await pool.end();
  for (const pointer of [/players_id_fkey/, /feedback_account_fkey/]) await postgres.program.line(pointer); // so it did write of both
  expect(server.leaks()).toEqual([]);
  expect(postgres.program.output).not.toContain("MARKER");
  // One exception: the number of an account that was just deleted stands in Postgres's own words about it.
  const told = postgres.program.output.split("\n").filter((line) => !/DETAIL: +Key \((id|account)\)=\([0-9a-f-]{36}\) is not present in table "(users|players)"/.test(line)).join("\n");
  expect(server.leaks(told)).toEqual([]);
});

it("while the database is away both answer 503", async () => { // the last one, since it does not come back
  await postgres.stop();
  expect([(await send()).status, (await mine()).status]).toEqual([503, 503]);
  expect(server.leaks()).toEqual([]);
});
