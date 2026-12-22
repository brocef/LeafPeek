// The WebSockets of signed-in players (the spec's section 6): who may open one, and when it is closed.
import { createServer, STATUS_CODES, type IncomingMessage } from "node:http";
import type { Duplex } from "node:stream";
import { setTimeout as after } from "node:timers/promises";
import { WebSocketServer } from "ws";
import { log } from "../shared/log.ts";
import { isOurOrigin } from "../shared/origin.ts";
import type { currentPlayer } from "../shared/sign-in.ts";

/** Milliseconds in which the database must say whose session a cookie is. */
const CHECK_LIMIT = 1000;
/** Milliseconds in which a browser must confirm that its WebSocket is closed. After them it is cut. */
const CLOSE_LIMIT = 1000;
/** For ws. A constant of its own, since the types of ws do not know `closeTimeout` yet. */
const OPTIONS = { noServer: true, maxPayload: 1024, closeTimeout: CLOSE_LIMIT };

/** Answers a request that asked for a WebSocket and gets none. */
function refuse(socket: Duplex, status: number): void {
  log("an opening was refused", { status });
  socket.once("finish", () => socket.destroy()); // else a browser could keep its half of the connection open
  socket.end(`HTTP/1.1 ${status} ${STATUS_CODES[status]}\r\nConnection: close\r\nContent-Length: 0\r\n\r\n`);
}

export class Sockets {
  /** The program's only port: `/ws`, and nothing else. */
  readonly server = createServer((_, response) => void response.writeHead(404).end())
    .on("upgrade", (request, socket, head) => void this.#open(request, socket, head));
  readonly #sockets = new WebSocketServer(OPTIONS);
  readonly #whoIs: typeof currentPlayer;

  /** @param whoIs says whose session a request's cookies hold */
  constructor(whoIs: typeof currentPlayer) {
    this.#whoIs = whoIs;
  }

  async #open(request: IncomingMessage, socket: Duplex, head: Buffer): Promise<void> {
    socket.on("error", () => undefined); // the browser went away; without this the program would end
    const status = await this.#check(request);
    if (status !== 101) return refuse(socket, status);
    this.#sockets.handleUpgrade(request, socket, head, (webSocket) => {
      webSocket.on("error", () => undefined); // it sent what is no message: ws closes it by itself
      webSocket.on("message", () => webSocket.close(1008)); // part 4 defines the first messages
    });
  }

  /** The four checks, in the spec's order: 101 when a WebSocket may be opened, else the status that refuses it. */
  async #check({ url, headers }: IncomingMessage): Promise<number> {
    if (url?.split("?")[0] !== "/ws") return 404;
    if (!isOurOrigin(headers.origin ?? null)) return 403;
    const player = await Promise.race([this.#whoIs(headers.cookie ?? null), after(CHECK_LIMIT, "away" as const)]);
    return player === "away" ? 503 : player === "nobody" ? 401 : 101;
  }

  /** Closes every WebSocket because the program is stopping, and opens no other. */
  async stop(): Promise<void> {
    this.server.close();
    this.#sockets.close();
    await Promise.all([...this.#sockets.clients].map((webSocket) => new Promise((resolve) => {
      webSocket.once("close", resolve);
      webSocket.close(1001);
    })));
  }
}
