// A small server between the app and the sign-in program, so that a test can let Supabase be away.
import { once } from "node:events";
import { createServer, request } from "node:http";
import type { AddressInfo } from "node:net";
import { inject } from "vitest";

export type Instead = { status: number; body: string } | "nothing";

export class Between {
  /** Answers this question instead of passing it on; with "nothing" the question waits for ever. `undefined` passes it on. */
  instead: (path: string) => Instead | undefined | Promise<Instead | undefined> = () => undefined;
  #port = 0;
  readonly #server = createServer(async (from, to) => {
    const { method, url, headers } = from;
    const answer = await this.instead(url!);
    if (answer === "nothing") return;
    if (answer) return void to.writeHead(answer.status, { "content-type": "application/json" }).end(answer.body);
    from.pipe(request(inject("auth") + url, { method, headers }, (back) => back.pipe(to.writeHead(back.statusCode!, back.headers))));
  });

  /** Opens it, also again after `close`, at the same address. */
  async open(): Promise<void> {
    await once(this.#server.listen(this.#port, "127.0.0.1"), "listening");
    this.#port = (this.#server.address() as AddressInfo).port;
  }

  get address(): string { return `http://localhost:${this.#port}`; }

  /** From now on each connection is refused. */
  async close(): Promise<void> {
    if (!this.#server.listening) return;
    const closed = once(this.#server.close(), "close");
    this.#server.closeAllConnections();
    await closed;
  }
}
