// The pictures that players add to a reported problem, in the database.
import type pg from "pg";
import { PICTURES } from "./feedback.ts";
import { DEALT_WITH, inTransaction, lock } from "./feedback-store.ts";
import type { Picture } from "./png.ts";

/** "saved": this report has a picture, this one or an earlier one. "none": the account has no such problem from the last hour that is still to be dealt with. "account" and "site": no room for more. */
export type PictureOutcome = "saved" | "none" | "account" | "site";

type Pool = Pick<pg.Pool, "query">;

/** Saves the picture of this account's report. All behind the lock, so that no two take the last room.
 * @throws when the database is away, or somebody else has the lock for too long. Then nobody can say whether it was saved, and the same may be sent again */
export const savePicture = (database: Pick<pg.Pool, "connect">, report: string, account: string, { png, width, height }: Picture): Promise<PictureOutcome> => inTransaction(database, async (client) => {
  await lock(client);
  // "for share" holds the report as it is until this is saved: whoever deals with it meanwhile waits, and then deletes this picture too (setState).
  const { rows: [found] } = await client.query(
    "select kind, state, created_at > now() - make_interval(mins => $3) as fresh from feedback where id = $1 and account = $2 for share", [report, account, PICTURES.minutes]);
  if (!found) return "none";
  if ((await whichHavePictures(client, [report])).length > 0) return "saved";
  if (found.kind !== "problem" || !found.fresh || DEALT_WITH.includes(found.state)) return "none";
  const { rows: [mine] } = await client.query("select count(*)::int as pictures from feedback_pictures join feedback on feedback.id = feedback_pictures.feedback where account = $1", [account]);
  if (mine.pictures >= PICTURES.account) return "account";
  if ((await picturesKept(client)).bytes + png.length > PICTURES.site) return "site";
  await client.query("insert into feedback_pictures (feedback, png, bytes, width, height) values ($1, $2, $3, $4, $5)", [report, png, png.length, width, height]);
  return "saved";
});

/** Deletes the picture of this account's report, if there is one. */
export const dropPicture = async (database: Pool, report: string, account: string): Promise<void> =>
  void await database.query("delete from feedback_pictures using feedback where feedback.id = feedback_pictures.feedback and feedback.id = $1 and account = $2", [report, account]);

/** Deletes those that were kept for as long as they may be.
 * @returns how many */
export const dropOldPictures = async (database: Pool): Promise<number> =>
  (await database.query("delete from feedback_pictures where created_at <= now() - make_interval(days => $1)", [PICTURES.days])).rowCount ?? 0;

/** The bytes of a report's picture, for the operator's command. */
export const pictureOf = async (database: Pool, report: string): Promise<Buffer | undefined> =>
  (await database.query("select png from feedback_pictures where feedback = $1", [report])).rows[0]?.png;

/** Which of these reports have a picture. */
export const whichHavePictures = async (database: Pool, reports: string[]): Promise<string[]> =>
  (await database.query("select feedback as id from feedback_pictures where feedback = any ($1::uuid[])", [reports])).rows.map(({ id }) => id);

/** How many are kept, and how large they are together. */
export const picturesKept = async (database: Pool): Promise<{ pictures: number; bytes: number }> =>
  (await database.query("select count(*)::int as pictures, coalesce(sum(bytes), 0)::int as bytes from feedback_pictures")).rows[0];
