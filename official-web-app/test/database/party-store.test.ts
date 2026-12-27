// Parties in the real database: who sees whom, what ends when, the limits, and many at the same moment.
import { randomUUID } from "node:crypto";
import pg from "pg";
import { afterAll, beforeAll, beforeEach, describe, expect, it } from "vitest";
import { openPool, optionsFor } from "../../shared/database.ts";
import { ITEMS, noCount, PARTY, type Count, type Party } from "../../shared/party.ts";
import { askParty, closeParty, dropEnded, endOfParty, joinParty, leaveParty, makeParty, type Entry } from "../../shared/party-store.ts";
import { serverDatabase, type Database } from "../database.ts";
import { stepping } from "../stepping.ts";

const [DUST, COUPON, PASS] = ITEMS;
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
beforeEach(() => database.ask("truncate players, parties, party_requests cascade"));

const soon = () => Date.now() + 10_000; // no test here is about the time that a request has
const dust = (count: number | null, more: Partial<Count> = {}): Count[] => [count === null ? noCount(DUST) : { item: DUST, count, age: 0, how: "read", at_least: false, ...more }, noCount(COUPON), noCount(PASS)];
const entry = (name: string, counts = dust(null)): Entry => ({ name, counts });

const make = async (account: string, name = "Ann", counts?: Count[]) => {
  const answer = await makeParty(pool, account, entry(name, counts), soon());
  if (typeof answer === "string" || !answer.party) throw new Error(`no party: ${JSON.stringify(answer)}`);
  return answer.code!;
};
const join = (account: string, code: string, name = "Ben", counts?: Count[]) => joinParty(pool, account, code, entry(name, counts), soon());
const ask = async (account: string, counts?: Count[]): Promise<Party | null> => {
  const answer = await askParty(pool, account, counts, soon());
  if (typeof answer === "string") throw new Error(answer);
  return answer.party;
};
/** Each member's name with the number of dust, in their order. */
const seen = (party: Party | null) => party && Object.fromEntries(party.members.map(({ name, counts }) => [name, counts[0]!.count]));
const members = () => database.ask("select account, party, name from party_members order by joined_at");
const parties = async () => (await database.ask("select id from parties")).length;
const older = (table: "parties" | "party_members", minutes: number, where = "true") =>
  database.ask(`update ${table} set ${table === "parties" ? "made_at = made_at" : "asked_at = asked_at"} - make_interval(secs => ${minutes * 60}) where ${where}`);
const requests = async (account: string) => (await database.ask("select requests from party_requests_of_accounts where account = $1", [account]))[0]?.requests ?? 0;
const used = (count: number, daysAgo = 0) => database.ask("insert into party_requests (day, requests) values ((now() at time zone 'utc')::date - $2::int, $1) on conflict (day) do update set requests = excluded.requests", [count, daysAgo]);
const ofAll = async () => Number((await database.ask("select coalesce(sum(requests), 0) as sum from party_requests"))[0].sum);
const [ann, ben, cem, dan, eve] = Array.from({ length: 5 }, () => randomUUID()) as [string, string, string, string, string];

it("a page's question about a party ends in the database too when it takes too long, and leaves the process's only connection to others", async () => {
  await make(ann);
  const one = new pg.Pool({ ...optionsFor(database.address, 5000), max: 1 }), other = await pool.connect();
  try {
    await other.query("begin; lock table party_members in access exclusive mode");
    await expect(endOfParty(one, ann, Date.now() + 300)).rejects.toThrow();
    const asked = Date.now();
    await one.query("select 1"); // the table is still locked
    expect(Date.now() - asked).toBeLessThan(2000);
  } finally {
    await other.query("rollback");
    other.release();
    await one.end();
  }
  expect(await endOfParty(pool, ann, soon())).toBeGreaterThan(0);
});

