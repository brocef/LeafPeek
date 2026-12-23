import { isOurOrigin } from "../../shared/origin.ts";
import { signOut } from "../../shared/sign-in.ts";
import { readForm } from "../form.ts";
import { sendTo } from "../send.ts";

/** The answer to both of the profile's buttons. The form holds the mark of the account that the page shows. */
export async function answerSignOut(request: Request, everywhere: boolean): Promise<Response> {
  if (!isOurOrigin(request.headers.get("origin"))) return new Response(null, { status: 403 });
  const form = await readForm(request);
  return form instanceof Response ? form : sendTo(await signOut(request.headers.get("cookie"), form.get("account"), everywhere));
}
