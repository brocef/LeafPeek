import { headers } from "next/headers";
import { redirect } from "next/navigation";
import type { Problem } from "../shared/problems.ts";
import { currentPlayer, type Player } from "../shared/sign-in.ts";

/** Who asks for this page. */
export const whoAsks = async () => currentPlayer(await headers());

/** For every page behind the sign-in: the player, or "away" while Supabase cannot say. Anybody else is sent to `/sign-in`, which then says `problem`, if there is one to say. This function says
 * who the page is drawn for; what happens to the account afterwards, the open page learns by itself (app/(player)/follow-news.ts). */
export async function signedIn(problem?: Problem): Promise<Player | "away"> {
  const player = await whoAsks();
  return player === "nobody" ? redirect(problem ? `/sign-in?problem=${problem}` : "/sign-in") : player;
}
