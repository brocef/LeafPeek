// The one page of a signed-in player. The server says who it is for, and the script draws what stands behind # in its address (Shell.tsx).
import { isAsked, standingOf, type Standing } from "../../shared/agreement-store.ts";
import { ourDatabase } from "../../shared/database.ts";
import { inTime } from "../../shared/in-time.ts";
import { log } from "../../shared/log.ts";
import { PARTY } from "../../shared/party.ts";
import { endOfParty } from "../../shared/party-store.ts";
import { isOneOf } from "../../shared/problems.ts";
import { readSettings, SITE } from "../../shared/settings.ts";
import type { Player } from "../../shared/sign-in.ts";
import { leafpeekVersion, ourVersion, readerVersion } from "../../shared/version.ts";
import { AgreementPage } from "../AgreementPage.tsx";
import { Gate } from "../Gate.tsx";
import { OverlayWaits } from "../OverlayWaits.tsx";
import { signedIn } from "../player.ts";
import { Away } from "../Problem.tsx";
import { Shell } from "./Shell.tsx";

const WAYS = { discord: "Discord", name: "A name, for local use" };

/** What is still to be said while nobody can say who is signed in, or whether they have agreed. */
const WHILE_AWAY = ["still_signed_in", "answer_unknown", "nothing_deleted", "not_deleted", "deletion_unknown"] as const;
/** What the page that asks to agree says. */
const WHEN_ASKED = [...WHILE_AWAY, "no_tick_terms", "no_tick_privacy", "no_tick_both", "text_changed", "tick_first"] as const;

/** How it stands with a player who is asked to agree, or "away" when our database does not say. Nothing for one who is not asked, or has agreed. */
async function isToAgree(player: Player): Promise<Standing | "away" | undefined> {
  if (!isAsked(player)) return undefined;
  try {
    const standing = await standingOf(ourDatabase(), player.account);
    return standing.agreed ? undefined : standing;
  } catch (error) {
    log("whether a player has agreed could not be read", { error });
    return "away";
  }
}

/** In how many seconds this player's party is over, so that a page that was loaded anew offers at once to leave it. The page does not wait for long for that, and is drawn without it. */
async function partyEndsIn({ account }: Player): Promise<number | null> {
  try {
    return await inTime(Date.now() + PARTY.time, endOfParty(ourDatabase(), account));
  } catch (error) {
    log("whether a player is in a party could not be read", { error });
    return null;
  }
}

export default async function PlayersPage({ searchParams }: { searchParams: Promise<{ problem?: string | string[] }> }) {
  const { problem } = await searchParams;
  // When the account is gone after all, the sign-in page is where that sentence can still be read.
  const player = await signedIn(problem === "deletion_unknown" ? problem : undefined);
  const standing = player === "away" ? player : await isToAgree(player);
  if (player === "away" || standing === "away") return <Gate><Away problem={isOneOf(WHILE_AWAY, problem) ? problem : undefined} /><OverlayWaits when="away" /></Gate>;
  const { address, contact } = readSettings(process.env);
  if (standing) return <AgreementPage account={player.account} sent={standing.sent} contact={contact} problem={isOneOf(WHEN_ASKED, problem) ? problem : undefined} />;
  // Whatever is given here goes to the browser.
  return <Shell name={player.name} signedInWith={WAYS[player.by]} account={player.account} part={player.part} signOutFailed={problem === "still_signed_in"} official={address === SITE} version={ourVersion()}
    reader={readerVersion()} leafpeek={leafpeekVersion()} partyEndsIn={await partyEndsIn(player)} />;
}
