// Next.js calls this before it answers a request. It puts the pages' policy on every answer (shared/policy.ts), and renews the player's sign-in
// when its pass is about to run out (shared/sign-in.ts). The policy cannot stand in next.config.mjs with the other headers, since it holds
// another random text each time.
import { randomBytes } from "node:crypto";
import { NextResponse, type NextRequest } from "next/server";
import { PARTY } from "./shared/party.ts";
import { policyFor } from "./shared/policy.ts";
import { frameOf, readerAnswer } from "./shared/reader-files.ts";
import { renew, UNTIL } from "./shared/sign-in.ts";
import { readerVersion } from "./shared/version.ts";

/** Addresses where no sign-in is renewed: the health check has none, the end of a sign-in sets the cookies itself, and the Privacy Policy, the
 * licences, the Terms of Service and what programs are told must open while Supabase is away. */
const NOT_RENEWED = ["/health", "/sign-in/end", "/privacy", "/licences", "/terms", "/robots.txt", "/llms.txt"];

/** Milliseconds that a request may take; undefined for as long as all others. */
const timeOf = (path: string) => (/^\/party(\/|$)/.test(path) ? PARTY.time : undefined);

/** The file in which a plugin runs, of the version that the page is told to load; none where this site has no reader. The host is that of the settings, and not the one that whoever asks has named. */
function frame(): string | undefined {
  const [version, address] = [readerVersion(), URL.parse(process.env.LEAFPEEK_ADDRESS ?? "")];
  return version && address ? frameOf(address.host, version) : undefined;
}

export async function proxy(request: NextRequest): Promise<NextResponse> {
  const policy = policyFor(randomBytes(18).toString("base64"), process.env.NODE_ENV === "development", process.env.SUPABASE_URL, frame());
  // The address of a file never comes here (the matcher below). So whatever else looks like one of the reader's leads nowhere, and neither does an
  // address with an encoded slash, which would pass the policy of the reader's worker. In Docker the Caddyfile has refused both before.
  const gone = readerAnswer(undefined, { url: request.nextUrl.pathname, headers: {} });
  if (gone) return new NextResponse(null, { status: gone.status, headers: { ...gone.headers, "content-security-policy": policy } });
  const asked = new Headers(request.headers);
  asked.delete(UNTIL); // only `renew` may set it, and not a browser
  const { headers, cookies } = NOT_RENEWED.includes(request.nextUrl.pathname) ? { headers: asked, cookies: [] } : await renew(asked, timeOf(request.nextUrl.pathname));
  headers.set("content-security-policy", policy); // Next.js takes the random text from here, and nowhere else
  const answer = NextResponse.next({ request: { headers } });
  answer.headers.set("content-security-policy", policy);
  for (const cookie of cookies) answer.headers.append("set-cookie", cookie);
  return answer;
}

// Everything but the build's own files and what has the form of a reader's file, which have a policy of their own and need no program of ours. It
// must stand here as plain text, though the form stands in shared/reader-files.ts too: Next.js reads it at the build, and does not run this file for it.
export const config = { matcher: "/((?!_next/static/|reader/[0-9A-Za-z][0-9A-Za-z._-]*/[0-9A-Za-z_-][0-9A-Za-z._-]*$).*)" };
