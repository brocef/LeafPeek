// The answers of the routes: none has a page of its own.
import type { Step } from "../shared/sign-in.ts";

/** Sends the browser on, with a GET. */
export function sendTo({ to, cookies }: Step): Response {
  const headers = new Headers({ location: to });
  for (const cookie of cookies) headers.append("set-cookie", cookie);
  return new Response(null, { status: 303, headers });
}
