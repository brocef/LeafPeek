// `npm run dev`, as a developer runs it, on two free ports. Next.js allows one such program in a folder at a time.
import { once } from "node:events";
import { createServer, type AddressInfo } from "node:net";
import { runFile, type Program } from "./program.ts";

/** Loaded into a program of a test, so that it ends with the test. */
export const END_WITH_TEST = `--import=${new URL("end-with-test.mjs", import.meta.url)}`;

export async function freePorts(): Promise<[string, string]> {
  const servers = [createServer(), createServer()].map((server) => server.listen(0, "localhost"));
  await Promise.all(servers.map((server) => once(server, "listening")));
  const ports = servers.map((server) => String((server.address() as AddressInfo).port));
  await Promise.all(servers.map((server) => { server.close(); return once(server, "close"); }));
  return ports as [string, string];
}

export type Dev = { program: Program; ports: [string, string]; home: string };

/** Starts it, and waits until both programs are there. */
export async function startDev({ NODE_OPTIONS = "", ...settings }: Record<string, string>): Promise<Dev> {
  const ports = await freePorts();
  const program = runFile("scripts/dev.ts", { ...settings, NODE_OPTIONS: `${NODE_OPTIONS} ${END_WITH_TEST}` }, ...ports);
  try {
    await program.line(/the session program has started/);
    await program.line(/Next\.js has started/);
    return { program, ports, home: `http://localhost:${ports[0]}` };
  } catch (error) {
    await program.stop();
    throw error;
  }
}
