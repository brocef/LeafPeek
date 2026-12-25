// The pictures that players add to a reported problem, in the database.
import type pg from "pg";
import { PICTURES } from "./feedback.ts";
import { DEALT_WITH, inTransaction, lock } from "./feedback-store.ts";
import type { Picture } from "./png.ts";

/** "saved": this report has a picture, this one or an earlier one. "none": the account has no such problem from the last hour that is still to be dealt with and never had a picture. "account" and "site": no
 * room for more. */
export type PictureOutcome = "saved" | "none" | "account" | "site";

type Pool = Pick<pg.Pool, "query">;

/** What is certain of a picture for this account's report before anybody looks at the picture; undefined when it may have one.
 * @param held "for no key update" holds the report as it is until the transaction ends */
async function before(database: Pool, report: string, account: string, held: "" | "for no key update" = ""): Promise<"saved" | "none" | undefined> {
  const { rows: [found] } = await database.query(
    `select kind, state, had_picture, created_at > now() - make_interval(mins => $3) as fresh from feedback where id = $1 and account = $2 ${held}`, [report, account, PICTURES.minutes]);
  if (!found) return "none";
  // A statement of its own: it sees what was saved or deleted while the one before waited.
  if ((await whichHavePictures(database, [report])).length > 0) return "saved";
  return found.had_picture || found.kind !== "problem" || !found.fresh || DEALT_WITH.includes(found.state) ? "none" : undefined;
}
export const beforeThePicture = (database: Pool, report: string, account: string): Promise<"saved" | "none" | undefined> => before(database, report, account);

/** Saves the picture of this account's report. All behind the lock, so that no two take the last room.
 * @throws when the database is away, or somebody else has the lock for too long. Then nobody can say whether it was saved, and the same may be sent again */
export const savePicture = (database: Pick<pg.Pool, "connect">, report: string, account: string, { png, width, height }: Picture): Promise<PictureOutcome> => inTransaction(database, async (client) => {
  await lock(client);
  // Whoever deals with the report meanwhile, or deletes its picture, waits until this is saved, and then deletes this picture too (setState, dropPicture).
  const certain = await before(client, report, account, "for no key update");
  if (certain) return certain;
  const { rows: [mine] } = await client.query("select count(*)::int as pictures from feedback_pictures join feedback on feedback.id = feedback_pictures.feedback where account = $1", [account]);
  if (mine.pictures >= PICTURES.account) return "account";
  if ((await picturesKept(client)).bytes + png.length > PICTURES.site) return "site";
  await client.query("insert into feedback_pictures (feedback, png, bytes, width, height) values ($1, $2, $3, $4, $5)", [report, png, png.length, width, height]);
  await client.query("update feedback set had_picture = true where id = $1", [report]);
  return "saved";
});

/** Deletes the picture of this account's report, if there is one. A report has one picture, so this one then takes no other. */
export const dropPicture = (database: Pick<pg.Pool, "connect">, report: string, account: string): Promise<void> => inTransaction(database, async (client) => {
  const { rowCount } = await client.query("update feedback set had_picture = true where id = $1 and account = $2", [report, account]);
  // A statement of its own, as in setState: the one before waits for a picture that is just being saved.
  if (rowCount === 1) await client.query("delete from feedback_pictures where feedback = $1", [report]);
});

/** Deletes those that were kept for as long as they may be.
 * @returns how many, and how many of them the site's hourly look should have found: those that were due for more than 26 hours, so that a few looks that fail are not told of */
export async function dropOldPictures(database: Pool): Promise<{ found: number; late: number }> {
  const { rows } = await database.query("delete from feedback_pictures where created_at <= now() - make_interval(days => $1) returning created_at <= now() - make_interval(days => $1, hours => 26) as late", [PICTURES.days]);
  return { found: rows.length, late: rows.filter(({ late }) => late).length };
}

/** The bytes of a report's picture, for the operator's command. */
export const pictureOf = async (database: Pool, report: string): Promise<Buffer | undefined> =>
  (await database.query("select png from feedback_pictures where feedback = $1", [report])).rows[0]?.png;

/** Which of these reports have a picture. */
export const whichHavePictures = async (database: Pool, reports: string[]): Promise<string[]> =>
  (await database.query("select feedback as id from feedback_pictures where feedback = any ($1::uuid[])", [reports])).rows.map(({ id }) => id);

/** How many are kept, and how large they are together. */
export const picturesKept = async (database: Pool): Promise<{ pictures: number; bytes: number }> =>
  (await database.query("select count(*)::int as pictures, coalesce(sum(bytes), 0)::int as bytes from feedback_pictures")).rows[0];
