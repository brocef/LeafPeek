// Next.js as in production, with the run's sign-in program (supabase.ts), for the tests that sign in.
import { inject } from "vitest";
import { MadeUpDiscord } from "./discord.ts";
import { runNext, type Program } from "./program.ts";
import { GOOD, holdsASecret } from "./settings.ts";
import { Visitor } from "./visitor.ts";

export class Server {
  readonly next: Program;
  readonly discord: MadeUpDiscord;
  address = "";
  readonly #origin: string;

  private constructor(next: Program, discord: MadeUpDiscord, origin: string) {
    this.next = next;
    this.discord = discord;
    this.#origin = origin;
  }

  /** @param database its address */
  static async start(database: string, changes: Record<string, string> = {}): Promise<Server> {
    const auth = inject("auth");
    const settings = { ...GOOD, LEAFPEEK_DATABASE: database, SUPABASE_URL: auth, ...changes };
    const server = new Server(runNext(settings), new MadeUpDiscord(auth), settings.LEAFPEEK_ADDRESS);
    try {
      await server.next.line(/Next\.js has started/);
      [server.address] = await server.next.line(/http:\/\/127\.0\.0\.1:\d+/) as [string];
      return server;
    } catch (error) {
      await server[Symbol.asyncDispose]();
      throw error;
    }
  }

  /** A browser at the address that this server was given as its own. */
  visitor = () => new Visitor(this.address, this.#origin);

  /** What an output, that of Next.js if no other is given, holds and must not: a cookie, code, state, token, id or name, a
   * setting's secret, the stack of an error. Two write a stack by themselves, which holds nothing of a player: Supabase's library when a sign-in has ended or its cookie is none,
   * and Next.js when a form is cut off. */
  leaks(output = this.next.output): string[] {
    const found = [...this.discord.secrets, ...Visitor.secrets].filter((secret) => output.includes(secret));
    if (holdsASecret(output)) found.push("a secret of the settings");
    const ours = output.replace(/^(\w+ \[Auth\w+\]: |@supabase\/ssr: |Error: aborted$).*(\n\s+at .*)*/gm, "");
    return [...found, ...output.match(/.*MARKER.*/g) ?? [], ...ours.match(/^\s+at .*/gm) ?? []];
  }

  async [Symbol.asyncDispose](): Promise<void> {
    await this.next.stop();
  }
}