it("the members see each other's name and numbers, and nobody else sees them", async () => {
  const code = await make(ann, "Ann", dust(12, { age: 40, at_least: true }));
  expect(code).toMatch(/^[A-HJ-NP-Z2-9]{8}$/);
  const answer = await join(ben, code, "Ben", dust(9, { how: "typed" }));
  expect(answer).toEqual({ party: {
    members: [
      { name: "Ann", you: false, counts: [{ item: DUST, count: 12, age: expect.any(Number), how: "read", at_least: true }, noCount(COUPON), noCount(PASS)] },
      { name: "Ben", you: true, counts: [{ item: DUST, count: 9, age: expect.any(Number), how: "typed", at_least: false }, noCount(COUPON), noCount(PASS)] },
    ], open: true, maker: false, ends_in: expect.any(Number),
  } });
  const { party } = answer as { party: Party };
  expect(party.members[0]!.counts[0]!.age).toBeGreaterThanOrEqual(40);
  expect(party.members[0]!.counts[0]!.age).toBeLessThan(45);
  expect(party.ends_in).toBeGreaterThan(89 * 60);
  expect(party.ends_in).toBeLessThanOrEqual(90 * 60);
  expect(seen(await ask(ann))).toEqual({ Ann: 12, Ben: 9 });
  await make(cem, "Cem");
  expect([seen(await ask(cem)), await ask(dan)]).toEqual([{ Cem: null }, null]);
});

it("a number grows old by the database's clock, and what a page sends takes the place of all that it sent before", async () => {
  const code = await make(ann, "Ann", dust(5));
  await join(ben, code, "Ben", dust(12));
  await database.ask("update party_members set counts = jsonb_set(counts, '{4001024,at}', to_jsonb((counts -> '4001024' ->> 'at')::float8 - 100)) where account = $1", [ben]);
  const age = (await ask(ann))!.members[1]!.counts[0]!.age!;
  expect(age >= 100 && age < 105).toBe(true);
  expect(seen(await ask(ben, dust(0)))).toEqual({ Ann: 5, Ben: 0 });
  await ask(ben, dust(null)); // "none": handed over, or out of the quest's maps
  expect(seen(await ask(ann))).toEqual({ Ann: 5, Ben: null });
  expect((await database.ask("select counts from party_members where account = $1", [ben]))[0].counts).toEqual({});
  expect((await ask(ann))!.members[0]!.counts[0]!.count).toBe(5); // asking alone changes nothing
});

describe("who gets in", () => {
  it("a wrong code, one of a party that is over, one of a closed party and one of a party in which nobody is left are answered alike", async () => {
    const [over, closed, silent] = [await make(ann), await make(cem), await make(dan)];
    await older("parties", 90, `code = '${over}'`);
    await closeParty(pool, cem, soon());
    await older("party_members", 15, `account = '${dan}'`);
    for (const code of ["AAAAAAAA", over, closed, silent]) expect(await join(ben, code)).toEqual({ party: null, refused: "unknown" });
    expect((await members()).map(({ account }) => account)).toEqual([cem]);
  });

  it("the fifth hears that it is full, and one who is in it already does not", async () => {
    const code = await make(ann);
    for (const one of [ben, cem, dan]) expect(await join(one, code, "x")).toMatchObject({ party: { open: true } });
    expect(await join(eve, code)).toEqual({ party: null, refused: "full" });
    expect(seen((await join(ann, code, "Anna") as { party: Party }).party)).toMatchObject({ Anna: null });
    expect((await ask(ann))!.maker).toBe(true);
    await older("party_members", 15, `account = '${ben}'`);
    expect(await join(eve, code, "Eve")).toMatchObject({ party: { members: { length: 4 } } }); // in the place of one who is out
    expect(await ask(ben, dust(3))).toBeNull();
  });

  it("only who made it closes joining, and then the code lets nobody in, also somebody who was in before", async () => {
    const code = await make(ann);
    await join(ben, code);
    expect(await closeParty(pool, ben, soon())).toMatchObject({ party: { open: true, maker: false } });
    await leaveParty(pool, ben, soon());
    expect(await join(ben, code)).toMatchObject({ party: { open: true } });
    expect(await closeParty(pool, ann, soon())).toMatchObject({ party: { open: false, maker: true } });
    await leaveParty(pool, ben, soon());
    expect(await join(ben, code)).toEqual({ party: null, refused: "unknown" });
  });

  it("when the one who made it leaves first, joining stays as it is", async () => {
    const code = await make(ann);
    await join(ben, code);
    await leaveParty(pool, ann, soon());
    expect(await join(cem, code, "Cem")).toMatchObject({ party: { open: true, maker: false } });
    expect(await closeParty(pool, cem, soon())).toMatchObject({ party: { open: true } });
  });
});

