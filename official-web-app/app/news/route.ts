import { newsHeader } from "../../shared/news.ts";
import { isOurOrigin } from "../../shared/origin.ts";
import { currentPlayer } from "../../shared/sign-in.ts";
import { ourVersion } from "../../shared/version.ts";

/** Answers an open page with the news alone: whose the sign-in of its cookie is. The page may have been drawn for another account. While Supabase is away there is no news, since
 * nobody can say. A POST, so that a browser names the page that asks and no cache keeps the answer. */
export async function POST({ headers }: Request): Promise<Response> {
  if (!isOurOrigin(headers.get("origin"))) return new Response(null, { status: 403 });
  const player = await currentPlayer(headers);
  if (player === "away") return new Response(null, { status: 503 });
  const account = player === "nobody" ? null : player.account;
  return new Response(null, { status: account === null ? 401 : 204, headers: newsHeader({ account, version: ourVersion() }) });
}
