// Next.js calls this before it answers a request. It puts the pages' policy on every answer (shared/policy.ts), and renews the player's sign-in
// when its pass is about to run out (shared/sign-in.ts). The policy cannot stand in next.config.mjs with the other headers, since it holds
// another random text each time.
import { randomBytes } from "node:crypto";
import { NextResponse, type NextRequest } from "next/server";
import { policyFor } from "./shared/policy.ts";
import { renew } from "./shared/sign-in.ts";

/** Addresses where no sign-in is renewed: the health check has none, and the end of a sign-in sets the cookies itself. */
const NOT_RENEWED = ["/health", "/sign-in/end"];

export async function proxy(request: NextRequest): Promise<NextResponse> {
  const policy = policyFor(randomBytes(18).toString("base64"), process.env.NODE_ENV === "development");
  const { headers, cookies } = NOT_RENEWED.includes(request.nextUrl.pathname) ? { headers: new Headers(request.headers), cookies: [] } : await renew(request.headers);
  headers.set("content-security-policy", policy); // Next.js takes the random text from here, and nowhere else
  const answer = NextResponse.next({ request: { headers } });
  answer.headers.set("content-security-policy", policy);
  for (const cookie of cookies) answer.headers.append("set-cookie", cookie);
  return answer;
}

// Everything but the build's own files and the reader's, which have a policy of their own. It must stand here as plain text: Next.js reads it
// at the build, and does not run this file for it.
export const config = { matcher: "/((?!_next/static/|reader/).*)" };
