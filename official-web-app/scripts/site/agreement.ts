// From when on new accounts are asked to agree to the terms at the official site, and what must be true before a version goes online with that (docs/official-site.md, "Asking players to agree").
import { currentOf, type Entries, TITLES, type Which } from "../../shared/agreement.ts";
import { sinceProblem } from "../../shared/settings.ts";
import { SITE } from "./tools.ts";

/** An account that was made at this time or later is asked, such as "2027-01-10T18:00:00Z". Nobody is asked while it is undefined. **Never move it to a later time:** who came in between would not be asked. */
export const SINCE: string | undefined = undefined;

/** Why no version may go up with this time and these texts, each as a sentence. */
export function whatStandsAgainst(since: string | undefined, entries: Entries, now = Date.now()): string[] {
  if (since === undefined) return [];
  const wrong = sinceProblem(since);
  if (wrong) return [`SINCE in scripts/site/agreement.ts ${wrong}`];
  return [
    ...(Date.parse(since) > now ? [`SINCE in scripts/site/agreement.ts is ${since}, which is still to come. Take a time that has passed: else whoever signs in before it is not asked.`] : []),
    ...(Object.keys(TITLES) as Which[]).filter((which) => currentOf(entries, which).number === 0)
      .map((which) => `The ${TITLES[which]} has number 0 in shared/agreement.ts, whose words may change freely. Nobody can be asked to agree to that. Give the approved text number 1 first, or set SINCE to undefined.`),
  ];
}

/** The time that this sign-in page names, as app/sign-in/page.tsx writes it. */
export const timeOn = (html: string): string | undefined => html.match(/ data-agreement-since="([^"]*)"/)?.[1];

/** What a site says of the agreement: the time from which on it asks, that it names none, or that it could not be asked. */
export type Named = { since: string } | "none" | "could not be asked";

/** Holds the new time against that of the version which is online: what stops the new one, and what is only to be looked at. */
export function comparedWith(online: Named, since: string | undefined): { stops: string[]; notes: string[] } {
  if (online === "could not be asked") return { stops: [], notes: [`${SITE}/sign-in could not be asked since when accounts are asked to agree. Look yourself that SINCE in scripts/site/agreement.ts is not later than it was: Git's history has the last one.`] };
  if (online === "none") return { stops: [], notes: [] };
  if (since === undefined) return { stops: [], notes: [`${SITE} asks accounts since ${online.since} to agree to the terms, and the new version asks nobody.`] };
  return { stops: Date.parse(since) > Date.parse(online.since) ? [`SINCE in scripts/site/agreement.ts is ${since}, later than ${online.since}, which ${SITE} has now. Accounts made in between would not be asked. Set it to ${online.since}, or to an earlier time.`] : [], notes: [] };
}
