// What is answered under /reader/<version>/, where a player's browser gets the reader's files. With `npm run dev` and in the browser tests this
// file does it. For players others do, by the same rules:
// - in Docker the Caddyfile, which has them a second time: change both together. test/container/compose.test.ts compares the two.
// - on Vercel the files lie in public/reader/ and Vercel gives them out. next.config.mjs takes their headers from rulesFor() here, and proxy.ts
//   refuses the odd addresses. test/two-builds/site.test.ts compares.
import { readdirSync, statSync, type Stats } from "node:fs";
import { join, posix } from "node:path";

/** What a version's folder is named, and what a file in it is. Nothing else is given out. */
const VERSION = "[0-9A-Za-z][0-9A-Za-z._-]*";
const FILE = "[0-9A-Za-z_-][0-9A-Za-z._-]*";
const ADDRESS = new RegExp(`^/reader/(${VERSION})/(${FILE})$`);

export const isVersion = (name: string): boolean => new RegExp(`^${VERSION}$`).test(name);
export const isFile = (name: string): boolean => new RegExp(`^${FILE}$`).test(name);

/** Whether players get a file with this name. One that ends in .br is only the compressed form of another, which the Caddyfile picks by itself. */
const isGivenOut = (name: string) => isFile(name) && !name.endsWith(".br");

/** The versions that a folder holds: its folders with such a name, in order. */
export const versionsIn = (folder: string): string[] =>
  readdirSync(folder, { withFileTypes: true }).filter((entry) => entry.isDirectory() && isVersion(entry.name)).map(({ name }) => name).sort();

/** Whether this is a reader for development, which players never get. Its version says so before the checksum. */
export const isForDevelopment = (version: string): boolean => /-development-[0-9a-f]{12}$/.test(version);

/** The version of one kind that was made last in this folder, or nothing. The folder need not be there.
 * @param development the kind: for development, or else for players */
export function latestIn(folder: string, development = false): string | undefined {
  if (!look(folder)?.isDirectory()) return undefined;
  return versionsIn(folder).filter((name) => isForDevelopment(name) === development).map((name) => ({ name, made: look(join(folder, name))?.mtimeMs ?? 0 })).sort((a, b) => b.made - a.made)[0]?.name;
}

/** The one file of a version that a page shows in a frame: a plugin runs in it, shut in (docs/browser-reader.md of the repository, "How a plugin is shut in"). */
export const FRAME = "plugin-frame.html";

/** Its address, as the pages' own policy names it (policy.ts). */
export const frameOf = (host: string, version: string): string => `${host}/reader/${version}/${FRAME}`;

/** What a file of the reader may do.
 *
 * Its worker may load and run its own version's files, and nothing else. The host stands there because `'self'` cannot be narrowed to a folder. An address without `wss:` allows no WebSocket.
 *
 * A plugin's frame has another policy **in the place of** that one, since a browser holds to both when it gets two. It may run the script that stands in it, code that it is handed as text, and WebAssembly, which a plugin's database needs. It may connect to nothing.
 * The file itself holds the checksum of its one script, and the browser holds to that too. The checksum does not stand here: Caddy cannot work it out, and a volume can hold two versions with different ones. */
export const policyOf = (host: string, version: string, name = "worker.js"): string =>
  name === FRAME ? "default-src 'none'; script-src 'unsafe-inline' blob: 'wasm-unsafe-eval'; worker-src blob:; frame-ancestors 'self'; sandbox allow-scripts"
    : `default-src 'none'; script-src ${host}/reader/${version}/ 'wasm-unsafe-eval'; connect-src ${host}/reader/${version}/`;

/** A worker and a frame have the policy that their file came with. So the browser asks each time for these, and a new policy reaches them with the 304 too. */
const ASKED_FOR = ["worker.js", FRAME];

/** The types that Caddy names, for what a version may hold. A file with another ending gets none from this file, though Caddy may know one. */
const TYPES = new Map(Object.entries({
  css: "text/css; charset=utf-8", gz: "application/gzip", html: "text/html; charset=utf-8", js: "text/javascript; charset=utf-8", json: "application/json",
  mjs: "text/javascript; charset=utf-8", png: "image/png", so: "application/octet-stream", tar: "application/x-tar", txt: "text/plain; charset=utf-8",
  wasm: "application/wasm", zip: "application/zip",
}));

