import { after } from "next/server";
import { ourDatabase } from "../../shared/database.ts";
import { tellOfNews } from "../../shared/feedback-telling.ts";
import { log } from "../../shared/log.ts";
import { dropOldPictures } from "../../shared/picture-store.ts";
import { readSettings, SITE } from "../../shared/settings.ts";

export const dynamic = "force-dynamic";

/** Whether the database answers. The question deletes the pictures of reported problems that were kept for as long as they may be, so that this happens without anybody's doing: Docker asks here all the time,
 * and at the official site an hourly schedule does (vercel.json). Anybody may ask, since it can delete nothing before its day.
 *
 * Once it has answered, whoever runs the app is told of new reports, if they have set where (shared/feedback-telling.ts). */
export async function GET(): Promise<Response> {
  try {
    await dropOldPictures(ourDatabase());
    const { webhook, address } = readSettings(process.env);
    if (webhook) after(() => tellOfNews(ourDatabase(), webhook, address === SITE));
    return new Response("ok");
  } catch (error) {
    log("the database does not answer", { error });
    return new Response(null, { status: 503 });
  }
}
