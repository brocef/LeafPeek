import { markOf } from "../shared/mark.ts";
import { newsHeader } from "../shared/news.ts";
import { isOurOrigin } from "../shared/origin.ts";
import type { currentPlayer } from "../shared/sign-in.ts";
import { ourVersion } from "../shared/version.ts";

/** Answers one of our pages with the news alone: whose the session of its cookie is, by what `whoIs` says. The page may have been drawn for another account.
 * While the database is away there is no news, since nobody can say. */
export async function answerWho({ headers }: Request, whoIs: typeof currentPlayer): Promise<Response> {
  if (!isOurOrigin(headers.get("origin"))) return new Response(null, { status: 403 });
  const player = await whoIs(headers.get("cookie"));
  if (player === "away") return new Response(null, { status: 503 });
  const account = player === "nobody" ? null : markOf(player.account);
  return new Response(null, { status: account === null ? 401 : 204, headers: newsHeader({ account, version: ourVersion() }) });
}
