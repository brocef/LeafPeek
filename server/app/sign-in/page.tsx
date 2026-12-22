import { LookProvider, Parts, read, readLook } from "@leafpeek/web";
import look from "@leafpeek/web/look.json";
import { headers } from "next/headers";
import { redirect } from "next/navigation";
import { PROBLEMS, sentenceFor } from "../../shared/problems.ts";
import { currentPlayer } from "../../shared/sign-in.ts";

const panel = [{ type: "row", pieces: [{ text: "Sign in to this LeafPeek server with your Discord account." }] }];

export default async function SignIn({ searchParams }: { searchParams: Promise<{ problem?: string | string[] }> }) {
  const player = await currentPlayer((await headers()).get("cookie"));
  if (typeof player === "object") redirect("/");
  const problem = player === "away" ? PROBLEMS.database : sentenceFor((await searchParams).problem);
  return (
    <main>
      <h1>LeafPeek</h1>
      <LookProvider look={readLook(look)}>
        <Parts plugin="server" parts={read({ panel }).panel} />
      </LookProvider>
      {problem && <p role="alert">{problem}</p>}
      {player === "away" ? <a href="/sign-in">Try again</a> : (
        <form action="/sign-in/start" method="post">
          <button className="lp-button">Sign in with Discord</button>
        </form>
      )}
    </main>
  );
}
