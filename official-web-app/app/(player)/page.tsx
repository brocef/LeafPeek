// The one page of a signed-in player. The server says who it is for, and the script draws what stands behind # in its address (Shell.tsx).
import { readSettings, SITE } from "../../shared/settings.ts";
import { leafpeekVersion, ourVersion, readerVersion } from "../../shared/version.ts";
import { Gate } from "../Gate.tsx";
import { OverlayWaits } from "../OverlayWaits.tsx";
import { signedIn } from "../player.ts";
import { Away } from "../Problem.tsx";
import { Shell } from "./Shell.tsx";

const WAYS = { discord: "Discord", name: "A name, for local use" };

export default async function PlayersPage({ searchParams }: { searchParams: Promise<{ problem?: string | string[] }> }) {
  const player = await signedIn();
  const signOutFailed = (await searchParams).problem === "still_signed_in";
  if (player === "away") return <Gate><Away problem={signOutFailed ? "still_signed_in" : undefined} /><OverlayWaits when="away" /></Gate>;
  // Whatever is given here goes to the browser.
  return <Shell name={player.name} signedInWith={WAYS[player.by]} account={player.account} part={player.part} signOutFailed={signOutFailed} official={readSettings(process.env).address === SITE} version={ourVersion()}
    reader={readerVersion()} leafpeek={leafpeekVersion()} />;
}
