// What both programs and Postgres write while players sign in and out, are refused, and meet a database error at every route: nothing of
// a player and no secret (the spec's criterion 28).
import { expect, it } from "vitest";
import { serverDatabase, type Database } from "../database.ts";
import { json } from "../discord.ts";
import { startPostgres } from "../postgres.ts";
import { Server } from "../server.ts";
import { ask, cookieOf, open, startSession } from "../session.ts";
import { markOn, type Visitor } from "../visitor.ts";

const TABLES = ["accounts", "discord_identities", "sign_in_sessions", "sign_in_attempts"];

/** Asks for every route that reads or writes, with a session or without, and ends a sign-in that began before.
 * @param mark that of a page that `who` has open */
async function everyRoute(server: Server, port: number, who: Visitor, mark: string | undefined, back: { visitor: Visitor; address: string }): Promise<void> {
  for (const path of ["/", "/sign-in", "/health"]) await who.go(path);
  for (const path of ["/sign-in/start", "/session/renew"]) await who.go(path, { method: "POST" });
  for (const path of ["/sign-out", "/sign-out/everywhere"] as const) await who.signOut(path, mark);
  await server.visitor().go("/sign-in/start", { method: "POST" });
  await back.visitor.go(back.address);
  const opening = await ask(port, { cookie: cookieOf(who) });
  if (typeof opening !== "number") await opening.isOpen();
}

/** Runs the work while every row that is written to this table is refused by an error that holds the row, where Postgres's own errors hold it. */
async function refusing(database: Database, table: string, work: () => Promise<void>): Promise<void> {
  await database.ask(`create function refuse() returns trigger language plpgsql as $$ begin raise 'refused' using detail = coalesce(new, old)::text; end $$;
    create trigger refuse before insert or update or delete on ${table} for each row execute function refuse()`);
  await work().finally(() => database.ask("drop function refuse() cascade"));
}

async function renamed(database: Database, table: string, work: () => Promise<void>): Promise<void> {
  await database.ask(`alter table ${table} rename to away`);
  await work().finally(() => database.ask(`alter table away rename to ${table}`));
}

it("no output holds a cookie, a token, a state, a code, a secret, a Discord id or a name", async () => {
  const postgres = await startPostgres();
  try {
    await using database = await serverDatabase(postgres.address("postgres"));
    await using server = await Server.start(database.address);
    const session = await startSession(database.address);
    try {
      const { discord } = server;
      const beginning = async () => {
        const visitor = server.visitor();
        return { visitor, address: discord.agree(await visitor.start()) };
      };
      const signedIn = async () => {
        const visitor = server.visitor();
        await visitor.signIn(discord);
        return visitor;
      };

      const markOf = async (who: Visitor) => markOn(await who.go("/"));

      // All is well, and a sign-out that reaches an open WebSocket.
      const player = await signedIn();
      const page = await open(session.port, player);
      await everyRoute(server, session.port, player, await markOf(player), await beginning());
      expect((await page.closed).code).toBe(4401);

      // Refused, by Discord and by the player.
      for (const answer of [json(400, { error: "invalid_client" }), json(400, { error: "invalid_grant" }), json(500, {})]) {
        discord.token = answer;
        const { visitor, address } = await beginning();
        await visitor.go(address);
      }
      discord.token = undefined;
      const cancelled = server.visitor();
      await cancelled.go(discord.agree(await cancelled.start(), { error: "access_denied", error_description: "MARKER" }));

      for (const table of TABLES) {
        for (const breaking of [renamed, refusing]) {
          const [who, back] = [await signedIn(), await beginning()];
          const mark = await markOf(who);
          await database.ask("update sign_in_sessions set expires_at = now() + interval '5 days'"); // due, so that a renewal writes
          await breaking(database, table, () => everyRoute(server, session.port, who, mark, back));
        }
      }

      // Each program did write what happened, so the search below has something to search.
      for (const reason of ["cancelled", "setup", "refused", "discord", "database"]) expect(server.next.output).toContain(`reason=${reason}`);
      expect(server.next.output).toMatch(/INTERNAL_SERVER_ERROR.*error=error code=42P01/);
      expect(server.next.output).toMatch(/a session could not be ended.*error=error code=P0001/);
      expect(session.program.output).toMatch(/INTERNAL_SERVER_ERROR.*error=error code=42P01/);
      await postgres.program.line(/relation "\w+" does not exist/);
      expect(discord.secrets.size).toBeGreaterThan(40);
      for (const program of [server.next, session.program, postgres.program]) expect(server.leaks(program.output)).toEqual([]);
    } finally {
      await session.program.stop();
    }
  } finally {
    await postgres.stop();
  }
}, 60_000);
