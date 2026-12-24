import { log } from "../../shared/log.ts";
import { isOurOrigin } from "../../shared/origin.ts";
import { currentPlayer } from "../../shared/sign-in.ts";
import { readForm } from "../form.ts";

export const refuse = (status: number) => new Response(null, { status });

/** Answers a form of the player whose page it is: `answer` gets its fields and the account, once it is sure that the form came from our own page and that its cookie is of the account that the page shows.
 * @param longest bytes that the form may have */
export async function forPlayer(request: Request, longest: number, answer: (form: URLSearchParams, account: string) => Promise<Response>): Promise<Response> {
  if (!isOurOrigin(request.headers.get("origin"))) return refuse(403);
  const form = await readForm(request, longest);
  if (form instanceof Response) return form;
  const player = await currentPlayer(request.headers);
  if (player === "away") return refuse(503);
  if (player === "nobody") return refuse(401);
  if (player.account !== form.get("account")) return refuse(409);
  try {
    return await answer(form, player.account);
  } catch (error) {
    log("feedback could not be saved or read", { error });
    return refuse(503);
  }
}
