// Reading what a form of ours sends.

const LONGEST = 1000; // bytes

/** The fields of a short form, or the refusal of anything else: another type, a long one, and one that does not say how long it is. */
export async function readForm(request: Request): Promise<URLSearchParams | Response> {
  const { headers } = request;
  if (headers.get("content-type")?.split(";")[0]!.trim().toLowerCase() !== "application/x-www-form-urlencoded") return new Response(null, { status: 415 });
  const length = headers.get("content-length");
  if (length === null || Number(length) > LONGEST) return new Response(null, { status: 413 });
  return new URLSearchParams(await request.text());
}
