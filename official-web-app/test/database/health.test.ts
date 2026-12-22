// The container's health check: it ends with 0 only when both programs are well.
import { once } from "node:events";
import { createServer, type RequestListener, type Server } from "node:http";
import type { AddressInfo } from "node:net";
import { afterEach, expect, it } from "vitest";
import { runFile } from "../program.ts";

const open: Server[] = [];
afterEach(() => {
  for (const server of open.splice(0)) server.close().closeAllConnections();
});

/** A stand-in for a program. */
async function program(answer: RequestListener): Promise<string> {
  const server = createServer(answer).listen(0, "localhost");
  open.push(server);
  await once(server, "listening");
  return String((server.address() as AddressInfo).port);
}

const status = (code: number): RequestListener => ({ url }, response) => void response.writeHead(url === "/health" ? code : 404).end();
const silent: RequestListener = () => undefined;

async function gone(): Promise<string> {
  const port = await program(status(200));
  const server = open.pop()!.close();
  await once(server, "close");
  return port;
}

const code = async (...ports: string[]) => {
  await using health = runFile("container/health.ts", {}, ...ports);
  return await health.ended;
};

it("ends with 0 when both are well", async () => {
  expect(await code(await program(status(200)), await program(status(200)))).toBe(0);
});

it.each([["not well", () => program(status(503))], ["not there", gone], ["silent", () => program(silent)]])("ends with 1 when either is %s", async (_, make) => {
  expect(await code(await make(), await program(status(200)))).toBe(1);
  expect(await code(await program(status(200)), await make())).toBe(1);
});
