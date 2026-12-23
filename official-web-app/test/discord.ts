// The players of the made-up Discord (discord.mjs), and what their browsers bring back from it.
import { randomInt } from "node:crypto";
import { GOOD } from "./settings.ts";

const digits = () => String(randomInt(1e8, 1e9));

/** A player of the made-up Discord, with an e-mail address there. Nobody has this id or name. The test files share one sign-in program, so no two players may have the same. */
export const newPlayer = (global_name = `Made-up player ${digits()}`) => {
  const id = digits() + digits();
  return { id, username: `user-${id}`, global_name, avatar: `picture-${id}`, discriminator: "0", email: `${id}@example.org`, verified: true };
};
export type DiscordPlayer = ReturnType<typeof newPlayer>;

/** What the browser does with Discord's address. */
type Choice = {
  /** What is allowed; else what was asked for. Whoever sits at the browser can change the address, and so this. */
  scope?: string;
  cancel?: boolean;
  /** Discord then never answers the sign-in program. */
  silent?: boolean;
};

export class MadeUpDiscord {
  /** Who sits at the browser. */
  player = newPlayer();
  /** Every code and state that went through a browser, and its players' ids and names: none may be in a log. */
  readonly secrets = new Set<string>();
  readonly #ask: (path: string) => Promise<Response>;

  /** @param ask opens an address of the sign-in program, which begins behind /auth/v1, and does not follow where it leads */
  constructor(ask: string | ((path: string) => Promise<Response>)) {
    this.#ask = typeof ask === "string" ? (path) => fetch(ask + path, { redirect: "manual" }) : ask;
  }

  /** The address of the sign-in program that Discord sends the browser on to, once the player chose. */
  back(asked: string, { scope, cancel, silent }: Choice = {}): string {
    const { searchParams } = new URL(asked);
    const { id, username, global_name } = this.player;
    const state = searchParams.get("state")!;
    const code = Buffer.from(JSON.stringify({ player: this.player, scope: scope ?? searchParams.get("scope"), silent })).toString("base64url");
    for (const secret of [id, username, global_name, state, code]) this.secrets.add(secret);
    return `${searchParams.get("redirect_uri")}?${new URLSearchParams(cancel ? { state, error: "access_denied", error_description: "MARKER" } : { state, code })}`;
  }

  /** The address of the app that the sign-in program then sends the browser on to, without its host. */
  async agree(asked: string, choice?: Choice): Promise<string> {
    const { pathname, search } = new URL(this.back(asked, choice));
    const answer = await this.#ask(pathname.replace("/auth/v1", "") + search);
    const to = new URL(answer.headers.get("location")!, GOOD.LEAFPEEK_ADDRESS);
    if (to.searchParams.has("code")) this.secrets.add(to.searchParams.get("code")!);
    return to.pathname + to.search;
  }
}
