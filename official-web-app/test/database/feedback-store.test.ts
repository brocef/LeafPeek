// Saving what players report: once, within the limits, and never waiting long for somebody else.
import { randomUUID } from "node:crypto";
import pg from "pg";
import { afterAll, beforeAll, beforeEach, describe, expect, it } from "vitest";
import { openPool } from "../../shared/database.ts";
import { LIMITS, readDetails } from "../../shared/feedback.ts";
import { feedbackOf, listFeedback, oneFeedback, saveFeedback, setState, type Feedback } from "../../shared/feedback-store.ts";
import { serverDatabase, type Database } from "../database.ts";
import { stepping } from "../stepping.ts";

let database: Database;
let pool: pg.Pool;
beforeAll(async () => {
  database = await serverDatabase();
  pool = openPool(database.address, 5000);
});
afterAll(async () => {
  await pool?.end();
  await database?.[Symbol.asyncDispose]();
});
beforeEach(() => database.ask("truncate players cascade"));

const one = (more: Partial<Feedback> = {}): Feedback => ({ id: randomUUID(), account: randomUUID(), kind: "problem", words: "It does not read.", details: readDetails({ site: "a" }), ...more });
const count = async (where = "true") => Number((await database.ask(`select count(*) from feedback where ${where}`))[0].count);
const many = <T>(times: number, make: (index: number) => T) => Array.from({ length: times }, (_, index) => make(index));
const howMany = (all: string[], outcome: string) => all.filter((one) => one === outcome).length;

/** So many of this account, or of one each, without asking for the limits. */
async function there(times: number, account?: string, age = "1 hour"): Promise<void> {
  await database.ask(`with made as (select gen_random_uuid() as id, coalesce($1::uuid, gen_random_uuid()) as account from generate_series(1, $2::int)), known as (insert into players select distinct account from made on conflict do nothing)
    select 1`, [account ?? null, times]);
  const accounts = account ? many(times, () => account) : (await database.ask("select id from players")).map(({ id }) => id).slice(0, times);
  await database.ask("insert into feedback (id, account, kind, words, details, created_at) select gen_random_uuid(), account, 'idea', 'x', '{}', now() - $2::interval from unnest($1::uuid[]) as account", [accounts, age]);
}

describe("the same one twice", () => {
  it("leaves one row, one after the other and at the same moment, also as the last of the day", async () => {
    const feedback = one();
    await there(LIMITS.accountADay - 1, feedback.account);
    expect(await Promise.all(many(4, () => saveFeedback(pool, feedback)))).toEqual(["saved", "saved", "saved", "saved"]);
    expect(await saveFeedback(pool, feedback)).toBe("saved");
    expect(await count(`id = '${feedback.id}'`)).toBe(1);
    expect(await saveFeedback(pool, one({ account: feedback.account }))).toBe("account");
  });

  it("is no one too many when it is saved between the look for it and the count", async () => {
    const feedback = one();
    await there(LIMITS.accountADay - 1, feedback.account);
    let stepped = false;
    const slow = stepping(pool, (question) => {
      if (stepped || !question.includes("count(*)")) return undefined;
      stepped = true;
      return saveFeedback(pool, feedback);
    });
    expect(await saveFeedback(slow, feedback)).toBe("saved");
    expect([stepped, await count()]).toEqual([true, LIMITS.accountADay]);
  });

  it("of another account is refused, and changes nothing", async () => {
    const feedback = one();
    await saveFeedback(pool, feedback);
    expect(await saveFeedback(pool, one({ id: feedback.id, words: "mine" }))).toBe("another's");
    expect((await oneFeedback(pool, feedback.id))!.words).toBe(feedback.words);
  });
});

describe("the limits of a day", () => {
  it("of an account: of 20 at once 5 are saved, and what is older than a day does not count", async () => {
    const { account } = one();
    await there(9, account, "24 hours 1 minute");
    const outcomes = await Promise.all(many(20, () => saveFeedback(pool, one({ account }))));
    expect([howMany(outcomes, "saved"), howMany(outcomes, "account")]).toEqual([5, 15]);
    expect(await saveFeedback(pool, one())).toBe("saved");
  });

  it("of the site: when ten accounts send the 200th at once, one is saved", async () => {
    await there(LIMITS.siteADay - 1);
    expect(await count()).toBe(LIMITS.siteADay - 1);
    const outcomes = await Promise.all(many(10, () => saveFeedback(pool, one())));
    expect([howMany(outcomes, "saved"), howMany(outcomes, "site")]).toEqual([1, 9]);
    expect(await count()).toBe(LIMITS.siteADay);
  });
});

