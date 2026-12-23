// The session program as in production, and pages that open a WebSocket to it.
import { once } from "node:events";
import { WebSocket, type ClientOptions } from "ws";
import { runFile, type Program } from "./program.ts";
import { GOOD } from "./settings.ts";
import type { Visitor } from "./visitor.ts";

export type Session = { program: Program; port: number };

export const runSession = (database: string, changes: Record<string, string> = {}): Program =>
  runFile("session/main.ts", { ...GOOD, LEAFPEEK_DATABASE: database, NODE_OPTIONS: `--import=${new URL("end-with-test.mjs", import.meta.url)}`, ...changes },
    "0", "127.0.0.1");

/** @param database its address */
export async function startSession(database: string, changes: Record<string, string> = {}): Promise<Session> {
  const program = runSession(database, changes);
  try {
    const [, port] = await program.line(/the session program has started port=(\d+)/);
    return { program, port: Number(port) };
  } catch (error) {
    await program.stop();
    throw error;
  }
}

/** An open WebSocket of a page. The socket is private so that a failing test does not print it: that takes Vitest half a minute. */
export class Page {
  readonly #socket: WebSocket;
  /** The first message that it got. */
  readonly first: Promise<string>;
  /** The code it was closed with, and when. */
  readonly closed: Promise<{ code: number; at: number }>;

  constructor(socket: WebSocket) {
    this.#socket = socket;
    this.first = new Promise((resolve) => { socket.once("message", (data) => resolve(String(data))); });
    this.closed = new Promise((resolve) => { socket.once("close", (code) => resolve({ code, at: performance.now() })); });
  }

  send(message: string | Buffer): void {
    this.#socket.send(message);
  }

  /** Sends bytes that are no message. */
  sendRaw(bytes: number[]): void {
    (this.#socket as unknown as { _socket: NodeJS.WritableStream })._socket.write(Buffer.from(bytes));
  }

  /** Fails unless it is open: the program answers a ping. */
  async isOpen(): Promise<void> {
    const pong = once(this.#socket, "pong");
    this.#socket.ping();
    const closed = this.closed.then(({ code }) => { throw new Error(`the WebSocket was closed with ${code}`); });
    await Promise.race([pong, closed]);
  }
}

type Opening = { cookie?: string; origin?: string | null; path?: string };

/** Asks for a WebSocket: the open one, or the status of the refusal. */
export const ask = (port: number, { cookie, origin = GOOD.LEAFPEEK_ADDRESS, path = "/ws" }: Opening): Promise<Page | number> =>
  askAt(`ws://127.0.0.1:${port}${path}`, { headers: { ...(cookie && { cookie }), ...(origin !== null && { origin }) } });

export async function askAt(address: string, options: ClientOptions): Promise<Page | number> {
  const socket = new WebSocket(address, options);
  const page = new Page(socket);
  return new Promise((resolve, reject) => {
    socket.once("open", () => resolve(page));
    socket.once("unexpected-response", (request, response) => {
      resolve(response.statusCode!);
      request.destroy();
    });
    socket.on("error", reject); // later ones change nothing
  });
}

export const cookieOf = (visitor: Visitor) => [...visitor.cookies].map(([name, value]) => `${name}=${value}`).join("; ");

/** Opens a WebSocket, and fails when it is refused. */
export async function open(port: number, visitor: Visitor): Promise<Page> {
  const page = await ask(port, { cookie: cookieOf(visitor) });
  if (typeof page === "number") throw new Error(`the WebSocket was refused with ${page}`);
  return page;
}
