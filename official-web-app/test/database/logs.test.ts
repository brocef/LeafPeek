// What the app and Postgres write while players sign in and out, are refused, and their sessions end midway: nothing of a player and no secret. What the sign-in program writes in Docker,
// test/container/compose.test.ts looks at.
import { expect, it } from "vitest";
import { serverDatabase, signInDatabase } from "../database.ts";
import { newPlayer } from "../discord.ts";
import { Server } from "../server.ts";
import { accountOn } from "../visitor.ts";

it("no output holds a cookie, a token, a state, a code, a secret, an id or a name", async () => {
  await using database = await serverDatabase();
  await using accounts = signInDatabase();
  await using server = await Server.start(database.address);
  const { discord } = server;
  for (const ending of ["none", "sessions", "users"] as const) {
    discord.player = newPlayer();
    const [who, starting, cancelling] = [server.visitor(), server.visitor(), server.visitor()];
    await who.signIn(discord);
    const account = accountOn(await who.go("/"));
    const { session } = who;
    if (ending !== "none") await accounts.ask(`delete from auth.${ending} where ${ending === "users" ? "id" : "user_id"} = $1`, [account]);
    for (const expired of [false, true]) {
      for (const path of ["/", "/sign-in", "/health", "/nowhere"]) {
        who.session = session;
        if (expired) who.expire();
        await who.go(path);
      }
      for (const path of ["/sign-in/start", "/news"]) await who.go(path, { method: "POST" });
      for (const path of ["/sign-out", "/sign-out/everywhere"] as const) {
        who.session = session;
        if (expired) who.expire();
        await who.signOut(path, account);
      }
    }
    await cancelling.go(await discord.agree(await cancelling.start(), { cancel: true }));
    const back = await discord.agree(await starting.start());
    await starting.go(back);
    await starting.go(back);
  }
  for (const reason of ["cancelled", "expired"]) expect(server.next.output).toContain(`reason=${reason}`); // so there is something to search
  expect(server.leaks()).toEqual([]);
}, 60_000);
