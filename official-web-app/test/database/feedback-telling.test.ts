// Whoever runs the app is told that something new was reported: when, how often, and with nothing of a player.
import type pg from "pg";
import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, it, vi } from "vitest";
import { openPool } from "../../shared/database.ts";
import { failedAt, takeNews, tellNow, tellOfNews, toldNews } from "../../shared/feedback-telling.ts";
import { serverDatabase, type Database } from "../database.ts";
import { answers, reported, Webhook } from "../webhook.ts";

let database: Database;
let pool: pg.Pool;
let webhook: Webhook;
let output: string;
beforeAll(async () => {
  database = await serverDatabase();
  pool = openPool(database.address, 5000);
});
afterAll(async () => {
  await pool?.end();
  await database?.[Symbol.asyncDispose]();
});
beforeEach(async () => {
  await database.ask("truncate players cascade");
  await database.ask("update feedback_telling set tried_at = null, up_to = '-infinity'");
  webhook = await new Webhook().open();
  output = "";
  vi.spyOn(process.stdout, "write").mockImplementation((text) => { output += text; return true; });
});
afterEach(async () => {
  vi.restoreAllMocks();
  await webhook[Symbol.asyncDispose]();
});

const sent = (...what: [kind: "problem" | "idea", age?: string, state?: string]) => reported(database, ...what);
/** Lets time pass for all that is written down: as if everything had been this much earlier. */
async function later(time: string): Promise<void> {
  await database.ask("update feedback set created_at = created_at - $1::interval", [time]);
  await database.ask("update feedback_telling set tried_at = tried_at - $1::interval, up_to = up_to - $1::interval", [time]);
}
const row = async () => (await database.ask("select tried_at::text, up_to::text from feedback_telling"))[0];
const NEVER = { tried_at: null, up_to: "-infinity" };
const tell = (limit?: number) => tellNow(pool, webhook.address, true, limit);
const SAYS = (numbers: string) => `LeafPeek: something new has come in: ${numbers}. To read it: \`npm run site -- feedback\``;

it("one problem and two ideas make one message, with these numbers and nobody called by it; a second look sends none", async () => {
  for (const kind of ["problem", "idea", "idea"] as const) await sent(kind);
  await tell();
  await tell();
  expect(webhook.asked).toEqual([{ method: "POST", url: `${new URL(webhook.address).pathname}?wait=true`, type: "application/json", body: { content: SAYS("1 problem, 2 ideas"), allowed_mentions: { parse: [] } } }]);
  expect(output).toBe("");
});

it.each<[string, () => Promise<void>]>([
  ["nothing was sent", async () => undefined],
  ["it came less than a minute ago", () => sent("problem", "58 seconds")],
  ["it is not new any more", async () => { for (const state of ["planned", "done", "declined"]) await sent("problem", "2 minutes", state); }],
])("no message, and no change, when %s", async (_, prepare) => {
  await prepare();
  await tell();
  expect([webhook.asked, await row(), output]).toEqual([[], NEVER, ""]);
});

it("what was too young for one message is in the next, and what was told is in none", async () => {
  await sent("problem");
  await sent("idea", "50 seconds");
  await tell();
  await later("41 minutes");
  await tell();
  await later("41 minutes");
  await tell();
  expect(webhook.said).toEqual([SAYS("1 problem"), SAYS("1 idea")]);
});

it("something new 39 minutes after the last message waits, and after 41 minutes it is told", async () => {
  await sent("problem");
  await tell();
  await later("39 minutes");
  await sent("idea");
  await tell();
  expect(webhook.said).toEqual([SAYS("1 problem")]);
  await later("2 minutes");
  await tell();
  expect(webhook.said).toEqual([SAYS("1 problem"), SAYS("1 idea")]);
});

it("eight at once send one message", async () => {
  await sent("problem");
  const pools = Array.from({ length: 8 }, () => openPool(database.address, 5000));
  try {
    await Promise.all(pools.map((one) => one.query("select 1"))); // so that all are connected and ask at the same time
    await Promise.all(pools.map((one) => tellNow(one, webhook.address, true)));
  } finally {
    await Promise.all(pools.map((one) => one.end()));
  }
  expect(webhook.said).toEqual([SAYS("1 problem")]);
  expect(output).toBe("");
});

it("the second of two waits for the first, and then finds nothing to tell", async () => {
  await sent("problem");
  const first = await pool.connect();
  try {
    await first.query("begin");
    expect(await takeNews(first)).toMatchObject({ news: { problem: 1 } });
    const second = takeNews(pool);
    await vi.waitUntil(async () => (await database.ask("select 1 from pg_stat_activity where datname = current_database() and wait_event_type = 'Lock'")).length === 1, 10_000);
    await first.query("commit");
    expect(await second).toBeUndefined();
  } finally {
    first.release();
  }
});

