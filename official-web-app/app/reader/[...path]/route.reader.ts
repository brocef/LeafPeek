// The reader's files with `npm run dev`, and the address at which LeafPeek for development hands over what is to be saved. For players the proxy gives the files out, from files that were compressed beforehand (Caddyfile),
// and there is no such address. The ending of this file's name keeps it out of every build: only `next dev` takes it for a route (next.config.mjs).
import { readFile } from "node:fs/promises";
import { collected } from "../../../shared/keeper.ts";
import { log } from "../../../shared/log.ts";
import { readerAnswer } from "../../../shared/reader-files.ts";
import { isForResults, NAME, PLACE, REFUSED, runOf, shared } from "../../../shared/results.ts";

const said = (status: number, text: string, type = "text/plain; charset=utf-8") => new Response(text, { status, headers: { "cache-control": "no-store", "content-type": type, "x-content-type-options": "nosniff" } });

export async function GET({ method, url, headers }: Request): Promise<Response> {
  const path = url.replace(/^\w+:\/\/[^/]*/, ""), run = runOf();
  if (run && isForResults(path)) {
    const why = headers.get(REFUSED) ?? (headers.get("sec-fetch-site") === "same-origin" ? undefined : "another page asked");
    return why === undefined ? said(200, run.secret) : said(403, why);
  }
  const { status, headers: ours, file } = readerAnswer(process.env.LEAFPEEK_READER, {
    method, url: path, headers: { host: headers.get("host") ?? undefined, "if-none-match": headers.get("if-none-match") ?? undefined },
  })!;
  return new Response(file ? await readFile(file) : null, { status, headers: ours });
}

/** Has one request of the Development plugin saved. app/only-ours.ts has let it in and has given it a place, without which nothing is taken. */
export async function POST(request: Request): Promise<Response> {
  const run = runOf(), place = shared().places.get(request.headers.get(PLACE) ?? "");
  if (!run || !place || !isForResults(new URL(request.url).pathname)) return said(404, "");
  const answer = await collected(run, place, request.headers.get(NAME)!, new Uint8Array(await request.arrayBuffer()));
  const { answers = [], failed, wrong } = JSON.parse(answer) as { answers?: { type?: string; status?: string }[]; failed?: string; wrong?: string };
  const outcome = failed || wrong ? "failed" : answers.find(({ type }) => type === "collected")?.status;
  if (outcome) log("development mode was asked to save something", { outcome });
  return said(200, answer, "application/json");
}
