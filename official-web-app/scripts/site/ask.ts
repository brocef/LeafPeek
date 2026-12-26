// What the command asks a new version, past Vercel's protection and as a stranger.
import { createHash } from "node:crypto";
import { existsSync, readdirSync, readFileSync, rmSync } from "node:fs";
import { join } from "node:path";
import { LLMS, ROBOTS } from "../../app/programs.ts";
import { readNews } from "../../shared/news.ts";
import { readerAnswer } from "../../shared/reader-files.ts";
import { SITE, type Vercel } from "./tools.ts";

export type Expected = {
  version: string; // the app's
  folder: string; // holds the reader's version
  reader: string | undefined; // the reader's version, when there is one
};

type Answer = { status: number; headers: Headers; body: Buffer };

/** One request that Vercel lets through. The secret for that is known to `vercel curl` alone, so nothing that it says is shown. */
function ask(vercel: Vercel, address: string, scratch: string, ...flags: string[]): Answer {
  const [head, body] = [join(scratch, "head"), join(scratch, "body")];
  rmSync(body, { force: true }); // curl writes no file for an empty body
  vercel(["curl", address, "--silent", "--path-as-is", "--max-time", "60", "--dump-header", head, "--output", body, ...flags], { silent: true });
  // An answer can come after others, such as "100 Continue". The last one counts.
  const [first = "", ...lines] = readFileSync(head, "utf8").trim().split(/\r?\n\r?\n/).at(-1)!.split(/\r?\n/);
  const headers = new Headers(lines.map((line) => [line.slice(0, line.indexOf(":")), line.slice(line.indexOf(":") + 1).trim()] as [string, string]));
  return { status: Number(first.split(" ")[1]), headers, body: existsSync(body) ? readFileSync(body) : Buffer.alloc(0) };
}

/** As a page asks, with a body of length 0. Without `--data` curl would name no length, which the firewall's rule on bodies refuses (firewall.ts). */
const NEWS = ["--request", "POST", "--header", `Origin: ${SITE}`, "--data", ""];

/** The app's version that this address has, or nothing. */
export const versionAt = (vercel: Vercel, address: string, scratch: string): string | undefined =>
  readNews(ask(vercel, `${address}/news`, scratch, ...NEWS))?.version;

const sum = (content: Buffer) => createHash("sha256").update(content).digest("hex");
/** A header's value, however it is written. Vercel adds "charset=utf-8" to the type of JSON, which is always in it. */
const plain = (value: string | null) => value?.toLowerCase().replaceAll(" ", "").replace(/^application\/json;charset=utf-8$/, "application/json");

/** Asks this address for all that shows whether the version works, and gives a sentence for each thing that is wrong. */
export function whatIsWrong(vercel: Vercel, address: string, scratch: string, { version, folder, reader }: Expected): string[] {
  const wrong: string[] = [];
  const get = (path: string, status: number, ...flags: string[]) => {
    const answer = ask(vercel, address + path, scratch, ...flags);
    if (answer.status !== status) wrong.push(`${path} answers ${answer.status}, not ${status}.`);
    return answer;
  };
  get("/health", 200);
  const news = readNews(get("/news", 401, ...NEWS));
  if (news?.version !== version) wrong.push("/news does not name the new version.");
  const page = get("/sign-in", 200).headers;
  if (!page.get("content-security-policy")?.includes("frame-ancestors 'none'")) wrong.push("/sign-in comes without its policy.");
  if (!page.get("cache-control")?.includes("no-store")) wrong.push("/sign-in may be kept by a browser.");
  const notice = get("/privacy", 200);
  if (!/Write to <a href="(mailto:|https:\/\/)[^"]+">/.test(notice.body.toString())) wrong.push("/privacy does not say whom to write to.");
  const terms = get("/terms", 200);
  if (terms.status === 200 && !/asks us first: <a href="(mailto:|https:\/\/)[^"]+">/.test(terms.body.toString())) wrong.push("/terms does not show the official site's terms, with whom to ask.");
  const robots = get("/robots.txt", 200);
  if (robots.status === 200 && robots.body.toString() !== ROBOTS) wrong.push("/robots.txt is not the official site's.");
  const llms = get("/llms.txt", 200);
  if (llms.status === 200 && llms.body.toString() !== LLMS) wrong.push("/llms.txt is not the official site's.");
  // A form that nobody is signed in for. Vercel may hand a body on without its length, and app/only-ours.ts or app/form.ts could then refuse it.
  const form = get("/sign-out", 303, "--header", `Origin: ${SITE}`, "--data", "account=x");
  if (form.status === 303 && URL.parse(form.headers.get("location") ?? "", SITE)?.pathname !== "/sign-in") wrong.push("/sign-out does not lead to the sign-in page.");

  for (const name of reader ? readdirSync(join(folder, reader)) : []) {
    const path = `/reader/${reader}/${name}`;
    const expected = readerAnswer(folder, { url: path, headers: { host: new URL(SITE).host } })!;
    const { status, headers, body } = get(path, expected.status);
    if (!expected.file || status !== expected.status) continue;
    for (const [header, value] of Object.entries(expected.headers)) {
      if (header !== "etag" && plain(headers.get(header)) !== plain(value)) wrong.push(`${path} has another ${header} than it should.`);
    }
    if (sum(body) !== sum(readFileSync(expected.file))) wrong.push(`${path} is not the file that was built.`);
  }
  get("/reader/x%2f..%2fnews", 404);
  return wrong;
}

/** Asks this address as somebody whom Vercel does not know, and gives a sentence for each path that shows anything but Vercel's own refusal, or its
 * own word that no version is there yet. */
export async function whatAStrangerGets(send: typeof fetch, address: string, { reader }: Pick<Expected, "reader">): Promise<string[]> {
  const got: string[] = [];
  for (const path of ["/", "/sign-in", "/health", ...(reader ? [`/reader/${reader}/worker.js`] : [])]) {
    try {
      const { status, headers, body } = await send(address + path, { redirect: "manual", signal: AbortSignal.timeout(30_000) });
      await body?.cancel();
      const toVercel = status >= 300 && status < 400 && URL.parse(headers.get("location") ?? "")?.origin === "https://vercel.com";
      const isNothingThere = status === 404 && headers.get("x-vercel-error") === "DEPLOYMENT_NOT_FOUND";
      if (!(status === 401 || status === 403 || toVercel || isNothingThere) || headers.has("leafpeek-news")) got.push(`A stranger gets an answer (${status}) at ${address}${path}.`);
    } catch {
      got.push(`Whether a stranger gets anything at ${address}${path} could not be seen: there was no answer.`);
    }
  }
  return got;
}
