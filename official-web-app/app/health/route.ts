import { ourDatabase } from "../../shared/database.ts";
import { log } from "../../shared/log.ts";
import { dropOldPictures } from "../../shared/picture-store.ts";

export const dynamic = "force-dynamic";

/** Whether the database answers. The question deletes the pictures of reported problems that were kept for as long as they may be, so that this happens without anybody's doing: Docker asks here all the time,
 * and at the official site a daily schedule does (vercel.json). Anybody may ask, since it can delete nothing before its day. */
export async function GET(): Promise<Response> {
  try {
    await dropOldPictures(ourDatabase());
    return new Response("ok");
  } catch (error) {
    log("the database does not answer", { error });
    return new Response(null, { status: 503 });
  }
}
