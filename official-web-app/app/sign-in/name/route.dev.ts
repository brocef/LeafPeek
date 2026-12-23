// Signs in with a name alone. The ending of this file's name keeps it out of every build: Next.js takes it for a route only in
// development with LEAFPEEK_NAME_SIGN_IN set (next.config.mjs).
import { isOurOrigin } from "../../../shared/origin.ts";
import { currentPlayer, signInByName } from "../../../shared/sign-in.ts";
import { readForm } from "../../form.ts";
import { sendTo } from "../../send.ts";

export async function POST(request: Request): Promise<Response> {
  const { headers } = request;
  if (!isOurOrigin(headers.get("origin"))) return new Response(null, { status: 403 });
  const form = await readForm(request);
  if (form instanceof Response) return form;
  const player = await currentPlayer(headers.get("cookie"));
  if (player === "away") return sendTo({ to: "/sign-in?problem=database", cookies: [] });
  if (player !== "nobody") return sendTo({ to: "/", cookies: [] });
  return sendTo(await signInByName(form.get("name")));
}
