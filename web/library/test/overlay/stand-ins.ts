// A made-up overlay at the other end of a made-up WebSocket. Its proofs are made with Node's own `createHmac`, so that they do not come from the code under test.
import { createHmac, randomBytes } from "node:crypto";
import { vi } from "vitest";
import type { Connection, Snapshot } from "../../src/connection/connection.js";
import { OverlayLink, type OverlayOptions, type OverlayState } from "../../src/overlay/index.js";

export const PAGE = "https://example.org";
export const written = (raw: Buffer): string => raw.toString("base64url");
export const secretText = (): string => written(randomBytes(32));

export function made(secret: string, word: string, n: string, m: string, { address = PAGE, port = 8773 } = {}): string {
  return written(createHmac("sha256", Buffer.from(secret, "base64url")).update(["leafpeek-overlay-1", word, address, port, n, m].join("\n")).digest());
}

type Said = Record<string, any>;

export class Socket {
  bufferedAmount = 0;
  closed = false;
  onopen: (() => void) | null = null;
  onmessage: ((event: { data: unknown }) => void) | null = null;
  onclose: (() => void) | null = null;
  /** All that the page sent. */
  readonly sent: Said[] = [];
  private readonly waiting = new Set<() => void>();

  constructor(readonly address: string) {}

  send(text: string): void {
    this.sent.push(JSON.parse(text));
    for (const look of [...this.waiting]) look();
  }

  close(): void {
    this.closed = true;
  }

  says(message: unknown): void {
    this.onmessage!({ data: typeof message === "string" ? message : JSON.stringify(message) });
  }

  /** The page's message number `at`, as soon as it is there. */
  async message(at: number): Promise<Said> {
    if (this.sent.length <= at) {
      await new Promise<void>((done) => {
        const look = () => {
          if (this.sent.length <= at) return;
          this.waiting.delete(look);
          done();
        };
        this.waiting.add(look);
      });
    }
    return this.sent[at];
  }
}

/** Settled as soon as the link's state is such a one. */
export function until(link: OverlayLink, is: (state: OverlayState) => boolean): Promise<OverlayState> {
  if (is(link.current())) return Promise.resolve(link.current());
  return new Promise((done) => {
    const stop = link.subscribe(() => {
      if (!is(link.current())) return;
      stop();
      done(link.current());
    });
  });
}

export const why = async (link: OverlayLink): Promise<unknown> => (await until(link, (state) => state.stage === "apart" && state.why !== null)).why;

export const VIEW = { scale: 2, picture: [2732, 1592], share: { surface: "window" }, plugins: [{ name: "tracker", shapes: [], panel: [] }] };

/** A page with its host, and the overlay's side of what it does. */
export class Playing {
  readonly sockets: Socket[] = [];
  readonly kept: string[] = [];
  readonly toHost = vi.fn(async (_message: unknown) => ({ taken: true as const }));
  snapshot: Snapshot = { view: VIEW, state: "connected", failures: 0 };
  readonly secret: string;
  readonly link: OverlayLink;

  constructor(by: "code" | "key" = "key", more: Partial<OverlayOptions> & { secret?: string } = {}) {
    this.secret = more.secret ?? secretText();
    const connection: Connection = { current: () => this.snapshot, subscribe: () => () => undefined, send: this.toHost, close: () => undefined };
    const open = (address: string) => {
      this.sockets.push(new Socket(address));
      return this.sockets.at(-1) as unknown as WebSocket;
    };
    this.link = new OverlayLink({ connection, page: PAGE, open, keep: (key: string) => void this.kept.push(key), ...more, by, secret: this.secret } as OverlayOptions);
  }

  get socket(): Socket {
    return this.sockets.at(-1)!;
  }

  shows(view: unknown): this {
    this.snapshot = { ...this.snapshot, view };
    return this;
  }

  /** The browser opens the connection and the page greets; the overlay answers. `other` is what differs in its greeting. */
  async greets(other: Said = {}, secret = this.secret): Promise<{ n: string; m: string }> {
    this.socket.onopen!();
    const { n } = await this.socket.message(0), m = secretText();
    this.socket.says({ type: "hello", link: 1, m, proof: made(secret, "overlay", n, m), ...other });
    return { n, m };
  }

  /** The whole way until both have joined. `more` is what the overlay says of itself besides. */
  async joins(secret = this.secret, more: Said = {}): Promise<{ n: string; m: string }> {
    if (!this.sockets.length || this.socket.closed) this.link.connect();
    const round = await this.greets({}, secret);
    await this.socket.message(1);
    this.socket.says({ type: "joined", leafpeek: "0.9.0", ...more });
    await until(this.link, ({ stage }) => stage === "joined");
    return round;
  }
}
