import { finishSignIn } from "../../../../../shared/sign-in.ts";
import { sendTo } from "../../../../send.ts";

/** Discord sends the player back here. */
export async function GET({ url, headers }: Request): Promise<Response> {
  return sendTo(await finishSignIn(new URL(url).searchParams, headers.get("cookie")));
}