it("a page that is drawn learns in how many seconds the player's party is over, and that is no request", async () => {
  expect(await endOfParty(pool, ann, soon())).toBeNull();
  await join(ben, await make(ann));
  const left = (await endOfParty(pool, ben, soon()))!;
  expect(left > 5390 && left <= 5400).toBe(true);
  expect(await requests(ben)).toBe(1);
  await older("party_members", 15, `account = '${ben}'`);
  expect([await endOfParty(pool, ben, soon()), typeof await endOfParty(pool, ann, soon())]).toEqual([null, "number"]);
  await older("parties", 90);
  expect(await endOfParty(pool, ann, soon())).toBeNull();
});

describe("an account is in one party at a time", () => {
  it("joining or making another leaves the first, whose row goes with its last member", async () => {
    const [first, second] = [await make(ann), await make(ben)];
    await join(cem, first, "Cem");
    await join(cem, second, "Cem");
    expect(seen(await ask(ann))).toEqual({ Ann: null });
    expect(seen(await ask(cem))).toEqual({ Ann: null, Cem: null });
    expect(await parties()).toBe(2);
    await join(ann, second, "Ann");
    expect(await parties()).toBe(1);
    await make(ann);
    expect([await parties(), (await members()).length]).toEqual([2, 3]);
  });

  it("a code that opens nothing leaves everything as it was", async () => {
    await make(ann);
    await join(ann, "AAAAAAAA");
    expect(seen(await ask(ann))).toEqual({ Ann: null });
  });
});

describe("the end", () => {
  it("who leaves is gone at once, and the party with the last one", async () => {
    const code = await make(ann);
    await join(ben, code);
    expect(await leaveParty(pool, ben, soon())).toBe("left");
    expect([seen(await ask(ann)), await ask(ben), await parties()]).toEqual([{ Ann: null }, null, 1]);
    await leaveParty(pool, ann, soon());
    expect([await parties(), await members()]).toEqual([0, []]);
    expect(await leaveParty(pool, ann, soon())).toBe("left");
  });

  it("a deleted account takes its row along, and the party when it was the last", async () => {
    const code = await make(ann);
    await join(ben, code);
    await database.ask("delete from players where id = $1", [ann]);
    expect([seen(await ask(ben)), await parties()]).toEqual([{ Ben: null }, 1]);
    await database.ask("delete from players where id = $1", [ben]);
    expect([await parties(), await members(), await database.ask("select from party_requests_of_accounts")]).toEqual([0, [], []]);
  });

  it("after 90 minutes it is over for everybody, before anything is deleted", async () => {
    const code = await make(ann);
    await join(ben, code, "Ben", dust(3));
    await older("parties", 89.8);
    expect((await ask(ann))!.ends_in).toBeLessThan(15);
    await older("parties", 0.3);
    expect([await ask(ann), await ask(ben, dust(1)), await closeParty(pool, ann, soon())]).toEqual([null, null, { party: null }]);
    expect([await parties(), (await members()).length]).toEqual([1, 2]);
  });

  it("who was silent for 15 minutes is out for everybody, before anything is deleted, and can join again", async () => {
    const code = await make(ann);
    await join(ben, code, "Ben", dust(3));
    await older("party_members", 14.8, `account = '${ben}'`);
    expect(seen(await ask(ann))).toEqual({ Ann: null, Ben: 3 });
    await older("party_members", 0.3, `account = '${ben}'`);
    expect([seen(await ask(ann)), await ask(ben), (await members()).length]).toEqual([{ Ann: null }, null, 2]);
    expect(await join(ben, code, "Ben")).toMatchObject({ party: { members: { length: 2 } } });
  });

  const next: [string, (code: string) => Promise<unknown>][] = [["making", () => make(eve, "Eve")], ["joining, also with a wrong code", () => join(eve, "AAAAAAAA")], ["/health", () => dropEnded(pool)]];
  it.each(next)("the next %s deletes what has ended, and nothing else", async (_, then) => {
    const [over, goes] = [await make(ann), await make(ben)];
    await join(cem, goes, "Cem");
    await make(dan, "Dan");
    await older("parties", 90, `code = '${over}'`);
    await older("party_members", 15, `account in ('${ben}', '${dan}')`);
    await then("");
    const left = (await members()).map(({ account }) => account).filter((account) => account !== eve);
    expect([left, (await database.ask("select from parties where code = any ($1)", [[over, goes]])).length]).toEqual([[cem], 1]);
  });

  it("/health deletes yesterday's numbers of accounts, and the site's of 30 days ago", async () => {
    await make(ann);
    await database.ask("insert into party_requests_of_accounts select account, day - 1, 7 from party_requests_of_accounts");
    for (const day of [29, 30, 31]) await used(5, day);
    await dropEnded(pool);
    expect(await database.ask("select requests from party_requests_of_accounts")).toEqual([{ requests: 1 }]);
    expect(await database.ask("select (now() at time zone 'utc')::date - day as ago from party_requests order by 1")).toEqual([{ ago: 0 }, { ago: 29 }]);
  });
});

