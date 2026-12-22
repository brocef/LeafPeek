import { headers } from "next/headers";
import { redirect } from "next/navigation";
import { PROBLEMS } from "../shared/problems.ts";
import { readSettings } from "../shared/settings.ts";
import { currentPlayer } from "../shared/sign-in.ts";
import { Live } from "./Live.tsx";

export default async function Home({ searchParams }: { searchParams: Promise<{ problem?: string | string[] }> }) {
  const player = await currentPlayer((await headers()).get("cookie"));
  if (player === "nobody") redirect("/sign-in");
  const away = player === "away";
  const problem = (await searchParams).problem === "still_signed_in" ? PROBLEMS.still_signed_in : away ? PROBLEMS.database : undefined;
  return (
    <main>
      <h1>LeafPeek</h1>
      {problem && <p role="alert">{problem}</p>}
      {away ? <a href="/">Try again</a> : (
        <>
          <Live address={readSettings(process.env).sessionAddress} />
          <p>{`Signed in as ${player.name}`}</p>
          <form action="/sign-out" method="post">
            <button className="lp-button">Sign out</button>
          </form>
          <form action="/sign-out/everywhere" method="post">
            <button className="lp-button">Sign out everywhere</button>
            <p>This ends every sign-in of this account that is open now.</p>
          </form>
        </>
      )}
    </main>
  );
}
