// Next.js runs this before our pages and addresses.
import { NextResponse, type NextRequest } from "next/server";
import { renew } from "./shared/sign-in.ts";

export async function proxy(request: NextRequest): Promise<NextResponse> {
  const { headers, cookies } = await renew(request.headers);
  const answer = NextResponse.next({ request: { headers } });
  for (const cookie of cookies) answer.headers.append("set-cookie", cookie);
  return answer;
}

/** All but the built files, the reader's, the health check, and the end of a sign-in, which sets the cookies itself. */
export const config = { matcher: "/((?!_next/|reader/|health$|sign-in/end$).*)" };