describe("the limits", () => {
  it("each request counts once, for the account and for the site, also one that opens nothing", async () => {
    const code = await make(ann);
    await ask(ann, dust(1));
    await join(ben, "AAAAAAAA");
    await join(ben, code);
    await closeParty(pool, ben, soon());
    await leaveParty(pool, ben, soon());
    expect([await requests(ann), await requests(ben), await ofAll()]).toEqual([2, 4, 6]);
  });

  it("an account has 1,000 a day: what it sends beyond that is refused and changes no count, and nobody else's day is touched", async () => {
    const code = await make(ann);
    await join(ben, code);
    await database.ask("update party_requests_of_accounts set requests = $2 where account = $1", [ann, PARTY.accountADay - 1]);
    expect(await ask(ann)).not.toBeNull();
    const before = await ofAll();
    for (const work of [askParty(pool, ann, undefined, soon()), makeParty(pool, ann, entry("Ann"), soon()), join(ann, code), closeParty(pool, ann, soon())]) expect(await work).toBe("account");
    expect([await requests(ann), await ofAll()]).toEqual([1000, before]);
    expect(await ask(ben)).not.toBeNull();
    expect(await leaveParty(pool, ann, soon())).toBe("left"); // for which the limit does not hold
    expect([await requests(ann), seen(await ask(ben))]).toEqual([1000, { Ben: null }]);
  });

  it("making and leaving 500 times uses up a day", async () => {
    for (let time = 0; time < 500; time += 1) {
      await make(ann);
      await leaveParty(pool, ann, soon());
    }
    expect([await requests(ann), await makeParty(pool, ann, entry("Ann"), soon())]).toEqual([1000, "account"]);
    await make(ben);
  }, 60_000);

  it("from 135,000 on nobody makes a party, and those that are there go on; at 150,000 only leaving goes on", async () => {
    const code = await make(ann);
    await used(PARTY.noNew - 1);
    await make(cem);
    expect(await makeParty(pool, dan, entry("Dan"), soon())).toBe("site");
    expect(await join(ben, code)).toMatchObject({ party: { members: { length: 2 } } });
    await used(PARTY.site - 1);
    expect(await ask(ann)).not.toBeNull();
    for (const work of [askParty(pool, ann, undefined, soon()), makeParty(pool, eve, entry("Eve"), soon()), join(eve, code), closeParty(pool, ann, soon())]) expect(await work).toBe("site");
    expect(await ofAll()).toBe(PARTY.site);
    expect(await leaveParty(pool, ben, soon())).toBe("left");
    expect([await ofAll(), (await members()).map(({ account }) => account)]).toEqual([PARTY.site, [ann, cem]]);
  });

  it("the last 30 days count, today among them, and no day before them", async () => {
    await used(PARTY.site, 30);
    await make(ann);
    await used(PARTY.site - 1, 29);
    expect(await askParty(pool, ann, undefined, soon())).toBe("site"); // the one of today is there already
    await used(PARTY.site - 2, 29);
    expect(await ask(ann)).not.toBeNull();
    expect(await askParty(pool, ann, undefined, soon())).toBe("site");
    await database.ask("delete from party_requests where day = (now() at time zone 'utc')::date");
    await used(PARTY.site, 29);
    expect(await askParty(pool, ann, undefined, soon())).toBe("site"); // also as the first of a day
  });
});

