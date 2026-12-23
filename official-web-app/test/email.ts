// Somebody changes Discord's address in their browser so that it asks for the e-mail address too, and types that of another player at Discord. Tried with the sign-in program's settings of
// development (database/attack.test.ts) and of Docker (container/compose.test.ts).
import { expect } from "vitest";
import { newPlayer, type DiscordPlayer, type MadeUpDiscord } from "./discord.ts";
import { accountOn, type Visitor } from "./visitor.ts";

const BOTH = "identify email";

export async function nobodyGetsInByAnAddress(discord: MadeUpDiscord, browser: () => Visitor): Promise<void> {
  /** The account that this player gets into, or where they are sent without one. */
  const signIn = async (player: DiscordPlayer, scope?: string) => {
    discord.player = player;
    const who = browser();
    const { to } = await who.go(await discord.agree(await who.start(), { scope }));
    return to === "/" ? accountOn(await who.go("/")) : to;
  };
  const stranger = (player: DiscordPlayer, verified: boolean): DiscordPlayer => ({ ...newPlayer("Made-up stranger"), email: player.email, verified });
  const FAILED = "/sign-in?problem=failed";

  // A player who signed in the usual way.
  const usual = newPlayer();
  const account = await signIn(usual);
  expect(account).toMatch(/^[0-9a-f-]{36}$/);
  expect(await signIn(stranger(usual, false), BOTH)).toBe(FAILED);
  const other = await signIn(stranger(usual, true), BOTH);
  expect(other).toMatch(/^[0-9a-f-]{36}$/);
  expect(other).not.toBe(account);
  expect(await signIn(usual)).toBe(account);

  // One who put the address back too, so that it is stored.
  const stored = newPlayer();
  const second = await signIn(stored, BOTH);
  expect(second).toMatch(/^[0-9a-f-]{36}$/);
  expect(await signIn(stranger(stored, false), BOTH)).not.toBe(second); // it is an account of the stranger's own, with no address
  expect(await signIn(stored)).toBe(second);
}
