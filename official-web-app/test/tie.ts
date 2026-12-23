// The test's side of end-with-test.mjs: programs that end with the test, or with the first of them.
import { randomBytes } from "node:crypto";
import { EventEmitter, once } from "node:events";
import { createServer, type AddressInfo, type Socket } from "node:net";

/** A program as it told of itself at its start: its process number, that of the program that started it, and the file it runs. */
export type Started = { pid: number; parent: number; file: string };

const ties = new Map<string, Tie>();

// One for all programs of this process. When the process is gone, however it ended, the system closes the connections.
const server = createServer((socket) => {
  let said = "";
  socket.unref();
  socket.on("error", () => undefined).setEncoding("utf8").on("data", (part) => {
    said += part;
    if (!said.endsWith("\n")) return;
    const { tie, ...started } = JSON.parse(said) as Started & { tie: string };
    const its = ties.get(tie);
    if (its) its.hold(socket, started);
    else socket.destroy(); // it was started just before the first program ended
  });
}).listen(0, "127.0.0.1");
await once(server, "listening");
server.unref(); // it does not keep the test's process from ending

export class Tie {
  readonly #name = randomBytes(8).toString("hex");
  readonly #sockets = new Set<Socket>();
  readonly #started: Started[] = [];
  readonly #events = new EventEmitter();

  constructor() {
    ties.set(this.#name, this);
  }

  /** What NODE_OPTIONS must hold. */
  get option(): string {
    return `--import=${new URL("end-with-test.mjs", import.meta.url)}?${(server.address() as AddressInfo).port}-${this.#name}`;
  }

  hold(socket: Socket, started: Started): void {
    this.#sockets.add(socket);
    socket.once("close", () => this.#sockets.delete(socket));
    this.#started.push(started);
    this.#events.emit("started");
  }

  /** The program that this one started with this file, now or as soon as it tells of itself. */
  async startedBy(parent: number, file: RegExp): Promise<Started> {
    for (;;) {
      const found = this.#started.find((one) => one.parent === parent && file.test(one.file));
      if (found) return found;
      await once(this.#events, "started");
    }
  }

  /** Ends every program that is still there, as when the test's process is gone. */
  cut(): void {
    ties.delete(this.#name);
    for (const socket of this.#sockets) socket.destroy();
  }
}
