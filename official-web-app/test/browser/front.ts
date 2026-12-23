// What stands before Next.js in the browser tests, as Caddy does for players: https at the server's own address, the reader's files under
// /reader/, and the rest to Next.js. It also plays the made-up Discord's page, and the page of another host.
import { execFileSync } from "node:child_process";
import { createHash, X509Certificate } from "node:crypto";
import { once } from "node:events";
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import { request, type IncomingMessage, type ServerResponse } from "node:http";
import { createServer } from "node:https";
import type { AddressInfo } from "node:net";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { readerAnswer } from "../../shared/reader-files.ts";
import type { MadeUpDiscord } from "../discord.ts";

/** A host beside the server's own, whose pages belong to somebody else. A browser counts both as one site, but not as one origin. */
export const NEIGHBOUR = "neighbour.play.example";
export const NAMES = ["play.example", "discord.com", NEIGHBOUR];

/** A certificate for this run, signed by nobody. The browser is told to trust its key. */
function certificate(): { key: Buffer; cert: Buffer } {
  const folder = mkdtempSync(join(tmpdir(), "leafpeek-test-"));
  try {
    const [key, cert] = [join(folder, "key.pem"), join(folder, "cert.pem")];
    execFileSync("openssl", ["req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "2", "-subj", "/CN=play.example", "-keyout", key, "-out", cert],
      { stdio: "pipe" });
    return { key: readFileSync(key), cert: readFileSync(cert) };
  } finally {
    rmSync(folder, { recursive: true, force: true });
  }
}

/** A request at the server's own address: the method and the path, its body, and all that it holds, with its headers and its body. */
type Asked = { what: string; body: string; whole: string };

export class Front {
  /** Where Next.js listens. A test changes it when it starts another. */
  port: number | undefined;
  /** Is asked about each answer that is ready, of Next.js and of the reader's files, and holds it back for as long as the promise that it gives. */
  holds: (what: string) => Promise<void> | undefined = () => undefined;
  /** What the neighbour's page holds, and the cookies it sets. */
  neighbour: { html: string; cookies: string[] } = { html: "", cookies: [] };
  /** The folder with the reader's versions. Without one there is no file. */
  reader: string | undefined;
  /** Makes another policy of the reader's own, as when a change of it comes with an update. */
  tighter = (policy: string): string => policy;
  /** Every request at the server's own address, in order, also those that nobody answered. A test may empty it. */
  readonly asked: Asked[] = [];
  /** Names the certificate's key, for the browser that is to trust it. */
  readonly key: string;
  readonly #discord: MadeUpDiscord;
  readonly #home: string;
  readonly #server;

  /** @param home the address that the made-up Discord sends a player back to */
  constructor(port: number | undefined, discord: MadeUpDiscord, home = "https://play.example") {
    this.port = port;
    this.#home = home;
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
    const asked = { what: `${from.method} ${from.url}`, body: "", whole: JSON.stringify([from.url, from.rawHeaders]) };
    this.asked.push(asked);
    from.on("data", (piece) => { asked.body += piece; asked.whole += piece; });
  }

  #answer(from: IncomingMessage, to: ServerResponse): void {
    const { url, method, headers } = from;
    if (headers.host === "discord.com") {
      const link = (text: string, answer?: Record<string, string>) =>
        `<a href="${this.#home}${this.#discord.agree(`https://discord.com${url}`, answer).replaceAll("&", "&amp;")}">${text}</a>`;
      const cancelled = { error: "access_denied", error_description: "The resource owner or authorization server denied the request", iss: "https://discord.com" };
      to.writeHead(200, { "content-type": "text/html" }).end(`<!doctype html><h1>Made-up Discord</h1>${link("Authorize")} ${link("Cancel", cancelled)}`);
    } else if (headers.host === NEIGHBOUR) {
      // In latin1, so that a cookie can hold a byte that is no text in UTF-8.
      to.writeHead(200, { "content-type": "text/html", "set-cookie": this.neighbour.cookies }).end(`<!doctype html><h1>Neighbour</h1>${this.neighbour.html}`);
    } else {
      this.#note(from);
      const reader = readerAnswer(this.reader, from);
      if (reader) {
        const policy = reader.headers["content-security-policy"];
        if (policy) reader.headers["content-security-policy"] = this.tighter(policy);
        const { status, headers, file } = reader;
        return void Promise.resolve(this.holds(`${method} ${url}`)).then(() => to.writeHead(status, headers).end(file && readFileSync(file)));
      }
      from.pipe(request({ host: "127.0.0.1", port: this.port, path: url, method, headers }, async (answer) => {
        await this.holds(`${method} ${url}`);
        to.writeHead(answer.statusCode!, answer.headers);
        answer.pipe(to);
      }).on("error", () => to.writeHead(502).end()));
    }
  }

  async [Symbol.asyncDispose](): Promise<void> {
    const closed = once(this.#server, "close");
    this.#server.close();
    this.#server.closeAllConnections();
    await closed;
  }
}
