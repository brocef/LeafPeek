import { finishSignIn } from "../../../shared/sign-in.ts";
import { sendTo } from "../../send.ts";

/** Supabase sends the player back here from Discord. */
export async function GET({ url, headers }: Request): Promise<Response> {
  return sendTo(await finishSignIn(headers, new URL(url).searchParams));
}
