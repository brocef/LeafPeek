// Reading what a form of ours sends.

const LONGEST = 1000; // bytes

/** The fields of a short form, or the refusal of anything else: another type, a long one, one that does not say how long it is, and one
 * whose connection is cut off. It never throws: Next.js would print the error with its stack, and anybody can cut a connection. */
export async function readForm(request: Request): Promise<URLSearchParams | Response> {
  const { headers } = request;
  if (headers.get("content-type")?.split(";")[0]!.trim().toLowerCase() !== "application/x-www-form-urlencoded") return new Response(null, { status: 415 });
  const length = headers.get("content-length");
  if (length === null || Number(length) > LONGEST) return new Response(null, { status: 413 });
  const text = await request.text().catch(() => undefined);
  return text === undefined ? new Response(null, { status: 400 }) : new URLSearchParams(text);
}