describe("at the same moment", () => {
  const together = <T>(times: number, work: (at: number) => Promise<T>) => Promise.all(Array.from({ length: times }, (_, at) => work(at)));
  /** More connections than the server has, so that all are really under way at once. */
  let many: pg.Pool;
  beforeAll(() => { many = openPool(database.address, 5000); many.options.max = 20; });
  afterAll(() => many.end());

  it("with one request left for the account, 20 let one through", async () => {
    await make(ann);
    await database.ask("update party_requests_of_accounts set requests = $1", [PARTY.accountADay - 1]);
    const before = await ofAll();
    const answers = await together(20, () => askParty(many, ann, undefined, soon()));
    expect(answers.filter((one) => typeof one !== "string")).toHaveLength(1);
    expect(answers.filter((one) => one === "account")).toHaveLength(19);
    expect([await requests(ann), await ofAll()]).toEqual([PARTY.accountADay, before + 1]);
  });

  it.each([["on a day that has some already", PARTY.site - 1, 0], ["as the first of the day", PARTY.site - 1, 3]])("with one request left for the site, 20 accounts let one through, %s", async (_, count, daysAgo) => {
    await used(count, daysAgo);
    const answers = await together(20, () => askParty(many, randomUUID(), undefined, soon()));
    expect(answers.filter((one) => typeof one !== "string")).toHaveLength(1);
    expect(answers.filter((one) => one === "site")).toHaveLength(19);
    expect(await ofAll()).toBe(PARTY.site);
  });

  it("with three in it, of two who join together one becomes the fourth, and the other hears that it is full", async () => {
    for (let time = 0; time < 10; time += 1) {
      const code = await make(ann);
      for (const one of [ben, cem]) await join(one, code);
      const answers = await together(2, (at) => joinParty(many, [dan, eve][at]!, code, entry("x"), soon()));
      expect(answers.map((one) => (typeof one !== "string" && one.party ? one.party.members.length : (one as { refused: string }).refused)).sort()).toEqual([4, "full"]);
      expect((await members()).length).toBe(4);
      for (const one of [ann, ben, cem, dan, eve]) await leaveParty(pool, one, soon());
    }
  });

  it("the last two who leave together leave no party behind", async () => {
    for (let time = 0; time < 10; time += 1) {
      const code = await make(ann);
      await join(ben, code);
      await together(2, (at) => leaveParty(many, [ann, ben][at]!, soon()));
      expect([await parties(), await members()]).toEqual([0, []]);
    }
  });

  /** What another connection does meanwhile, in a transaction that ends with the work. */
  async function meanwhile(question: string, work: (another: pg.PoolClient) => Promise<void>): Promise<void> {
    const another = await many.connect();
    try {
      await another.query("begin");
      await another.query(question);
      await work(another);
    } finally {
      await another.query("rollback");
      another.release();
    }
  }

  it("who joins has let go of the parties that were cleaned before, so that two who clean each other's do not wait for each other", async () => {
    const [first, second] = [await make(ann), await make(ben)];
    await join(cem, second, "Cem");
    await older("party_members", 15, `account = '${cem}'`); // is cleaned out of the second by the one who joins the first
    let looked = 0;
    const steps = stepping(pool, (question) => !question.startsWith("select from parties where code") ? undefined : meanwhile("select 1", async (another) => {
      expect((await another.query(`select from parties where code = '${second}' for update nowait`)).rowCount).toBe(1);
      looked += 1;
    }));
    expect(await joinParty(steps, dan, first, entry("Dan"), soon())).toMatchObject({ party: { members: { length: 2 } } });
    expect([looked, (await members()).map(({ account }) => account).sort()]).toEqual([1, [ann, ben, dan].sort()]);
  });

  it("cleaning waits neither for a party nor for a member that somebody holds, and leaves both to the next time", async () => {
    const code = await make(ann);
    await join(ben, code);
    await older("party_members", 15, `account = '${ben}'`);
    for (const held of ["select from parties for update", `select from party_members where account = '${ben}' for update`]) {
      await meanwhile(held, async () => {
        await dropEnded(pool); // would else wait until its time of 5 seconds is over, and fail
        expect((await members()).length).toBe(2);
      });
    }
    await dropEnded(pool);
    expect((await members()).map(({ account }) => account)).toEqual([ann]);
  });

  it("two who change places, and one who presses in two tabs, wait for nobody for ever", async () => {
    for (let time = 0; time < 10; time += 1) {
      const [first, second] = [await make(ann), await make(ben)];
      await Promise.all([join(cem, first), join(dan, second)]);
      await together(4, (at) => joinParty(many, [ann, ben, cem, cem][at]!, [second, first, second, first][at]!, entry("x"), soon()));
      expect((await members()).length).toBe(4);
      expect(await database.ask("select from parties where not exists (select from party_members where party = parties.id)")).toEqual([]);
      for (const one of [ann, ben, cem, dan]) await leaveParty(pool, one, soon());
    }
  });
});
