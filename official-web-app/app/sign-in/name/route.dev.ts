// Signs in with a name alone. The ending of this file's name keeps it out of every build: Next.js takes it for a route only in
// development with LEAFPEEK_NAME_SIGN_IN set (next.config.mjs).
import { isOurOrigin } from "../../../shared/origin.ts";
import { currentPlayer, signInByName } from "../../../shared/sign-in.ts";
import { sendTo } from "../../send.ts";

const LONGEST = 1000; // bytes of the form

const refused = (status: number) => new Response(null, { status });

export async function POST(request: Request): Promise<Response> {
  const { headers } = request;
  if (!isOurOrigin(headers.get("origin"))) return refused(403);
  if (headers.get("content-type")?.split(";")[0]!.trim().toLowerCase() !== "application/x-www-form-urlencoded") return refused(415);
  const length = headers.get("content-length");
  if (length === null || Number(length) > LONGEST) return refused(413);
  const player = await currentPlayer(headers.get("cookie"));
  if (player === "away") return sendTo({ to: "/sign-in?problem=database", cookies: [] });
  if (player !== "nobody") return sendTo({ to: "/", cookies: [] });
  return sendTo(await signInByName(new URLSearchParams(await request.text()).get("name")));
}
