// The one page of a signed-in player. The server says who it is for, and the script draws what stands behind # in its address (Shell.tsx).
import { markOf } from "../../shared/mark.ts";
import { readSettings } from "../../shared/settings.ts";
import { ourVersion } from "../../shared/version.ts";
import { Gate } from "../Gate.tsx";
import { signedIn } from "../player.ts";
import { Away } from "../Problem.tsx";
import { Shell } from "./Shell.tsx";

const WAYS = { discord: "Discord", name: "A name, for local use" };

export default async function PlayersPage({ searchParams }: { searchParams: Promise<{ problem?: string | string[] }> }) {
  const player = await signedIn();
  const signOutFailed = (await searchParams).problem === "still_signed_in";
  if (player === "away") return <Gate><Away problem={signOutFailed ? "still_signed_in" : undefined} /></Gate>;
  // Whatever is given here goes to the browser: never the ids of the session or the account.
  return <Shell name={player.name} signedInWith={WAYS[player.by]} mark={markOf(player.account)} signOutFailed={signOutFailed}
    version={ourVersion()} address={readSettings(process.env).sessionAddress} />;
}
