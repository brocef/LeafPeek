import { isOurOrigin } from "../../../shared/origin.ts";
import { renewSession } from "../../../shared/sign-in.ts";

export async function POST({ headers }: Request): Promise<Response> {
  if (!isOurOrigin(headers.get("origin"))) return new Response(null, { status: 403 });
  const { player, cookies } = await renewSession(headers.get("cookie"));
  const status = player === "away" ? 503 : player === "nobody" ? 401 : 204;
  return new Response(null, { status, headers: cookies.map((cookie): [string, string] => ["set-cookie", cookie]) });
}
