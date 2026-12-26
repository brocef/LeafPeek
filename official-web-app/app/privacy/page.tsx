import type { Metadata } from "next";
import { connection } from "next/server";
import { readSettings, SITE } from "../../shared/settings.ts";
import { Agreement } from "../Agreement.tsx";
import { TextPage } from "../TextPage.tsx";
import { Copy } from "./Copy.tsx";
import { privacy } from "./official.tsx";

export const metadata: Metadata = { title: "Privacy · LeafPeek" };

/** What is kept of a player. It asks neither Supabase nor the database, and not who is signed in, so it is there whatever else is away. */
export default async function Privacy() {
  await connection(); // drawn for each request, as every page (app/not-found.tsx), and with the settings of the program that answers
  const { address, contact } = readSettings(process.env);
  return (
    <TextPage title="Privacy">
      {address === SITE ? <Agreement text={privacy(contact)} /> : <Copy contact={contact} />}
      <p>The rules for using this site: <a href="/terms">Terms of use</a></p>
      <p>Which programs by others LeafPeek uses: <a href="/licences">Licences</a></p>
    </TextPage>
  );
}
