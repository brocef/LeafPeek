import { headers } from "next/headers";
import { redirect } from "next/navigation";
import { PROBLEMS } from "../shared/problems.ts";
import { currentPlayer } from "../shared/sign-in.ts";

export default async function Home() {
  const player = await currentPlayer((await headers()).get("cookie"));
  if (player === "nobody") redirect("/sign-in");
  return (
    <main>
      <h1>LeafPeek</h1>
      {player === "away" ? <><p role="alert">{PROBLEMS.database}</p><a href="/">Try again</a></> : <p>{`Signed in as ${player.name}`}</p>}
    </main>
  );
}