describe("the lock", () => {
  it("is waited for about a second, and then nothing is saved", async () => {
    const holder = await pool.connect();
    try {
      await holder.query("begin");
      let lock: string | undefined;
      const feedback = one();
      await saveFeedback(stepping(pool, (question) => { lock ??= question.includes("advisory") ? question : undefined; return undefined; }), feedback);
      await holder.query(lock!, [5_323_276]);
      const began = performance.now();
      await expect(saveFeedback(pool, one())).rejects.toMatchObject({ code: "55P03" });
      expect(performance.now() - began).toBeLessThan(3000);
      expect(await count()).toBe(1);
    } finally {
      await holder.query("rollback");
      holder.release();
    }
    expect(await saveFeedback(pool, one())).toBe("saved");
  });

  it("is taken from somebody who stops in the middle, and nothing of theirs is saved", async () => {
    const [holds, goOn] = [Promise.withResolvers<void>(), Promise.withResolvers<void>()];
    let has = false;
    const stalled = saveFeedback(stepping(pool, (question) => {
      if (question.includes("advisory")) has = true;
      else if (has) { holds.resolve(); return goOn.promise; }
      return undefined;
    }), one({ words: "stalled" }));
    const failed = expect(stalled).rejects.toThrow();
    await holds.promise;
    const began = performance.now();
    let outcome: string | undefined;
    while (outcome !== "saved" && performance.now() - began < 5000) outcome = await saveFeedback(pool, one()).catch(() => undefined);
    expect(outcome).toBe("saved");
    goOn.resolve();
    await failed;
    expect(await count("words = 'stalled'")).toBe(0);
  });
});

it("works with one connection at a time, each for one use, as at Supabase's pooler", async () => {
  const single = new pg.Pool({ connectionString: database.address, connectionTimeoutMillis: 5000, max: 1, maxUses: 1 });
  try {
    const wrong = saveFeedback(single, one({ kind: "other" as "idea" }));
    const [first, failed, second] = await Promise.allSettled([saveFeedback(single, one()), wrong, saveFeedback(single, one())]);
    expect([first, failed.status, second]).toEqual([{ status: "fulfilled", value: "saved" }, "rejected", { status: "fulfilled", value: "saved" }]);
    expect(await count()).toBe(2);
  } finally {
    await single.end();
  }
});

it("a failure throws the connection away, and the next one works", async () => {
  await expect(saveFeedback(pool, one({ kind: "other" as "idea" }))).rejects.toMatchObject({ code: "23514" });
  expect(await count()).toBe(0);
  expect(await saveFeedback(pool, one())).toBe("saved");
});

it("an account's list holds its own alone, newest first, as it was typed", async () => {
  const { account } = one();
  const words = "<script>alert('\"')</script>\n\u{1F341}";
  await there(2, account);
  await saveFeedback(pool, one({ account, words }));
  await saveFeedback(pool, one());
  const sent = await feedbackOf(pool, account);
  expect(sent.map(({ words }) => words)).toEqual([words, "x", "x"]);
  expect(sent[0]).toEqual({ id: expect.stringMatching(/^[0-9a-f-]{36}$/), picture: false, day: expect.stringMatching(/^\d{4}-\d\d-\d\dT.*Z$/), kind: "problem", words, state: "new" });
});

it("the operator lists what is new, oldest first, reads one, and sets its state", async () => {
  const [first, second] = [one({ kind: "idea" }), one()];
  await saveFeedback(pool, first);
  await saveFeedback(pool, second);
  expect((await listFeedback(pool, "new")).map(({ id }) => id)).toEqual([first.id, second.id]);
  const before = (await oneFeedback(pool, first.id))!;
  expect(before).toMatchObject({ details: { format: 1, site: "a" }, state: "new", led_to: null });
  expect(await setState(pool, first.id, "new")).toBe(true);
  expect((await oneFeedback(pool, first.id))!.state_since).toEqual(before.state_since);
  expect(await setState(pool, first.id, "planned", "2026-12-23-an-item")).toBe(true);
  const after = (await oneFeedback(pool, first.id))!;
  expect(after).toMatchObject({ state: "planned", led_to: "2026-12-23-an-item" });
  expect(after.state_since.getTime()).toBeGreaterThan(before.state_since.getTime());
  await setState(pool, first.id, "done");
  expect((await oneFeedback(pool, first.id))!.led_to).toBe("2026-12-23-an-item");
  expect((await listFeedback(pool, "new")).map(({ id }) => id)).toEqual([second.id]);
  expect((await listFeedback(pool, "all")).length).toBe(2);
  expect(await setState(pool, randomUUID(), "done")).toBe(false);
});
