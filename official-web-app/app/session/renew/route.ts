import { markOf } from "../../../shared/mark.ts";
import { isOurOrigin } from "../../../shared/origin.ts";
import { renewSession } from "../../../shared/sign-in.ts";

/** Renews the session, and says whose it is: the page that asks may have been drawn for another account. */
export async function POST({ headers }: Request): Promise<Response> {
  if (!isOurOrigin(headers.get("origin"))) return new Response(null, { status: 403 });
  const { player, cookies } = await renewSession(headers.get("cookie"));
  const answer = new Headers(cookies.map((cookie): [string, string] => ["set-cookie", cookie]));
  if (typeof player === "object") answer.set("leafpeek-account", markOf(player.account));
  return new Response(null, { status: player === "away" ? 503 : player === "nobody" ? 401 : 204, headers: answer });
}
