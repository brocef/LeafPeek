// The app's version. An open page learns by it that the site has another one than the page itself. It is made of what a player's browser
// gets, so building the same source again gives the same version, and a change that only the server's own answers show gives no other.
import { createHash } from "node:crypto";
import { readdirSync, readFileSync } from "node:fs";
import { join, relative, sep } from "node:path";
import { policyFor } from "./policy.ts";
import { FRAME, frameOf, policyOf, versionsIn } from "./reader-files.ts";

/** The version of this running app. container/start.ts works it out; with `npm run dev` there is none. */
export const ourVersion = (): string => process.env.LEAFPEEK_VERSION || "development";

/** The version of the reader's files that a page is to load, or null when this site has none. container/start.ts and scripts/dev.ts say it. */
export const readerVersion = (): string | null => process.env.LEAFPEEK_READER_VERSION || null;

/** LeafPeek's own version, as `0.2.0`: the reader's without what tools/build-reader.mjs puts after it: the checksum, and the word for one for development. Null when this site has no reader. */
export const leafpeekVersion = (): string | null => /^(.+?)(?:-development)?-[0-9a-f]{12}$/.exec(readerVersion() ?? "")?.[1] ?? null;

/** The version of a build: the first 12 characters of a checksum over the browser's files, the pages' headers and policy, and the reader's version and policies.
 * @param build the folder `.next`
 * @param reader the folder that holds the reader's version, or nothing yet: `reader` in Docker, `public/reader` for the site on Vercel */
export function versionOf(build: string, reader: string): string {
  const random = readFileSync(join(build, "BUILD_ID"), "utf8").trim(); // another at each build, and the name of a folder with three small files
  const files = readdirSync(join(build, "static"), { recursive: true, withFileTypes: true }).filter((entry) => entry.isFile())
    .map((entry) => relative(join(build, "static"), join(entry.parentPath, entry.name)).split(sep).join("/"))
    .filter((name) => !name.startsWith(`${random}/`)).sort();
  const sum = (content: Buffer) => createHash("sha256").update(content).digest("hex");
  // Without the rules for the reader's files, which only the site on Vercel has: its version and its policies are counted by themselves.
  const headers = JSON.parse(readFileSync(join(build, "routes-manifest.json"), "utf8")).headers.filter(({ source }: { source: string }) => !source.startsWith("/reader/"));
  // Fixed words stand in the policies for what differs from site to site.
  const whole = JSON.stringify([files.map((name) => [name, sum(readFileSync(join(build, "static", name)))]), headers, policyFor("once", false, "https://supabase", frameOf("host", "version")), versionsIn(reader),
    policyOf("host", "version"), policyOf("host", "version", FRAME)]);
  return sum(Buffer.from(whole)).slice(0, 12);
}
