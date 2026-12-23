// The WebSockets of signed-in players (the spec's sections 2 and 6): who may open one, and when it is closed.
import { createServer, STATUS_CODES, type IncomingMessage } from "node:http";
import type { Duplex } from "node:stream";
import { WebSocketServer, type WebSocket } from "ws";
import { log } from "../shared/log.ts";
import { markOf } from "../shared/mark.ts";
import { writeMessage } from "../shared/messages.ts";
import { isOurOrigin } from "../shared/origin.ts";
import type { currentPlayer } from "../shared/sign-in.ts";
import { ourVersion } from "../shared/version.ts";
import { GOOD_FOR, Look, type WhichAreGood } from "./look.ts";

/** Milliseconds in which the database must say whose session a cookie is. */
const CHECK_LIMIT = 1000;
/** Milliseconds in which a browser must confirm that its WebSocket is closed. After them it is cut. */
const CLOSE_LIMIT = 900; // 1000 would leave nothing of the 5 seconds for a timer that is a little late
/** For ws. A constant of its own, since the types of ws do not know `closeTimeout` yet. */
const OPTIONS = { noServer: true, maxPayload: 1024, closeTimeout: CLOSE_LIMIT };

/** Answers a request that asked for a WebSocket and gets none. */
function refuse(socket: Duplex, status: number): void {
  log("an opening was refused", { status });
  socket.once("finish", () => socket.destroy()); // else a browser could keep its half of the connection open
  socket.end(`HTTP/1.1 ${status} ${STATUS_CODES[status]}\r\nConnection: close\r\nContent-Length: 0\r\n\r\n`);
}

/** What we know of an open WebSocket: its session, when that was last known to be good, and what closes it 4 seconds after that. */
type Open = { session: string; since: number; timer: NodeJS.Timeout };

export class Sockets {
  /** The program's only port: `/ws`, and `/health`, which says whether the last good look was not long ago. */
  readonly server = createServer(({ url }, response) => void response.writeHead(url !== "/health" ? 404 : this.look.isFresh ? 200 : 503).end())
    .on("upgrade", (request, socket, head) => void this.#upgrade(request, socket, head));
  readonly #sockets = new WebSocketServer(OPTIONS);
  readonly #open = new Map<WebSocket, Open>();
  readonly #whoIs: typeof currentPlayer;
  readonly look: Look;

  /** @param whoIs says whose session a request's cookies hold */
  constructor(whoIs: typeof currentPlayer, whichAreGood: WhichAreGood) {
    this.#whoIs = whoIs;
    const sessions = () => [...new Set([...this.#open.values()].map(({ session }) => session))];
    this.look = new Look(whichAreGood, sessions, (asked, good, began) => {
      const ended = new Set(asked.filter((session) => !good.has(session)));
      for (const [webSocket, { session, since }] of this.#open) {
        if (ended.has(session)) this.#close(webSocket, 4401);
        else if (good.has(session)) this.#keep(webSocket, session, Math.max(since, began));
        // Else its session was not in the question: it opened since then, and is left to the next look.
      }
    });
  }

  /** The session was good at this moment, so its WebSocket may stay for 4 seconds from then. */
  #keep(webSocket: WebSocket, session: string, since: number): void {
    clearTimeout(this.#open.get(webSocket)?.timer);
    const timer = setTimeout(() => this.#close(webSocket, 1013), since + GOOD_FOR - performance.now());
    this.#open.set(webSocket, { session, since, timer });
  }

  #forget(webSocket: WebSocket): void {
    clearTimeout(this.#open.get(webSocket)?.timer);
    this.#open.delete(webSocket);
  }

  #close(webSocket: WebSocket, code: number): void {
    this.#forget(webSocket);
    webSocket.close(code);
  }

  async #upgrade(request: IncomingMessage, socket: Duplex, head: Buffer): Promise<void> {
    socket.on("error", () => undefined); // the browser went away; without this the program would end
    const checked = await this.#check(request);
    if (typeof checked === "number") return refuse(socket, checked);
    this.#sockets.handleUpgrade(request, socket, head, (webSocket) => {
      webSocket.on("error", () => undefined); // it sent what is no message: ws closes it by itself
      webSocket.on("message", () => this.#close(webSocket, 1008)); // part 4 defines the first messages
      webSocket.on("close", () => this.#forget(webSocket));
      this.#keep(webSocket, checked.session, checked.began);
      webSocket.send(writeMessage({ type: "welcome", version: ourVersion(), account: checked.account }));
    });
  }

  /** The four checks, in the spec's order: the session, its account's mark and when its check began, or the status of a refusal. */
  async #check({ url, headers }: IncomingMessage): Promise<{ session: string; account: string; began: number } | number> {
    if (url?.split("?")[0] !== "/ws") return 404;
    if (!isOurOrigin(headers.origin ?? null)) return 403;
    if (!this.look.isFresh) return 503;
    const began = performance.now();
    const player = await Promise.race([
      this.#whoIs(headers.cookie ?? null),
      new Promise<"away">((resolve) => { setTimeout(resolve, CHECK_LIMIT, "away"); }),
    ]);
    // The clock is asked too: when the program was busy, a late answer can come before our timer says that it is late.
    if (player === "away" || performance.now() - began > CHECK_LIMIT || !this.look.isFresh) return 503;
    return player === "nobody" ? 401 : { session: player.session, account: markOf(player.account), began };
  }

  /** Closes every WebSocket because the program is stopping, and opens no other. */
  async stop(): Promise<void> {
    this.look.stop();
    this.server.close();
    this.#sockets.close();
    await Promise.all([...this.#sockets.clients].map((webSocket) => new Promise((resolve) => {
      webSocket.once("close", resolve);
      webSocket.close(1001);
    })));
  }
}
