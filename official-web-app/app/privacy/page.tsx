import type { Metadata } from "next";
import { connection } from "next/server";
import { currentOf, ENTRIES, TITLES } from "../../shared/agreement.ts";
import { readSettings, SITE } from "../../shared/settings.ts";
import { Agreement } from "../Agreement.tsx";
import { Contact } from "../Contact.tsx";
import { TextPage } from "../TextPage.tsx";
import { Copy } from "./Copy.tsx";
import { DataHere } from "./DataHere.tsx";
import { PRIVACY } from "./versions.ts";

export const metadata: Metadata = { title: `${TITLES.privacy} · LeafPeek` };

/** What is kept of a player. It asks neither Supabase nor the database, and not who is signed in, so it is there whatever else is away. */
export default async function Privacy() {
  await connection(); // drawn for each request, as every page (app/not-found.tsx), and with the settings of the program that answers
  const { address, contact } = readSettings(process.env);
  const { number } = currentOf(ENTRIES, "privacy");
  return (
    <TextPage title={TITLES.privacy}>
      {address === SITE ? <Agreement text={PRIVACY[number]!({ contact: <Contact contact={contact} />, dataHere: <DataHere /> })} number={number} /> : <Copy contact={contact} />}
      <p>The rules for using this site: <a href="/terms">Terms of Service</a></p>
      <p>Which programs by others LeafPeek uses: <a href="/licences">Licences</a></p>
    </TextPage>
  );
}
