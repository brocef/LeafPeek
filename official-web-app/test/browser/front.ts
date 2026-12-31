// What stands before Next.js in the browser tests, as Caddy does for players: https at the server's own address, the reader's files under
// /reader/, the sign-in program's one address, and the rest to Next.js. It also plays the made-up Discord's page, and the page of another host.
import { createHash, X509Certificate } from "node:crypto";
import { once } from "node:events";
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import { request, type IncomingHttpHeaders, type IncomingMessage, type ServerResponse } from "node:http";
import { createServer } from "node:https";
import type { AddressInfo } from "node:net";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { inject } from "vitest";
import { policyFor } from "../../shared/policy.ts";
import { readerAnswer } from "../../shared/reader-files.ts";
import { makeCertificate } from "../certificate.ts";
import type { MadeUpDiscord } from "../discord.ts";

/** A host beside the server's own, whose pages belong to somebody else. A browser counts both as one site, but not as one origin. */
export const NEIGHBOUR = "neighbour.play.example";
/** Where Supabase is on the internet, for a site that uses it there. */
export const SUPABASE = "https://made-up.supabase.co";
export const NAMES = ["play.example", "discord.com", "made-up.supabase.co", NEIGHBOUR];

/** A certificate for this run, signed by nobody. The browser is told to trust its key. */
function certificate(): { key: Buffer; cert: Buffer } {
  const folder = mkdtempSync(join(tmpdir(), "leafpeek-test-"));
  try {
    makeCertificate("play.example", folder);
    return { key: readFileSync(join(folder, "key.pem")), cert: readFileSync(join(folder, "cert.pem")) };
  } finally {
    rmSync(folder, { recursive: true, force: true });
  }
}

/** A request at the server's own address: the method and the path, its headers, its body as bytes and as text, and all that it holds as one text. */
type Asked = { what: string; method: string; path: string; headers: IncomingHttpHeaders; bytes: Buffer; body: string; whole: string };

export class Front {
  /** Where Next.js listens. A test changes it when it starts another. */
  port: number | undefined;
  /** Is asked about each answer that is ready, of Next.js and of the reader's files, and holds it back for as long as the promise that it gives. */
  holds: (what: string) => Promise<void> | undefined = () => undefined;
  /** Is asked about each of the reader's files whether the connection breaks off in the middle of it. */
  cuts: (what: string) => boolean = () => false;
  /** What the neighbour's page holds, and the cookies it sets. */
  neighbour: { html: string; cookies: string[] } = { html: "", cookies: [] };
  /** The folder with the reader's versions. Without one there is no file. */
  reader: string | undefined;
  /** Makes another policy of the reader's own, as when a change of it comes with an update. */
  tighter = (policy: string): string => policy;
  /** The same of a page's own. */
  ofPages = (policy: string): string => policy;
  /** Is given each request at the server's own address first, and says whether it answers it: for what only a test's page asks for. */
  takes: (from: IncomingMessage, to: ServerResponse) => boolean = () => false;
  /** Set to Supabase's address on the internet, the site is one that uses it there, and Discord asks the player nothing: it sends the browser straight on to
   * Supabase, by redirects alone. The app under test asks a program on this computer, so its policy gets the address here. */
  supabase: string | undefined;
  /** Every request at the server's own address, in order, also those that nobody answered. A test may empty it. */
  readonly asked: Asked[] = [];
  /** Names the certificate's key, for the browser that is to trust it. */
  readonly key: string;
  readonly #discord: MadeUpDiscord;
  readonly #server;

  constructor(port: number | undefined, discord: MadeUpDiscord) {
    this.port = port;
    this.#discord = discord;
    const made = certificate();
    this.key = createHash("sha256").update(new X509Certificate(made.cert).publicKey.export({ type: "spki", format: "der" })).digest("base64");
    this.#server = createServer(made, (from, to) => this.#answer(from, to));
  }

  async open(): Promise<number> {
    this.#server.listen(0, "127.0.0.1");
    await once(this.#server, "listening");
    return (this.#server.address() as AddressInfo).port;
  }

  #note(from: IncomingMessage): void {
    const { method, url, headers } = from as { method: string; url: string; headers: IncomingHttpHeaders };
    const asked = { what: `${method} ${url}`, method, path: url, headers, bytes: Buffer.alloc(0), body: "", whole: JSON.stringify([from.url, from.rawHeaders]) };
    this.asked.push(asked);
    from.on("data", (piece) => { asked.bytes = Buffer.concat([asked.bytes, piece]); asked.body += piece; asked.whole += piece; });
  }

  #answer(from: IncomingMessage, to: ServerResponse): void {
    const { url, method, headers } = from;
    const ofSupabase = this.supabase && new URL(this.supabase).host;
    if (headers.host === "discord.com" && this.supabase) {
      const { pathname, search } = new URL(this.#discord.back(`https://discord.com${url}`));
      to.writeHead(302, { location: this.supabase + pathname + search }).end();
    } else if (headers.host === "discord.com") {
      const link = (text: string, cancel: boolean) => `<a href="${this.#discord.back(`https://discord.com${url}`, { cancel }).replaceAll("&", "&amp;")}">${text}</a>`;
      to.writeHead(200, { "content-type": "text/html" }).end(`<!doctype html><h1>Made-up Discord</h1>${link("Authorize", false)} ${link("Cancel", true)}`);
    } else if (headers.host === NEIGHBOUR) {
      // In latin1, so that a cookie can hold a byte that is no text in UTF-8.
      to.writeHead(200, { "content-type": "text/html", "set-cookie": this.neighbour.cookies }).end(`<!doctype html><h1>Neighbour</h1>${this.neighbour.html}`);
    } else {
      if (headers.host !== ofSupabase) this.#note(from);
      if (this.takes(from, to)) return;
      const reader = readerAnswer(this.reader, from);
      if (reader) {
        const policy = reader.headers["content-security-policy"];
        if (policy) reader.headers["content-security-policy"] = this.tighter(policy);
        const { status, headers, file } = reader;
        return void Promise.resolve(this.holds(`${method} ${url}`)).then(() => {
          const bytes = file && readFileSync(file);
          if (!bytes || !this.cuts(`${method} ${url}`)) return void to.writeHead(status, headers).end(bytes);
          to.writeHead(status, { ...headers, "content-length": bytes.length }).write(bytes.subarray(0, bytes.length / 2), () => void to.destroy());
        });
      }
      const isCallback = url!.startsWith("/auth/v1/callback?");
      const [port, path] = isCallback ? [new URL(inject("auth")).port, url!.replace("/auth/v1", "")] : [this.port, url];
      from.pipe(request({ host: "127.0.0.1", port, path, method, headers }, async (answer) => {
        await this.holds(`${method} ${url}`);
        const policy = answer.headers["content-security-policy"];
        if (this.supabase && typeof policy === "string") answer.headers["content-security-policy"] = policy.replace(/form-action.*/, policyFor("", false, this.supabase).match(/form-action.*/)![0]);
        if (typeof policy === "string") answer.headers["content-security-policy"] = this.ofPages(answer.headers["content-security-policy"] as string);
        to.writeHead(answer.statusCode!, answer.headers);
        answer.pipe(to);
      }).on("error", () => (to.headersSent ? to.destroy() : to.writeHead(502).end())));
    }
  }

  async [Symbol.asyncDispose](): Promise<void> {
    const closed = once(this.#server, "close");
    this.#server.close();
    this.#server.closeAllConnections();
    await closed;
  }
}
