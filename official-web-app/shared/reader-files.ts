// What is answered under /reader/<version>/, where a player's browser gets the reader's files. For players the proxy does this, by the same
// rules in the Caddyfile. This file does it with `npm run dev` and in the browser tests, and test/container/compose.test.ts compares the two:
// change both together.
import { readdirSync, statSync, type Stats } from "node:fs";
import { join, posix } from "node:path";

/** What a version's folder is named, and what a file in it is. Nothing else is given out. */
const VERSION = "[0-9A-Za-z][0-9A-Za-z._-]*";
const FILE = "[0-9A-Za-z_-][0-9A-Za-z._-]*";
const ADDRESS = new RegExp(`^/reader/(${VERSION})/(${FILE})$`);

export const isVersion = (name: string): boolean => new RegExp(`^${VERSION}$`).test(name);
export const isFile = (name: string): boolean => new RegExp(`^${FILE}$`).test(name);

/** The versions that a folder holds: its folders with such a name, in order. */
export const versionsIn = (folder: string): string[] =>
  readdirSync(folder, { withFileTypes: true }).filter((entry) => entry.isDirectory() && isVersion(entry.name)).map(({ name }) => name).sort();

/** The version that was made last in this folder, or nothing. The folder need not be there. */
export function latestIn(folder: string): string | undefined {
  if (!look(folder)?.isDirectory()) return undefined;
  return versionsIn(folder).map((name) => ({ name, made: look(join(folder, name))?.mtimeMs ?? 0 })).sort((a, b) => b.made - a.made)[0]?.name;
}

/** What the reader's worker may do: load and run its own version's files, and nothing else. The host stands there because `'self'` cannot be
 * narrowed to a folder. An address without `wss:` allows no WebSocket. */
export const policyOf = (host: string, version: string): string =>
  `default-src 'none'; script-src ${host}/reader/${version}/ 'wasm-unsafe-eval'; connect-src ${host}/reader/${version}/`;

/** The types that Caddy names, for what a version may hold. A file with another ending gets none from this file, though Caddy may know one. */
const TYPES = new Map(Object.entries({
  css: "text/css; charset=utf-8", gz: "application/gzip", html: "text/html; charset=utf-8", js: "text/javascript; charset=utf-8", json: "application/json",
  mjs: "text/javascript; charset=utf-8", png: "image/png", so: "application/octet-stream", tar: "application/x-tar", txt: "text/plain; charset=utf-8",
  wasm: "application/wasm", zip: "application/zip",
}));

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
  if (!folder || !version || !name || name.endsWith(".br") || !["GET", "HEAD"].includes(method)) return GONE;
  const file = join(folder, version, name);
  const found = look(file);
  if (!found?.isFile()) return GONE;
  const type = TYPES.get(name.split(".").slice(1).at(-1)?.toLowerCase() ?? "");
  const etag = `"${found.mtimeMs.toString(36)}-${found.size.toString(36)}"`;
  const answer = {
    // A worker has the policy that its file came with. So the browser asks each time for this one, and a new policy reaches it with the 304 too.
    "cache-control": name === "worker.js" ? "no-cache" : "public, max-age=31536000, immutable",
    "content-security-policy": policyOf(headers.host ?? "", version),
    "x-content-type-options": "nosniff",
    ...(type && { "content-type": type }),
    etag,
  };
  return headers["if-none-match"] === etag ? { status: 304, headers: answer } : { status: 200, headers: answer, file };
}
