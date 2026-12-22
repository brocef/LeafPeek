// What stands around every page of a signed-in player, and stays while they go from one to another.
import type { ReactNode } from "react";
import { readSettings } from "../../shared/settings.ts";
import { Gate } from "../Gate.tsx";
import { signedIn } from "../player.ts";
import { Live } from "./Live.tsx";
import { Shell } from "./Shell.tsx";

export default async function Layout({ children }: { children: ReactNode }) {
  const player = await signedIn();
  if (player === "away") return <Gate>{children}</Gate>;
  return (
    <>
      <Live address={readSettings(process.env).sessionAddress} />
      {/* Whatever is given here goes to the browser: never the ids of the session or the account. */}
      <Shell name={player.name}>{children}</Shell>
    </>
  );
}