/** The headers of a file that is there. */
const headersOf = (host: string, version: string, name: string): Record<string, string> => {
  const type = TYPES.get(name.split(".").slice(1).at(-1)?.toLowerCase() ?? "");
  return {
    "cache-control": ASKED_FOR.includes(name) ? "no-cache" : "public, max-age=31536000, immutable",
    "content-security-policy": policyOf(host, version, name),
    "x-content-type-options": "nosniff",
    ...(type && { "content-type": type }),
  };
};

/** The address of a file as next.config.mjs has to leave it out of the rule for all pages. */
export const FORM = `reader/${VERSION}/${FILE}$`;

/** A rule of next.config.mjs for each file in this folder, which need not be there. One rule for the whole folder would also let a browser keep a
 * 404 for a year. A file whose type nobody here knows gets the one that says nothing, so that no type rests on the list of another program.
 * @param address the site's own, for the policy. The rules are made at the build, when nobody has asked yet */
export function rulesFor(folder: string, address: string | undefined): { source: string; headers: { key: string; value: string }[] }[] {
  if (!look(folder)) return [];
  const files = versionsIn(folder).flatMap((version) => readdirSync(join(folder, version), { withFileTypes: true })
    .filter((entry) => entry.isFile() && isGivenOut(entry.name)).map(({ name }) => [version, name] as const));
  if (files.length === 0) return [];
  if (!address) throw new Error("With files in public/reader/ the build needs LEAFPEEK_ADDRESS, the site's address, for the policy of the reader's worker.");
  const { host } = new URL(address);
  return files.sort().map(([version, name]) => ({
    source: `/reader/${version}/${name}`,
    headers: Object.entries({ "content-type": "application/octet-stream", ...headersOf(host, version, name) }).map(([key, value]) => ({ key, value })),
  }));
}

/** A request, as Node gives it: its address is as it was sent. */
export type Asked = { method?: string; url?: string; headers: { host?: string; "if-none-match"?: string } };

/** An answer; `file` is the path of what it holds. */
export type Answer = { status: 200 | 304 | 404; headers: Record<string, string>; file?: string };

const GONE: Answer = { status: 404, headers: { "cache-control": "no-store" } }; // else a browser may keep a 404, also after the file is there

/** The path as Caddy and other programs may read it: `%2f` is a slash, `..` goes up, and capitals are small letters. */
const readLoosely = (path: string) => posix.normalize(path.replace(/%([0-9a-f]{2})/gi, (_, code) => String.fromCharCode(parseInt(code, 16)))).toLowerCase();

/** What is at this path, or nothing. As for Caddy, any error means that no file is there: a name can also be too long for the system. */
function look(path: string): Stats | undefined {
  try {
    return statSync(path);
  } catch {
    return undefined;
  }
}

/** The answer to a request that the proxy never hands on, or nothing when the request is for Next.js.
 * @param folder holds the versions; without one there is no file */
export function readerAnswer(folder: string | undefined, { method = "GET", url = "/", headers }: Asked): Answer | undefined {
  const path = url.split("?")[0]!;
  // An encoded slash would pass the browser's policy, which does not read it as one. No address of the app holds one, so none is let in anywhere.
  if (/%2f|%5c/i.test(path)) return GONE;
  if (!/^\/reader\//i.test(path) && !readLoosely(path).startsWith("/reader/")) return undefined;
  const [, version, name] = path.match(ADDRESS) ?? [];
  if (!folder || !version || !name || !isGivenOut(name) || !["GET", "HEAD"].includes(method)) return GONE;
  const file = join(folder, version, name);
  const found = look(file);
  if (!found?.isFile()) return GONE;
  const etag = `"${found.mtimeMs.toString(36)}-${found.size.toString(36)}"`;
  const answer = { ...headersOf(headers.host ?? "", version, name), etag };
  return headers["if-none-match"] === etag ? { status: 304, headers: answer } : { status: 200, headers: answer, file };
}
