// Gives out the small page on which LeafPeek reads the game in the browser itself, to try it or to build on it (docs/displays.md, "LeafPeek's reader in a page of your own"):
//
//     npm run build:reader-page             once, and after each change under web/
//     node tools/reader-page.mjs --open
//
// It only hands out files, on this computer alone, and has no address that takes anything: the pictures and what is read stay in the browser. `--to FOLDER` writes the same files into a new folder, for any other web server.
// The reader is the one in Rust, which cargo builds first.
import { spawn } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from "node:fs";
import { createServer } from "node:http";
import { createServer as createSecureServer } from "node:https";
import { dirname, extname, join, resolve } from "node:path";
import { parseArgs } from "node:util";
import { make } from "./build-reader.mjs";
import { FRAME, framePolicy } from "./plugin-files.mjs";
import { Stop, TREE } from "./program-parts.mjs";

export const PAGE = join(TREE, "build", "reader-page");
const PORT = 8780;
const TYPES = { ".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".mjs": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8", ".json": "application/json",
  ".txt": "text/plain; charset=utf-8", ".svg": "image/svg+xml", ".png": "image/png", ".wasm": "application/wasm" };
const PAGE_POLICY = "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; worker-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'";
const isFrame = (address) => address.startsWith("reader/") && address.endsWith(`/${FRAME}`);

/** What a file is, for the browser, by its name. */
export const typeOf = (name) => TYPES[extname(name)] ?? "application/octet-stream";

/** Every file in a folder and the folders in it, by its path there with slashes. */
export function filesIn(folder) {
  const found = readdirSync(folder, { recursive: true, withFileTypes: true }).filter((entry) => entry.isFile()).map((entry) => join(entry.parentPath, entry.name));
  return Object.fromEntries(found.sort().map((path) => [path.slice(folder.length + 1).replaceAll("\\", "/"), readFileSync(path)]));
}

/** Every file there is to get, by its address without the first slash: the built page, the reader's files, and which of them the page starts. */
export function everything(page, version, reader) {
  if (!existsSync(join(page, "index.html"))) throw new Stop(`The page is not built yet: there is no index.html in ${page}. Run npm run build:reader-page at the repository's root.`);
  const beside = Object.entries(reader).map(([name, data]) => [`reader/${version}/${name}`, data]);
  return { ...filesIn(page), ...Object.fromEntries(beside), "reader.json": Buffer.from(JSON.stringify({ worker: `reader/${version}/worker.js` })) };
}

/** What a file may do, for the browser. The reader's own may load what lies beside it, and nothing else: a worker has the policy that its file came with. The frame of a plugin has one of its own in the place of that.
 * A page may show such a frame and no other address: with "frame-src 'self'" a frame could lead itself to any address of the site, with something in it. */
export function policyOf(address, host, files = {}) {
  if (isFrame(address)) return framePolicy(files[address]);
  if (address.startsWith("reader/")) {
    const only = `${host}/${address.slice(0, address.lastIndexOf("/"))}/`;
    return `default-src 'none'; script-src ${only} 'wasm-unsafe-eval'; connect-src ${only}`;
  }
  if (!address.endsWith(".html")) return null;
  const frames = Object.keys(files).filter(isFrame).map((frame) => `${host}/${frame}`); // several in one directive: a browser passes over a second one
  return [PAGE_POLICY, ...(frames.length ? [`frame-src ${frames.join(" ")}`] : [])].join("; ");
}

const answered = (answer, status, headers, body) => answer.writeHead(status, { ...headers, "Content-Length": Buffer.byteLength(body) }).end(body);

/** A server for these files, not yet listening. A file that is changed in `files` is given out changed.
 * @param post what a POST does, for the tests; without it there is no address that takes anything
 * @param secure the certificate and its key, for a server that speaks https: also for the tests
 * @param policies what gives the policy of each address: also for the tests */
export function serverOf(files, post, { secure, policies = policyOf } = {}) {
  const gives = (asked, answer) => {
    const host = `127.0.0.1:${asked.socket.localPort}`, address = asked.url.slice(1) || "index.html", plain = { "Content-Type": "text/plain" };
    if (asked.method === "POST" && post) return post(asked, answer);
    if (asked.method !== "GET") return answered(answer, 501, plain, "It only gives out files.");
    if (asked.headers.host !== host) return answered(answer, 403, plain, `Open http://${host} instead.`); // no other site can reach this one through a name of its own
    if (!Object.hasOwn(files, address)) return answered(answer, 404, plain, "There is no such file.");
    const policy = policies(address, host, files), kept = address.startsWith("reader/") && !address.endsWith("/worker.js") && !isFrame(address); // the version is in the address, but a policy may change
    answered(answer, 200, { "Content-Type": typeOf(address), "X-Content-Type-Options": "nosniff", "Cache-Control": kept ? "max-age=31536000, immutable" : "no-store",
      ...(policy && { "Content-Security-Policy": policy }) }, files[address]);
  };
  return secure ? createSecureServer(secure, gives) : createServer(gives);
}

/** Has the server listen on this computer alone, and gives its port. */
export const listening = (server, port = 0) => new Promise((settle, fail) => {
  server.once("error", fail);
  server.listen({ port, host: "127.0.0.1", exclusive: true }, () => settle(server.address().port));
});

/** Into a new or empty folder, so that nothing of anybody's is written over. */
export function put(files, folder) {
  if (existsSync(folder) && readdirSync(folder).length) throw new Stop(`${folder} is not empty. Name a new folder.`);
  for (const [name, data] of Object.entries(files)) {
    mkdirSync(dirname(join(folder, name)), { recursive: true });
    writeFileSync(join(folder, name), data);
  }
}

function opened(address) {
  const [program, ...words] = { darwin: ["open"], win32: ["rundll32", "url.dll,FileProtocolHandler"] }[process.platform] ?? ["xdg-open"];
  spawn(program, [...words, address], { stdio: "ignore", detached: true }).on("error", () => process.stderr.write("Your browser could not be started. Open the address yourself.\n")).unref();
}

async function main() {
  const { values } = parseArgs({ options: { open: { type: "boolean" }, port: { type: "string", default: String(PORT) }, to: { type: "string" } } });
  const wanted = Number(values.port);
  if (!Number.isInteger(wanted) || wanted < 0 || wanted > 65535) throw new Stop(`--port takes a number up to 65535, and not ${JSON.stringify(values.port)}.`);
  everything(PAGE, "", {}); // before anything is built
  const { version, files: reader } = make(), files = everything(PAGE, version, reader);
  if (values.to !== undefined) {
    put(files, resolve(values.to));
    process.stdout.write(`${resolve(values.to)}: ${Object.keys(files).length} files. Give them out with any web server, at https or on 127.0.0.1.\n`);
    return;
  }
  const port = await listening(serverOf(files), wanted).catch((error) => {
    throw new Stop(`Port ${wanted} cannot be used (${error.message}). Is the page given out already? Else choose another with --port.`);
  });
  const address = `http://127.0.0.1:${port}/`;
  process.stdout.write(`LeafPeek in the browser: ${address}\nOpen it in Chrome or Edge. Ctrl+C ends this program; a page that is loaded reads on without it.\n`);
  if (values.open) opened(address);
}

if (import.meta.main) {
  try {
    await main();
  } catch (error) {
    if (!(error instanceof Stop) && !error.code?.startsWith("ERR_PARSE_ARGS")) throw error;
    process.stderr.write(`${error.message}\n`);
    process.exitCode = 1;
  }
}
