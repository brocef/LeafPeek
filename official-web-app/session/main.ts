// The session program: it holds the WebSockets of the players who are signed in (the spec's section 2). It may be given a port, else
// 3001, and the address to listen on, else all of this computer's, as `next start` does.
import { once } from "node:events";
import type { AddressInfo } from "node:net";
import { checkNumber, ourDatabase } from "../shared/database.ts";
import { startSettings } from "../shared/development.ts";
import { log } from "../shared/log.ts";
import { currentPlayer } from "../shared/sign-in.ts";
import { nameSignInRefused } from "../shared/settings.ts";
import { orStop, StartProblem } from "../shared/start.ts";
import { askPostgres } from "./look.ts";
import { Sockets } from "./sockets.ts";

const [port = "3001", host] = process.argv.slice(2);

await orStop(async () => {
  const { database, nameSignIn } = await startSettings(process.env);
  if (nameSignIn && host !== "localhost") throw new StartProblem(nameSignInRefused(["it was not told to listen on localhost"]));
  await checkNumber(ourDatabase(1000));
  const sockets = new Sockets(currentPlayer, askPostgres(database));
  await sockets.look.start();
  sockets.server.listen(Number(port), host);
  await once(sockets.server, "listening");
  for (const signal of ["SIGINT", "SIGTERM"] as const) {
    process.once(signal, async () => {
      await sockets.stop();
      log("the session program has stopped");
      process.stdout.write("", () => process.exit(0));
    });
  }
  log("the session program has started", { port: (sockets.server.address() as AddressInfo).port });
});
