// What the command asks a new version, past Vercel's protection and as a stranger.
import { createHash } from "node:crypto";
import { existsSync, readdirSync, readFileSync, rmSync } from "node:fs";
import { join } from "node:path";
import { LLMS, ROBOTS } from "../../app/programs.ts";
import { currentOf, type Entries, TITLES, type Which } from "../../shared/agreement.ts";
import { readNews } from "../../shared/news.ts";
import { frameOf, readerAnswer } from "../../shared/reader-files.ts";
import { sinceProblem } from "../../shared/settings.ts";
import { type Named, timeOn } from "./agreement.ts";
import { SITE, type Vercel } from "./tools.ts";

export type Expected = {
  version: string; // the app's
  folder: string; // holds the reader's version
  reader: string | undefined; // the reader's version, when there is one
  since: string | undefined; // from when on accounts are asked to agree
  entries: Entries; // the versions of the two agreements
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

/** What the sign-in page there says of the agreement. Only a page that came whole and names no time says that nobody is asked. */
export function sinceAt(vercel: Vercel, address: string, scratch: string): Named {
  try {
    const { status, body } = ask(vercel, `${address}/sign-in`, scratch);
    const since = timeOn(body.toString());
    if (status !== 200 || (since !== undefined && sinceProblem(since))) return "could not be asked";
    return since === undefined ? "none" : { since };
  } catch {
    return "could not be asked";
  }
}

/** What an official text lacks, by two marks in its HTML and by no words, which a lawyer may change: its number, which a copy's page has not (app/Agreement.tsx), and the link to whom to write to
 * (app/Contact.tsx). */
export function whatATextLacks(which: Which, html: string, entries: Entries): string[] {
  const { number } = currentOf(entries, which);
  return [
    ...(html.includes(` data-version="${number}"`) ? [] : [`/${which} does not show the official site's ${TITLES[which]}, number ${number}.`]),
    ...(/<a href="(mailto:|https:\/\/)[^"]+" data-contact="true">/.test(html) ? [] : [`/${which} does not say whom to write to.`]),
  ];
}

const sum = (content: Buffer) => createHash("sha256").update(content).digest("hex");
/** A header's value, however it is written. Vercel adds "charset=utf-8" to the type of JSON, which is always in it. */
const plain = (value: string | null) => value?.toLowerCase().replaceAll(" ", "").replace(/^application\/json;charset=utf-8$/, "application/json");

/** Asks this address for all that shows whether the version works, and gives a sentence for each thing that is wrong. */
export function whatIsWrong(vercel: Vercel, address: string, scratch: string, { version, folder, reader, since, entries }: Expected): string[] {
  const wrong: string[] = [];
  const get = (path: string, status: number, ...flags: string[]) => {
    const answer = ask(vercel, address + path, scratch, ...flags);
    if (answer.status !== status) wrong.push(`${path} answers ${answer.status}, not ${status}.`);
    return answer;
  };
  get("/health", 200);
  const news = readNews(get("/news", 401, ...NEWS));
  if (news?.version !== version) wrong.push("/news does not name the new version.");
  const signIn = get("/sign-in", 200);
  const page = signIn.headers;
  if (!page.get("content-security-policy")?.includes("frame-ancestors 'none'")) wrong.push("/sign-in comes without its policy.");
  const frame = page.get("content-security-policy")?.split(";").map((rule) => rule.trim()).find((rule) => rule.startsWith("frame-src")); // the one file for plugins, and none without a reader
  if (frame !== (reader && `frame-src ${frameOf(new URL(SITE).host, reader)}`)) wrong.push("The policy of /sign-in does not name this version's file for plugins as the one frame.");
  if (!page.get("cache-control")?.includes("no-store")) wrong.push("/sign-in may be kept by a browser.");
  const named = timeOn(signIn.body.toString());
  if (signIn.status === 200 && named !== since) {
    wrong.push(since === undefined ? `/sign-in asks accounts since ${named} to agree to the terms, and this version should ask nobody.` : `/sign-in does not say that accounts since ${since} are asked to agree to the terms.`);
  }
  for (const which of ["privacy", "terms"] as const) {
    const text = get(`/${which}`, 200);
    if (text.status === 200) wrong.push(...whatATextLacks(which, text.body.toString(), entries));
  }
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
