// A made-up overlay, for the tests of the page's side: what LeafPeek's program does as it is told in docs/displays.md of the repository, "The overlay for a page in your browser". The program's own side is
// rust/server/src/page_link.rs, and tests/overlay_link/examples.json holds the examples that hold for both.
import { createHash, createHmac, randomBytes } from "node:crypto";
import { once } from "node:events";
import { createServer, type Server } from "node:http";
import type { AddressInfo, Socket } from "node:net";

/** The port that the page asks, which is a part of each proof. */
const PORT = 8773;

type Message = { type: string; [name: string]: unknown };

/** A code or a key: 32 bytes in base64url. */
export const newSecret = (): string => randomBytes(32).toString("base64url");

const proof = (secret: string, word: "overlay" | "page" | "key", page: string, n: unknown, m: string) =>
  createHmac("sha256", Buffer.from(secret, "base64url")).update(["leafpeek-overlay-1", word, page, PORT, n, m].join("\n")).digest("base64url");

/** What it knows of the one page, and all that it has heard. */
export class MadeUpOverlay {
  /** The code, until a page has used it, and then the key. */
  secret: string;
  /** The page's address, as the browser writes it in `Origin`. */
  readonly page: string;
  /** Every message since the beginning, or since the test has emptied it. */
  heard: Message[] = [];
  /** The number of its connection. */
  link = 1;
  #hears: (() => void)[] = [];
  #say: ((message: object) => void) | null = null;

  constructor(page: string, secret = newSecret()) {
    [this.page, this.secret] = [page, secret];
  }

  /** The address that it has the browser open. */
  get address(): string {
    return `${this.page}/#/overlay/${this.secret}`;
  }

  /** Settled when this is true of what was heard. */
  async until(is: (heard: Message[]) => boolean): Promise<void> {
    while (!is(this.heard)) await new Promise<void>((hears) => this.#hears.push(hears));
  }

  /** Says something to the page that has joined. */
  says(message: object): void {
    this.#say!(message);
  }

  /** The kinds of what was heard, in order. */
  kinds = (): string[] => this.heard.map(({ type }) => type);

  /** A page has connected: gives what is to be called with each message of it.
   * @param m the overlay's random bytes */
  meets(say: (message: object) => void, close: () => void, m = newSecret()): (text: string) => void {
    let [n, by, joined]: [unknown, unknown, boolean] = [null, null, false];
    return (text) => {
      const message = JSON.parse(text) as Message;
      this.heard.push(message);
      if (message.type === "hello") {
        ({ n, by } = message);
        say({ type: "hello", link: this.link, m, proof: proof(this.secret, "overlay", this.page, n, m) });
      } else if (!joined) {
        if (message.type !== "proof" || message.proof !== proof(this.secret, "page", this.page, n, m)) return close();
        joined = true;
        if (by === "code") this.secret = proof(this.secret, "key", this.page, n, m);
        const before = this.#say;
        this.#say = say;
        say({ type: "joined", leafpeek: "9.8.7" });
        before?.({ type: "replaced" }); // the page that joined last has the overlay
      }
      for (const hears of this.#hears.splice(0)) hears();
    };
  }
}

/** The same behind a real WebSocket on a free port of this computer. It takes text of at most 1 MB in whole frames, which is all that a page sends. */
export class OverlayProgram extends MadeUpOverlay {
  readonly #sockets = new Set<Socket>();
  #server: Server | null = null;
  port = 0;
  /** `Host` and `Origin` of each connection. */
  readonly met: string[] = [];

  async open(): Promise<this> {
    this.#server = createServer((_, to) => to.writeHead(403).end());
    this.#server.on("upgrade", ({ headers }, socket: Socket) => {
      this.met.push(`${headers.host} ${headers.origin}`);
      this.#sockets.add(socket);
      socket.on("error", () => undefined).on("close", () => this.#sockets.delete(socket));
      const accept = createHash("sha1").update(`${headers["sec-websocket-key"]}258EAFA5-E914-47DA-95CA-C5AB0DC85B11`).digest("base64");
      socket.write(`HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: ${accept}\r\n\r\n`);
      const hear = this.meets((message) => {
        const text = Buffer.from(JSON.stringify(message));
        socket.write(Buffer.concat([Buffer.from(text.length < 126 ? [0x81, text.length] : [0x81, 126, text.length >> 8, text.length & 255]), text]));
      }, () => void socket.end(Buffer.from([0x88, 0])));
      let bytes = Buffer.alloc(0);
      socket.on("data", (piece: Buffer) => {
        bytes = Buffer.concat([bytes, piece]);
        for (;;) {
          if (bytes.length < 2) return;
          const kind = bytes[0]! & 15, short = bytes[1]! & 127, at = short === 127 ? 10 : short === 126 ? 4 : 2;
          if (bytes.length < at + 4) return;
          const length = short === 127 ? Number(bytes.readBigUInt64BE(2)) : short === 126 ? bytes.readUInt16BE(2) : short;
          if (bytes.length < at + 4 + length) return;
          const mask = bytes.subarray(at, at + 4), text = Buffer.from(bytes.subarray(at + 4, at + 4 + length)).map((byte, index) => byte ^ mask[index % 4]!);
          bytes = bytes.subarray(at + 4 + length);
          if (kind === 8) return void socket.end(Buffer.from([0x88, 0]));
          if (kind === 1) hear(Buffer.from(text).toString());
        }
      });
    }).listen(0, "127.0.0.1");
    await once(this.#server, "listening");
    this.port = (this.#server.address() as AddressInfo).port;
    return this;
  }

  /** Ends the connections, as when the player closes the overlay. */
  hangUp(): void {
    for (const socket of this.#sockets) socket.destroy();
  }

  async [Symbol.asyncDispose](): Promise<void> {
    this.hangUp();
    const closed = once(this.#server!, "close");
    this.#server!.close();
    await closed;
  }
}
