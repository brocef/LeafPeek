// Keeping the picture of a reported problem: one for each, within the limits, and never longer than the Privacy Policy says.
import { randomBytes, randomUUID } from "node:crypto";
import type pg from "pg";
import { afterAll, beforeAll, beforeEach, describe, expect, it } from "vitest";
import { openPool } from "../../shared/database.ts";
import { PICTURES, readDetails, STATES, type Kind } from "../../shared/feedback.ts";
import { feedbackOf, oneFeedback, saveFeedback, setState } from "../../shared/feedback-store.ts";
import { dropOldPictures, dropPicture, pictureOf, picturesKept, savePicture, whichHavePictures } from "../../shared/picture-store.ts";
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

const picture = (bytes = 100) => ({ png: randomBytes(bytes), width: 2560, height: 1440 });
/** A report that came so long ago, past the limits of a day. */
async function report(account: string = randomUUID(), { kind = "problem", age = "1 minute" }: { kind?: Kind; age?: string } = {}) {
  const id = randomUUID();
  await database.ask("insert into players values ($1) on conflict do nothing", [account]);
  await database.ask("insert into feedback (id, account, kind, words, details, created_at) values ($1, $2, $3, 'x', '{}', now() - $4::interval)", [id, account, kind, age]);
  return { id, account };
}
const save = ({ id, account }: { id: string; account: string }, bytes?: number, through: Pick<pg.Pool, "connect"> = pool) => savePicture(through, id, account, picture(bytes));
/** Makes a picture that is kept look as large as this: the site's room is counted by this number. */
const asLargeAs = (id: string, bytes: number) => database.ask("update feedback_pictures set bytes = $2 where feedback = $1", [id, bytes]);

describe("a picture is saved", () => {
  it("as it came, and is found with its report", async () => {
    const mine = await report(), given = picture(2_600_000);
    expect(await savePicture(pool, mine.id, mine.account, given)).toBe("saved");
    expect((await pictureOf(pool, mine.id))!.equals(given.png)).toBe(true);
    expect((await oneFeedback(pool, mine.id))!.picture).toEqual({ width: 2560, height: 1440, bytes: 2_600_000, day: expect.any(Date) });
    expect(await picturesKept(pool)).toEqual({ pictures: 1, bytes: 2_600_000 });
  });

  it("once for each report: a second one changes nothing, also at the same moment", async () => {
    const mine = await report(), first = picture();
    expect(await savePicture(pool, mine.id, mine.account, first)).toBe("saved");
    expect(await Promise.all([1, 2, 3].map(() => save(mine)))).toEqual(["saved", "saved", "saved"]);
    expect((await pictureOf(pool, mine.id))!.equals(first.png)).toBe(true);
  });

  it("and the player's list says which report has one", async () => {
    const mine = await report(), other = await report(mine.account, { age: "2 minutes" });
    await save(mine);
    expect((await feedbackOf(pool, mine.account)).map(({ id, picture }) => [id, picture])).toEqual([[mine.id, true], [other.id, false]]);
    expect((await oneFeedback(pool, other.id))!.picture).toBeNull();
    expect(await whichHavePictures(pool, [other.id, mine.id, randomUUID()])).toEqual([mine.id]);
  });
});

describe("a report has one picture", () => {
  const again = async (one: { id: string; account: string }) => { expect([await save(one), await whichHavePictures(pool, [one.id])]).toEqual(["none", []]); };

  it("and takes no other after its player has deleted that, nor after its days are over", async () => {
    const [mine, old, other] = [await report(), await report(), await report()];
    for (const one of [mine, old]) await save(one);
    await dropPicture(pool, mine.id, mine.account);
    await database.ask("update feedback_pictures set created_at = now() - interval '25 days'");
    await dropOldPictures(pool);
    for (const one of [mine, old]) await again(one);
    expect(await save(other)).toBe("saved");
  });

  it("also when it is deleted while it is being saved", async () => {
    const mine = await report(), waits = Promise.withResolvers<void>();
    let gone: Promise<void> | undefined;
    const slow = stepping(pool, (question) => {
      if (!question.startsWith("insert into feedback_pictures")) return undefined;
      gone = dropPicture(stepping(pool, (asked) => { if (asked.startsWith("update feedback")) waits.resolve(); return undefined; }), mine.id, mine.account);
      return waits.promise;
    });
    expect(await save(mine, 100, slow)).toBe("saved");
    await gone;
    await again(mine);
  });

  it("and one that the player has left out takes none, while nobody else can bring that about", async () => {
    const [mine, theirs] = [await report(), await report()];
    for (const { id } of [mine, theirs]) await dropPicture(pool, id, mine.account);
    await again(mine);
    expect(await save(theirs)).toBe("saved");
  });
});

