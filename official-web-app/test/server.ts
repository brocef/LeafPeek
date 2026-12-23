// Next.js as in production, with a made-up Discord, for the tests that sign in.
import { MadeUpDiscord } from "./discord.ts";
import { runNext, type Program } from "./program.ts";
import { GOOD, holdsASecret } from "./settings.ts";
import { Visitor } from "./visitor.ts";

export class Server {
  readonly next: Program;
  readonly discord: MadeUpDiscord;
  address = "";

  private constructor(next: Program, discord: MadeUpDiscord) {
    this.next = next;
    this.discord = discord;
  }

  /** @param database its address */
  static async start(database: string, changes: Record<string, string> = {}): Promise<Server> {
    const discord = await MadeUpDiscord.open();
    const server = new Server(runNext({ ...GOOD, LEAFPEEK_DATABASE: database, ...discord.variables, ...changes }), discord);
    try {
      await server.next.line(/Next\.js has started/);
      [server.address] = await server.next.line(/http:\/\/127\.0\.0\.1:\d+/) as [string];
      return server;
    } catch (error) {
      await server[Symbol.asyncDispose]();
      throw error;
    }
  }

  visitor = () => new Visitor(this.address);

  /** What an output, that of Next.js if no other is given, holds and must not: a cookie, code, state, token, id or name, a
   * setting's secret, the stack of an error. */
  leaks(output = this.next.output): string[] {
    const found = [...this.discord.secrets, ...Visitor.secrets].filter((secret) => output.includes(secret));
    if (holdsASecret(output)) found.push("a secret of the settings");
    return [...found, ...output.match(/.*(MARKER|outside address).*|^\s+at .*/gm) ?? []];
  }

  async [Symbol.asyncDispose](): Promise<void> {
    await this.next.stop();
    await this.discord[Symbol.asyncDispose]();
  }
}
