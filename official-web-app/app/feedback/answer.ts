import { mustAgree } from "../../shared/agreement-store.ts";
import { log } from "../../shared/log.ts";
import { isOurOrigin } from "../../shared/origin.ts";
import { currentPlayer } from "../../shared/sign-in.ts";
import { readForm } from "../form.ts";

export const refuse = (status: number) => new Response(null, { status });

/** Whether this is the id of a report, as the page makes them. Postgres would write another text into its log. */
export const isId = (text: string): boolean => /^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/.test(text);

/** Answers the player whose page it is: once it is sure that the request came from our own page and that its cookie is of the account that the page shows.
 * @param read gives what the page sent, with the account that it names, or the refusal of it
 * @param saves whether the answer saves something new of the player. Whoever is still to agree to the terms gets 403 then */
export async function fromPlayer<T extends { account: string | null }>(request: Request, read: () => Promise<T | Response>, answer: (sent: T, account: string) => Promise<Response>, saves = false): Promise<Response> {
  if (!isOurOrigin(request.headers.get("origin"))) return refuse(403);
  const sent = await read();
  if (sent instanceof Response) return sent;
  const player = await currentPlayer(request.headers);
  if (player === "away") return refuse(503);
  if (player === "nobody") return refuse(401);
  if (player.account !== sent.account) return refuse(409);
  try {
    if (saves && await mustAgree(player)) return refuse(403);
    return await answer(sent, player.account);
  } catch (error) {
    log("feedback could not be saved or read", { error });
    return refuse(503);
  }
}

/** The same for a form, whose field `account` names the account.
 * @param longest bytes that the form may have */
export const forPlayer = (request: Request, longest: number, answer: (form: URLSearchParams, account: string) => Promise<Response>, saves = false): Promise<Response> => fromPlayer(request, async () => {
  const form = await readForm(request, longest);
  return form instanceof Response ? form : { account: form.get("account"), form };
}, ({ form }, account) => answer(form, account), saves);
