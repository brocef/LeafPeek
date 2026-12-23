import { headers } from "next/headers";
import { redirect } from "next/navigation";
import { currentPlayer, type Player } from "../shared/sign-in.ts";

/** Who asks for this page. */
export const whoAsks = async () => currentPlayer((await headers()).get("cookie"));

/** For every page behind the sign-in: the player, or "away" while the database cannot say. Anybody else is sent to `/sign-in`. It says
 * who the page is drawn for; what happens to the account afterwards, the open page learns by itself (app/(player)/stay-connected.ts). */
export async function signedIn(): Promise<Player | "away"> {
  const player = await whoAsks();
  return player === "nobody" ? redirect("/sign-in") : player;
}
