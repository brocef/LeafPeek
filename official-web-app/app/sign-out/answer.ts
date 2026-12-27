import { ourDatabase } from "../../shared/database.ts";
import { inTime } from "../../shared/in-time.ts";
import { log } from "../../shared/log.ts";
import { isOurOrigin } from "../../shared/origin.ts";
import { PARTY } from "../../shared/party.ts";
import { dropMember } from "../../shared/party-store.ts";
import { signOut } from "../../shared/sign-in.ts";
import { readForm } from "../form.ts";
import { sendTo } from "../send.ts";

/** Whoever signs out leaves their party. When the database does not answer they are signed out all the same, and are out of the party after 15 silent minutes. */
async function leaveTheParty(account: string): Promise<void> {
  try {
    await inTime(Date.now() + PARTY.time, dropMember(ourDatabase(), account));
  } catch (error) {
    log("whoever signed out could not be taken out of their party", { error });
  }
}

/** The answer to both of the profile's buttons. The form names the account that the page shows. */
export async function answerSignOut(request: Request, everywhere: boolean): Promise<Response> {
  if (!isOurOrigin(request.headers.get("origin"))) return new Response(null, { status: 403 });
  const form = await readForm(request);
  return form instanceof Response ? form : sendTo(await signOut(request.headers, form.get("account"), everywhere, leaveTheParty));
}
