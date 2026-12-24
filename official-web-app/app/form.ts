// Reading what a page of ours sends.

/** A body of this type, or the refusal of anything else: another type, a long one, also when it does not say how long it is, and one whose connection is cut off. It reads no further than it may, and never throws:
 * Next.js would print the error with its stack, and anybody can cut a connection.
 * @param longest bytes that it may have */
export async function readBody({ headers, body }: Request, type: string, longest: number): Promise<Buffer | Response> {
  if (headers.get("content-type")?.split(";")[0]!.trim().toLowerCase() !== type) return new Response(null, { status: 415 });
  const tooLong = () => new Response(null, { status: 413 });
  if (Number(headers.get("content-length")) > longest) return tooLong();
  try {
    const parts: Uint8Array[] = [];
    let length = 0;
    for await (const part of body ?? []) {
      length += part.length;
      if (length > longest) return tooLong();
      parts.push(part);
    }
    return Buffer.concat(parts);
  } catch {
    return new Response(null, { status: 400 });
  }
}

/** The fields of a short form, or the refusal of anything else. */
export async function readForm(request: Request, longest = 1000): Promise<URLSearchParams | Response> {
  const body = await readBody(request, "application/x-www-form-urlencoded", longest);
  return body instanceof Response ? body : new URLSearchParams(body.toString());
}