describe("no picture is saved", () => {
  const nothing = async () => expect(await picturesKept(pool)).toEqual({ pictures: 0, bytes: 0 });

  it("for another account's report, one that there is not, an idea, or one from more than an hour ago", async () => {
    const mine = await report();
    expect(await save({ ...mine, account: (await report()).account })).toBe("none");
    expect(await save({ ...mine, id: randomUUID() })).toBe("none");
    expect(await save(await report(undefined, { kind: "idea" }))).toBe("none");
    expect(await save(await report(undefined, { age: "61 minutes" }))).toBe("none");
    await nothing();
    expect(await save(await report(undefined, { age: "59 minutes" }))).toBe("saved");
  });

  it.each(STATES)("for a report that is %s, if that means it is dealt with", async (state) => {
    const mine = await report();
    await setState(pool, mine.id, state);
    expect(await save(mine)).toBe(state === "done" || state === "declined" ? "none" : "saved");
  });

  it("as an account's fourth, until one of the three is gone; the report stays", async () => {
    const { account } = await report(), all = [];
    for (let index = 0; index < PICTURES.account + 1; index += 1) all.push(await report(account));
    const outcomes = [];
    for (const one of all) outcomes.push(await save(one));
    expect(outcomes).toEqual(["saved", "saved", "saved", "account"]);
    expect(await save(await report())).toBe("saved"); // another account's
    expect((await oneFeedback(pool, all[3]!.id))!.picture).toBeNull();
    await dropPicture(pool, all[0]!.id, account);
    expect(await save(all[3]!)).toBe("saved");
  });

  it("over the site's bytes: of ten sent at once for the last room, one is saved", async () => {
    const large = await report();
    await save(large);
    await asLargeAs(large.id, PICTURES.site - 199);
    const outcomes = await Promise.all(Array.from({ length: 10 }, async () => save(await report(), 100)));
    expect(outcomes.sort()).toEqual(["saved", ...Array(9).fill("site")]);
    await asLargeAs(large.id, PICTURES.site - 200);
    expect(await save(await report(), 101)).toBe("site");
    expect(await save(await report(), 100)).toBe("saved"); // exactly full
  });

  it("while somebody else saves a report for longer than a second", async () => {
    const mine = await report();
    const slow = stepping(pool, (question) => (question.startsWith("insert into feedback ") ? expect(save(mine)).rejects.toMatchObject({ code: "55P03" }) : undefined));
    expect(await saveFeedback(slow, { id: randomUUID(), account: randomUUID(), kind: "problem", words: "x", details: readDetails({}) })).toBe("saved");
    await nothing();
  });
});

describe("a picture goes", () => {
  it.each(STATES)("when its report is set to %s, if that means it is dealt with", async (state) => {
    const [mine, other] = [await report(), await report()];
    for (const one of [mine, other]) await save(one);
    expect(await setState(pool, mine.id, state)).toBe(true);
    expect(await whichHavePictures(pool, [mine.id])).toEqual(state === "done" || state === "declined" ? [] : [mine.id]);
    expect(await whichHavePictures(pool, [other.id])).toEqual([other.id]);
  });

  it("also when the report is dealt with while the picture is being saved", async () => {
    const mine = await report();
    let dealt: Promise<boolean> | undefined;
    const waits = Promise.withResolvers<void>();
    const slow = stepping(pool, (question) => {
      if (!question.startsWith("insert into feedback_pictures")) return undefined;
      dealt = setState(stepping(pool, (asked) => { if (asked.startsWith("update feedback")) waits.resolve(); return undefined; }), mine.id, "done");
      return waits.promise;
    });
    expect(await save(mine, 100, slow)).toBe("saved");
    expect(await dealt).toBe(true);
    expect(await whichHavePictures(pool, [mine.id])).toEqual([]);
  });

  it("never while it is being saved: whoever deals with the report waits, and gives up after a second", async () => {
    const mine = await report();
    const slow = stepping(pool, (question) => (question.startsWith("insert into feedback_pictures") ? expect(setState(pool, mine.id, "done")).rejects.toMatchObject({ code: "55P03" }) : undefined));
    expect(await save(mine, 100, slow)).toBe("saved");
    expect(await oneFeedback(pool, mine.id)).toMatchObject({ state: "new", picture: { bytes: 100 } });
  });

  it("25 days after it came, and not after 24, so that the 28 days hold when the site's looks fail for two days", async () => {
    const [old, young] = [await report(), await report()];
    for (const [{ id, account }, age] of [[old, "25 days"], [young, "24 days 23 hours"]] as const) {
      await save({ id, account });
      await database.ask("update feedback_pictures set created_at = now() - $2::interval where feedback = $1", [id, age]);
    }
    expect(PICTURES.days + 3).toBe(28); // due just after a look, and the next two fail
    expect(await dropOldPictures(pool)).toEqual({ found: 1, late: 0 });
    expect(await whichHavePictures(pool, [old.id, young.id])).toEqual([young.id]);
    expect(await oneFeedback(pool, old.id)).toMatchObject({ words: "x", picture: null });
    expect(await dropOldPictures(pool)).toEqual({ found: 0, late: 0 });
  });

  it("late, when no look found it for more than a day, and that is told", async () => {
    for (const age of ["25 days 1 hour", "26 days 1 hour", "26 days 3 hours", "40 days"]) {
      const mine = await report();
      await save(mine);
      await database.ask("update feedback_pictures set created_at = now() - $2::interval where feedback = $1", [mine.id, age]);
    }
    expect(await dropOldPictures(pool)).toEqual({ found: 4, late: 2 });
  });

  it("when its own player deletes it, and by nobody else", async () => {
    const mine = await report(), { account } = await report();
    await save(mine);
    await dropPicture(pool, mine.id, account);
    expect(await whichHavePictures(pool, [mine.id])).toEqual([mine.id]);
    await dropPicture(pool, mine.id, mine.account);
    await dropPicture(pool, mine.id, mine.account);
    expect([await whichHavePictures(pool, [mine.id]), (await oneFeedback(pool, mine.id))!.words]).toEqual([[], "x"]);
  });

  it("with its report, and with the account", async () => {
    const [one, two] = [await report(), await report()];
    for (const each of [one, two]) await save(each);
    await database.ask("delete from feedback where id = $1", [one.id]);
    await database.ask("delete from players where id = $1", [two.account]);
    expect(await picturesKept(pool)).toEqual({ pictures: 0, bytes: 0 });
  });
});
