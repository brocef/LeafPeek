import { isOurOrigin } from "../../shared/origin.ts";
import { deleteAccount } from "../../shared/sign-in.ts";
import { readForm } from "../form.ts";

/** Deletes the account of whoever is signed in. The form names the account that the page shows, and only stops a deletion that would be of another. */
export async function POST(request: Request): Promise<Response> {
  if (!isOurOrigin(request.headers.get("origin"))) return new Response(null, { status: 403 });
  const form = await readForm(request);
  if (form instanceof Response) return form;
  const { status, cookies } = await deleteAccount(request.headers, form.get("account"));
  return new Response(null, { status, headers: cookies.map((cookie): [string, string] => ["set-cookie", cookie]) });
}
