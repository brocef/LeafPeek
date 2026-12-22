import { isOurOrigin } from "../../../shared/origin.ts";
import { signOut } from "../../../shared/sign-in.ts";
import { sendTo } from "../../send.ts";

export async function POST({ headers }: Request): Promise<Response> {
  if (!isOurOrigin(headers.get("origin"))) return new Response(null, { status: 403 });
  return sendTo(await signOut(headers.get("cookie"), true));
}
