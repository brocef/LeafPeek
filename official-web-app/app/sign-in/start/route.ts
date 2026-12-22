import { isOurOrigin } from "../../../shared/origin.ts";
import { currentPlayer, startSignIn } from "../../../shared/sign-in.ts";
import { sendTo } from "../../send.ts";

export async function POST({ headers }: Request): Promise<Response> {
  if (!isOurOrigin(headers.get("origin"))) return new Response(null, { status: 403 });
  const player = await currentPlayer(headers.get("cookie"));
  if (player === "away") return sendTo({ to: "/sign-in?problem=database", cookies: [] });
  return sendTo(player === "nobody" ? await startSignIn() : { to: "/", cookies: [] });
}