describe("when Discord does not take it", () => {
  const failures: [string, () => void, RegExp][] = [
    ["answers 404", () => { webhook.answer = answers(404); }, /code=HTTP_404$/],
    ["answers 429", () => { webhook.answer = answers(429, { "retry-after": "1" }); }, /code=HTTP_429$/],
    ["answers 500", () => { webhook.answer = answers(500); }, /code=HTTP_500$/],
    ["leads elsewhere", () => { webhook.answer = answers(302, { location: "/MARKER" }); }, /error=\w+$/],
    ["breaks off", () => { webhook.answer = (response) => void response.destroy(); }, /code=UND_ERR_SOCKET$/],
    ["never answers", () => { webhook.answer = () => undefined; }, /error=TimeoutError code=unknown$/],
  ];

  it.each(failures)("and %s, one line says so, and the news waits for 6 hours", async (_, prepare, ending) => {
    prepare();
    await sent("problem");
    await tell(200);
    expect(webhook.asked).toHaveLength(1);
    expect(output.trimEnd().split("\n")).toEqual([expect.stringMatching(/^\S+Z it is not confirmed that anybody was told of what is new error=/)]);
    expect(output.trimEnd()).toMatch(ending);
    expect(await failedAt(pool)).toBeInstanceOf(Date);
    webhook.answer = answers(200);
    await later("5 hours");
    await tell();
    expect(webhook.asked).toHaveLength(1);
    await later("2 hours");
    await tell();
    expect(webhook.said).toEqual([SAYS("1 problem"), SAYS("1 problem")]);
    expect(await failedAt(pool)).toBeUndefined();
    expect(output + JSON.stringify(webhook.asked.map(({ body }) => body))).not.toContain("MARKER");
  });

  it("or is not there at all, the same", async () => {
    const { address } = webhook;
    await webhook[Symbol.asyncDispose]();
    await sent("problem");
    await tellNow(pool, address, true);
    webhook = await new Webhook().open();
    expect(output).toMatch(/it is not confirmed that anybody was told of what is new error=\w+ code=ECONNREFUSED\n$/);
    expect(output).not.toContain("MARKER");
  });

  it("a failure is named for a day, and not after that", async () => {
    webhook.answer = answers(404);
    await sent("problem");
    await tell();
    await later("23 hours");
    expect(await failedAt(pool)).toBeInstanceOf(Date);
    await later("2 hours");
    expect(await failedAt(pool)).toBeUndefined();
  });
});

it("Discord has 5 seconds to answer", async () => {
  const limits = vi.spyOn(AbortSignal, "timeout");
  await sent("problem");
  await tell();
  expect(webhook.said).toEqual([SAYS("1 problem")]);
  expect(limits.mock.calls).toContainEqual([5000]);
});

it("when the database goes away after the message was sent, the line does not say that nobody was told, and the news comes again after 6 hours", async () => {
  await sent("problem");
  let asked = 0;
  const lost = { query: (...what: [string, unknown[]]) => ++asked === 1 ? pool.query(...what) : Promise.reject(Object.assign(new Error("MARKER"), { code: "ECONNRESET" })) };
  await tellNow(lost as unknown as pg.Pool, webhook.address, true);
  expect([webhook.said, asked]).toEqual([[SAYS("1 problem")], 2]);
  expect(output).toMatch(/^\S+Z it is not confirmed that anybody was told of what is new error=\w+ code=ECONNRESET\n$/);
  await later("7 hours");
  await tell();
  expect(webhook.said).toEqual([SAYS("1 problem"), SAYS("1 problem")]);
});

it("a message that is confirmed late, after another try has begun, does not count for that one", async () => {
  await sent("problem");
  const first = await takeNews(pool);
  await later("7 hours");
  const second = await takeNews(pool);
  await toldNews(pool, first!.at);
  expect(await failedAt(pool)).toBeInstanceOf(Date);
  await toldNews(pool, second!.at);
  expect(await failedAt(pool)).toBeUndefined();
});

it("while the database is away nothing is sent, and one line says so", async () => {
  const away = openPool("postgres://localhost:9/MARKER", 5000);
  await tellNow(away, webhook.address, true).finally(() => away.end());
  expect(webhook.asked).toEqual([]);
  expect(output).toMatch(/^\S+Z it is not confirmed that anybody was told of what is new error=\w+ code=ECONNREFUSED\n$/);
});

it("a process asks the database at most once a minute, whoever asks it", async () => {
  vi.useFakeTimers({ toFake: ["Date"], now: Date.now() });
  try {
    await tellOfNews(pool, webhook.address, true); // nothing new yet
    await sent("problem");
    vi.setSystemTime(Date.now() + 59_000);
    await tellOfNews(pool, webhook.address, true);
    expect([webhook.asked, await row()]).toEqual([[], NEVER]);
    vi.setSystemTime(Date.now() + 1000);
    const questions = vi.spyOn(pool, "query");
    await Promise.all([tellOfNews(pool, webhook.address, true), tellOfNews(pool, webhook.address, true)]);
    expect(questions).toHaveBeenCalledTimes(2); // both by the first: what is new, and that it was told
    expect(webhook.said).toEqual([SAYS("1 problem")]);
  } finally {
    vi.useRealTimers();
  }
});

it("the table has one row and takes no second", async () => {
  await expect(database.ask("insert into feedback_telling default values")).rejects.toMatchObject({ code: "23505" });
  await expect(database.ask("insert into feedback_telling (only_row) values (false)")).rejects.toMatchObject({ code: "23514" });
});
