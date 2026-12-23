// How a program finds out that `npm run dev` started it.
import { once } from "node:events";
import { connect, createServer, type AddressInfo } from "node:net";
import { networkInterfaces } from "node:os";
import { expect, it } from "vitest";
import { openRun, startSettings } from "../../shared/development.ts";
import { StartProblem } from "../../shared/start.ts";
import { BY_NAME, GOOD } from "../settings.ts";

const started = (run: string) => startSettings({ ...BY_NAME, LEAFPEEK_DEVELOPMENT_RUN: run });

it("the run that is going on answers for itself, to each program that asks", async () => {
  const run = await openRun();
  expect((await started(run)).nameSignIn).toBe(true);
  expect((await started(run)).nameSignIn).toBe(true);
});

it("a run that is over, another text, and what is no run are refused", async () => {
  const run = await openRun();
  const [port, text] = run.split("/") as [string, string];
  const other = `${text[0] === "0" ? "1" : "0"}${text.slice(1)}`;
  for (const bad of [BY_NAME.LEAFPEEK_DEVELOPMENT_RUN, `${port}/${other}`, `${port}/`, port, `${port}/${text.slice(1)}`, "yes", "1", `99999/${text}`]) {
    const refused = await started(bad).then(() => "taken", (error) => error);
    expect(refused, bad).toBeInstanceOf(StartProblem);
    expect(refused.message).toContain("it was not started by `npm run dev`");
  }
});

it("another program at that port is no run, also when it says nothing or never stops", async () => {
  for (const says of ["", "x".repeat(100_000)]) {
    const server = createServer((socket) => void socket.on("error", () => undefined).end(says)).listen(0, "127.0.0.1");
    await once(server, "listening");
    const { port } = server.address() as AddressInfo;
    await expect(started(`${port}/${BY_NAME.LEAFPEEK_DEVELOPMENT_RUN.split("/")[1]}`)).rejects.toThrow(StartProblem);
    server.close();
  }
});

it("the run answers at 127.0.0.1 alone", async () => {
  const port = Number((await openRun()).split("/")[0]);
  const answers = (host: string) => new Promise<boolean>((resolve) => {
    const socket = connect({ host, port, signal: AbortSignal.timeout(5000) });
    socket.on("connect", () => { socket.destroy(); resolve(true); }).on("error", () => resolve(false));
  });
  expect(await answers("127.0.0.1")).toBe(true);
  // Only true and false go through expect: the computer's addresses are written nowhere.
  const others = Object.values(networkInterfaces()).flat().filter((one) => one && one.address !== "127.0.0.1" && !one.scopeid).map((one) => one!.address);
  // All at once: Windows takes two seconds to say that nobody listens at an address.
  const said = await Promise.all([...new Set(["::1", ...others])].map(answers));
  expect(said).not.toContain(true);
}, 15_000); // an address of a VPN may stay silent for the whole 5 seconds

it("without the setting nobody is asked", async () => {
  expect((await startSettings(GOOD)).nameSignIn).toBe(false);
});
