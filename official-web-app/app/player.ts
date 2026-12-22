import { headers } from "next/headers";
import { redirect } from "next/navigation";
import { cache } from "react";
import { currentPlayer, type Player } from "../shared/sign-in.ts";

/** Who asks for this page. Several parts of one answer may call it, and the database is asked once. */
export const whoAsks = cache(async () => currentPlayer((await headers()).get("cookie")));

/** For every page behind the sign-in: the player, or "away" while the database cannot say. Anybody else is sent to `/sign-in`.
 * Each page calls it by itself: when a player goes from page to page, Next.js does not draw the layout again. */
export async function signedIn(): Promise<Player | "away"> {
  const player = await whoAsks();
  return player === "nobody" ? redirect("/sign-in") : player;
}
