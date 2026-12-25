// A small server on this computer in the place of Discord's webhooks. As Discord does, it takes a message only as JSON that says so.
import { randomUUID } from "node:crypto";
import { once } from "node:events";
import { createServer, type IncomingMessage, type ServerResponse } from "node:http";
import type { AddressInfo } from "node:net";
import type { Database } from "./database.ts";

type Asked = { method: string; url: string; type: string | undefined; body: any };
type Answer = (response: ServerResponse) => void;

/** With this status and a body of rubbish that nobody may repeat. */
export const answers = (status: number, headers: Record<string, string> = {}): Answer => (response) => void response.writeHead(status, headers).end("<MARKER> of an answer");

/** Something that a player sent so long ago, with a mark in the words and details, which no message and no output may hold. */
export async function reported(database: Database, kind: "problem" | "idea", age = "2 minutes", state = "new"): Promise<void> {
  await database.ask("with player as (insert into players values ($1) returning id) insert into feedback (id, account, kind, words, details, state, created_at) select $2, id, $3, 'MARKER of words', '{\"a\": \"MARKER of details\"}', $4, now() - $5::interval from player",
    [randomUUID(), randomUUID(), kind, state, age]);
}

export class Webhook {
  /** All that came, also what was refused. */
  readonly asked: Asked[] = [];
  /** How it answers what it can read. */
  answer: Answer = answers(200);
  readonly #server = createServer((request, response) => void this.#take(request, response));

  async #take(request: IncomingMessage, response: ServerResponse): Promise<void> {
    let text = "";
    for await (const part of request.setEncoding("utf8")) text += part;
    const type = request.headers["content-type"];
    const isRight = request.method === "POST" && type === "application/json";
    this.asked.push({ method: request.method!, url: request.url!, type, body: isRight ? JSON.parse(text) : text });
    if (isRight) this.answer(response);
    else response.writeHead(400).end();
    this.#server.emit("asked");
  }

  async open(): Promise<this> {
    await once(this.#server.listen(0, "127.0.0.1"), "listening");
    return this;
  }

  /** The address for the setting. Its word is a mark that no output may hold. */
  get address(): string { return `http://localhost:${(this.#server.address() as AddressInfo).port}/api/webhooks/1/MARKER-of-the-webhook`; }

  /** The messages that came, in words. */
  get said(): string[] { return this.asked.map(({ body }) => body.content); }

  /** Waits until so many requests have come. */
  async came(many: number): Promise<void> {
    while (this.asked.length < many) await once(this.#server, "asked", { signal: AbortSignal.timeout(10_000) });
  }

  async [Symbol.asyncDispose](): Promise<void> {
    const closed = once(this.#server.close(), "close");
    this.#server.closeAllConnections();
    await closed;
  }
}
