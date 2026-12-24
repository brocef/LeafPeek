// Reading what a form of ours sends.

/** The text of a body, or undefined when it is longer than so many bytes. It reads no further than that. */
async function shortText(body: Request["body"], longest: number): Promise<string | undefined> {
  const parts: Uint8Array[] = [];
  let length = 0;
  for await (const part of body ?? []) {
    length += part.length;
    if (length > longest) return undefined;
    parts.push(part);
  }
  return Buffer.concat(parts).toString();
}

/** The fields of a short form, or the refusal of anything else: another type, a long one, also when it does not say how long it is, and one
 * whose connection is cut off. It never throws: Next.js would print the error with its stack, and anybody can cut a connection.
 * @param longest bytes that it may have */
export async function readForm(request: Request, longest = 1000): Promise<URLSearchParams | Response> {
  const { headers } = request;
  if (headers.get("content-type")?.split(";")[0]!.trim().toLowerCase() !== "application/x-www-form-urlencoded") return new Response(null, { status: 415 });
  if (Number(headers.get("content-length")) > longest) return new Response(null, { status: 413 });
  try {
    const text = await shortText(request.body, longest);
    return text === undefined ? new Response(null, { status: 413 }) : new URLSearchParams(text);
  } catch {
    return new Response(null, { status: 400 });
  }
}
