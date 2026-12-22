// A made-up Discord for the tests. discord.mjs, loaded into the server's program, sends it what the server asks the real one.
import { randomBytes } from "node:crypto";
import { EventEmitter, once } from "node:events";
import { createServer, type IncomingMessage, type ServerResponse } from "node:http";
import type { AddressInfo } from "node:net";
import { text } from "node:stream/consumers";

type Answer = (response: ServerResponse) => void;

export const json = (status: number, body: unknown): Answer => (response) =>
  void response.writeHead(status, { "content-type": "application/json" }).end(JSON.stringify(body));
export const html = (status: number): Answer => (response) =>
  void response.writeHead(status, { "content-type": "text/html" }).end("<!doctype html><p>MARKER from Discord");
export const brokenOff: Answer = (response) => void response.destroy();
export const nothing: Answer = () => undefined;

const random = () => randomBytes(12).toString("hex");
let players = 0;

/** A player of the made-up Discord. Nobody has this id or name. */
export const newPlayer = (name = `Made-up player ${random()}`) =>
  ({ id: `9000000000000${String(++players).padStart(5, "0")}`, username: `user-${random()}`, global_name: name, avatar: random(), discriminator: "0" });

export class MadeUpDiscord {
  player = newPlayer();
  /** What it answers when asked for a token and for the player; `undefined` is the good answer. */
  token: Answer | undefined;
  me: Answer | undefined;
  /** What the server sent it. */
  readonly asked: { path: string; headers: IncomingMessage["headers"]; body: string }[] = [];
  /** Every code and token it gave out, and its players' ids and names: none may be in a log. */
  readonly secrets = new Set<string>();
  readonly #events = new EventEmitter();
  readonly #server = createServer((request, response) => void this.#answer(request, response));

  /** @param host where it listens: only on this computer, unless a container must reach it */
  static async open(host = "127.0.0.1"): Promise<MadeUpDiscord> {
    const discord = new MadeUpDiscord();
    discord.#server.listen(0, host);
    await once(discord.#server, "listening");
    return discord;
  }

  /** The variables that make a program ask this Discord. */
  get variables(): Record<string, string> {
    return { NODE_OPTIONS: `--import=${new URL("discord.mjs", import.meta.url)}`, LEAFPEEK_TEST_DISCORD: `http://127.0.0.1:${this.port}` };
  }

  get port(): number {
    return (this.#server.address() as AddressInfo).port;
  }

  async #answer(request: IncomingMessage, response: ServerResponse): Promise<void> {
    const path = decodeURIComponent(request.url!);
    if (path === "/limit") return void this.#events.emit("limit", () => response.end());
    this.asked.push({ path, headers: request.headers, body: await text(request) });
    this.#events.emit(path);
    if (path === "/api/oauth2/token") return (this.token ?? json(200, this.#tokens()))(response);
    if (!this.secrets.has(request.headers.authorization?.replace("Bearer ", "") ?? "")) return json(401, { message: "401: Unauthorized" })(response);
    const { id, username, global_name } = this.player;
    for (const secret of [id, username, global_name]) this.secrets.add(secret);
    (this.me ?? json(200, this.player))(response);
  }

  #tokens() {
    const [access_token, refresh_token] = [`access-${random()}`, `refresh-${random()}`];
    for (const secret of [access_token, refresh_token]) this.secrets.add(secret);
    return { access_token, refresh_token, token_type: "Bearer", expires_in: 604800, scope: "identify" };
  }

  /** The address Discord sends the browser back to, once the player agreed to what this address asks for. */
  agree(asked: string, answer: Record<string, string> = {}): string {
    const state = new URL(asked).searchParams.get("state")!;
    const code = `code-${random()}`;
    for (const secret of [state, code]) this.secrets.add(secret);
    return `/api/auth/callback/discord?${new URLSearchParams(Object.keys(answer).length ? { state, ...answer } : { state, code })}`;
  }

  /** Waits for the server to ask for this path the next time. */
  async next(path: string): Promise<void> {
    await once(this.#events, path);
  }

  /** Waits for the next sign-in to start its 15 seconds, and gives what ends them. */
  async nextLimit(): Promise<() => void> {
    const [end] = await once(this.#events, "limit");
    return end;
  }

  async [Symbol.asyncDispose](): Promise<void> {
    const closed = once(this.#server, "close");
    this.#server.close();
    this.#server.closeAllConnections();
    await closed;
  }
}
