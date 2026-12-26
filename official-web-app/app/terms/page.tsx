import type { Metadata } from "next";
import { connection } from "next/server";
import { currentOf, ENTRIES, TITLES } from "../../shared/agreement.ts";
import { readSettings, SITE } from "../../shared/settings.ts";
import { Agreement } from "../Agreement.tsx";
import { Contact } from "../Contact.tsx";
import { TextPage } from "../TextPage.tsx";
import { TERMS } from "./versions.ts";

export const metadata: Metadata = { title: `${TITLES.terms} · LeafPeek` };

/** What stands there on a copy that somebody else runs: its rules are not ours to set. */
const Copy = ({ contact }: { contact: string | undefined }) => (
  <p>This copy of LeafPeek is not run by LeafPeek&apos;s makers. Whoever runs it sets the rules for using it. To learn them, ask <Contact contact={contact} />.</p>
);

/** The rules for using this site. As the Privacy Policy, it asks neither Supabase nor the database, and not who is signed in. */
export default async function TermsOfService() {
  await connection(); // drawn for each request, as every page (app/not-found.tsx), and with the settings of the program that answers
  const { address, contact } = readSettings(process.env);
  const { number } = currentOf(ENTRIES, "terms");
  return (
    <TextPage title={TITLES.terms}>
      {address === SITE ? <Agreement text={TERMS[number]!({ contact: <Contact contact={contact} />, dataHere: null })} number={number} /> : <Copy contact={contact} />}
      <p>What this site keeps about you: <a href="/privacy">Privacy Policy</a></p>
    </TextPage>
  );
}
