import { redirect } from "next/navigation";
import { DELETED, sentenceFor } from "../../shared/problems.ts";
import { readSettings, SITE } from "../../shared/settings.ts";
import { Gate } from "../Gate.tsx";
import { OverlayWaits } from "../OverlayWaits.tsx";
import { whoAsks } from "../player.ts";
import { Alert, Away, Good } from "../Problem.tsx";
import { ByName } from "./ByName.tsx";
import { Tabs } from "./Tabs.tsx";

/** What the button means, before it is pressed. While new accounts are asked to agree, the time from which on they are stands in the HTML: `npm run site -- deploy` looks for it (scripts/site/ask.ts). */
function Terms({ isOfficial, since }: { isOfficial: boolean; since: string | undefined }) {
  if (!isOfficial) return <p className="lp-card-text">Whoever runs this site sets the <a href="/terms">Terms of Service</a>.</p>;
  if (since === undefined) return <p className="lp-card-text">How you may use this site stands in our <a href="/terms">Terms of Service</a>.</p>;
  return (
    <p className="lp-card-text" data-agreement-since={since}>If you have no account here yet, this button makes one as soon as Discord sends you back: from then on we keep who you are at Discord, and when and from which internet
      address you signed in, as our <a href="/privacy">Privacy Policy</a> says. Before you can use it, we ask you to agree to our <a href="/terms">Terms of Service</a>.</p>
  );
}

export default async function SignIn({ searchParams }: { searchParams: Promise<{ problem?: string | string[] }> }) {
  const player = await whoAsks();
  if (typeof player === "object") redirect("/");
  const { nameSignIn, discord, address, agreementSince } = readSettings(process.env);
  const { problem: named } = await searchParams;
  // `next build` writes "production" in the place of NODE_ENV, and leaves out what can then never be drawn.
  const byName = process.env.NODE_ENV !== "production" && nameSignIn;
  const wrongName = byName && named === "name";
  const deleted = named === DELETED.name;
  const problem = wrongName || deleted ? undefined : sentenceFor(named);
  return (
    <Gate foot={<>What we keep about you stands in our <a href="/privacy">Privacy Policy</a>.</>}>
      <h1>Sign in</h1>
      {player === "away" ? <><Away /><OverlayWaits when="away" /></> : (
        <>
          <Tabs />
          <OverlayWaits when="signed out" />
          {deleted && <Good text={DELETED.text} />}
          {problem && <Alert text={problem} />}
          {discord && (
            <form action="/sign-in/start" method="post">
              <p className="lp-card-text">Sign in to LeafPeek with your Discord account.</p>
              <Terms isOfficial={address === SITE} since={agreementSince} />
              <p className="lp-card-text">You stay signed in for up to 400 days in this browser, or until you sign out.</p>
              <button className="lp-button">Sign in with Discord</button>
            </form>
          )}
          {byName && <ByName wrong={wrongName} />}
        </>
      )}
    </Gate>
  );
}
