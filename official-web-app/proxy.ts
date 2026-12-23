// Next.js calls this before it answers a request, and it puts the pages' policy on the answer (shared/policy.ts). It cannot stand in
// next.config.mjs with the other headers, since it holds another random text each time.
import { randomBytes } from "node:crypto";
import { NextResponse, type NextRequest } from "next/server";
import { policyFor } from "./shared/policy.ts";

export function proxy(request: NextRequest): NextResponse {
  const policy = policyFor(randomBytes(18).toString("base64"), process.env.NODE_ENV === "development");
  const headers = new Headers(request.headers);
  headers.set("content-security-policy", policy); // Next.js takes the random text from here, and nowhere else
  const answer = NextResponse.next({ request: { headers } });
  answer.headers.set("content-security-policy", policy);
  return answer;
}

// Everything but the build's own files and the reader's, which have a policy of their own. It must stand here as plain text: Next.js reads it
// at the build, and does not run this file for it.
export const config = { matcher: "/((?!_next/static/|reader/).*)" };
