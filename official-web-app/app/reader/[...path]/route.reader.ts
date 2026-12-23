// The reader's files with `npm run dev`. For players the proxy gives them out, from files that were compressed beforehand (Caddyfile). The
// ending of this file's name keeps it out of every build: only `next dev` takes it for a route (next.config.mjs).
import { readFile } from "node:fs/promises";
import { readerAnswer } from "../../../shared/reader-files.ts";

export async function GET({ method, url, headers }: Request): Promise<Response> {
  const { status, headers: ours, file } = readerAnswer(process.env.LEAFPEEK_READER, {
    method, url: url.replace(/^\w+:\/\/[^/]*/, ""), headers: { host: headers.get("host") ?? undefined, "if-none-match": headers.get("if-none-match") ?? undefined },
  })!;
  return new Response(file ? await readFile(file) : null, { status, headers: ours });
}
