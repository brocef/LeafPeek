import { after } from "next/server";
import { ourDatabase } from "../../shared/database.ts";
import { tellOfNews } from "../../shared/feedback-telling.ts";
import { log } from "../../shared/log.ts";
import { dropEnded } from "../../shared/party-store.ts";
import { dropOldPictures } from "../../shared/picture-store.ts";
import { readSettings, SITE } from "../../shared/settings.ts";

export const dynamic = "force-dynamic";

/** Whether the database answers. The questions delete what was kept for as long as it may be: the pictures of reported problems, and the parties with the numbers of requests. So this happens without anybody's
 * doing: Docker asks here all the time, and at the official site an hourly schedule does (vercel.json). Anybody may ask, since it can delete nothing before its time. One that fails leaves the other done.
 *
 * Once it has answered, whoever runs the app is told of new reports, if they have set where (shared/feedback-telling.ts), also when one of the two failed. */
export async function GET(): Promise<Response> {
  const drops = [["pictures", dropOldPictures(ourDatabase())], ["parties", dropEnded(ourDatabase())]] as const;
  const done = await Promise.all(drops.map(([what, drop]) => drop.then(() => true, (error) => {
    log(`the database does not answer, or old ${what} could not be deleted`, { error });
    return false;
  })));
  const { webhook, address } = readSettings(process.env);
  if (webhook && done.includes(true)) after(() => tellOfNews(ourDatabase(), webhook, address === SITE));
  return done.includes(false) ? new Response(null, { status: 503 }) : new Response("ok");
}
