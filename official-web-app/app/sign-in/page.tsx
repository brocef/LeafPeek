import { LookProvider, Parts, read, readLook } from "@leafpeek/web";
import look from "@leafpeek/web/look.json";
import { headers } from "next/headers";
import { redirect } from "next/navigation";
import { PROBLEMS, sentenceFor } from "../../shared/problems.ts";
import { readSettings } from "../../shared/settings.ts";
import { currentPlayer } from "../../shared/sign-in.ts";
import { ByName } from "./ByName.tsx";

const panel = [{ type: "row", pieces: [{ text: "Sign in to LeafPeek with your Discord account." }] }];

export default async function SignIn({ searchParams }: { searchParams: Promise<{ problem?: string | string[] }> }) {
  const player = await currentPlayer((await headers()).get("cookie"));
  if (typeof player === "object") redirect("/");
  const { nameSignIn, discordId } = readSettings(process.env);
  const { problem: named } = await searchParams;
  // `next build` writes "production" in the place of NODE_ENV, and leaves out what can then never be drawn.
  const byName = process.env.NODE_ENV !== "production" && nameSignIn;
  const wrongName = byName && named === "name";
  const problem = player === "away" ? PROBLEMS.database : wrongName ? undefined : sentenceFor(named);
  return (
    <main>
      <h1>LeafPeek</h1>
      {discordId && (
        <LookProvider look={readLook(look)}>
          <Parts plugin="server" parts={read({ panel }).panel} />
        </LookProvider>
      )}
      {problem && <p role="alert">{problem}</p>}
      {player === "away" ? <a href="/sign-in">Try again</a> : (
        <>
          {discordId && (
            <form action="/sign-in/start" method="post">
              <button className="lp-button">Sign in with Discord</button>
            </form>
          )}
          {byName && <ByName wrong={wrongName} />}
        </>
      )}
    </main>
  );
}
