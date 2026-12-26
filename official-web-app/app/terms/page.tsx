import type { Metadata } from "next";
import { connection } from "next/server";
import { readSettings, SITE } from "../../shared/settings.ts";
import { TextPage } from "../TextPage.tsx";
import { Terms } from "./Terms.tsx";

export const metadata: Metadata = { title: "Terms of use · LeafPeek" };

/** The rules for using this site. As the privacy notice, it asks neither Supabase nor the database, and not who is signed in. */
export default async function TermsOfUse() {
  await connection(); // drawn for each request, as every page (app/not-found.tsx), and with the settings of the program that answers
  const { address, contact } = readSettings(process.env);
  return (
    <TextPage title="Terms of use">
      <Terms official={address === SITE} contact={contact} />
      <p>What this site keeps about you: <a href="/privacy">Privacy</a></p>
    </TextPage>
  );
}
