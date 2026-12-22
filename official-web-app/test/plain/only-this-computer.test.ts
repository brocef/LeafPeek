// With the setting for signing in with a name alone, Next.js's server lets nobody in but this computer, however it was started. Here an
// ordinary server that listens for everybody stands in its place: the setting cannot be on in a program that does.
import { once } from "node:events";
import { createServer, get } from "node:http";
import type { AddressInfo } from "node:net";
import { networkInterfaces } from "node:os";
import { afterEach, expect, it, vi } from "vitest";
import { takeOnlyOurs } from "../../app/only-ours.ts";
import { BY_NAME } from "../settings.ts";

afterEach(() => { vi.unstubAllEnvs(); });

it("a request from elsewhere gets no answer, and one from this computer does", async (test) => {
  const outside = Object.values(networkInterfaces()).flat().find((one) => one && !one.internal && one.family === "IPv4")?.address;
  if (!outside) return test.skip("this computer has no address of its own in a network");
  const server = createServer((request, response) => void response.end(request.url)).listen(0);
  await once(server, "listening");
  const { port } = server.address() as AddressInfo;
  // What it answers, or "none". The address is written nowhere.
  const asked = (host: string) => new Promise<string>((resolve) => {
    get({ host, port, path: "/a-page", agent: false, headers: { host: `localhost:${port}` } }, (answer) => {
      let said = "";
      answer.setEncoding("utf8").on("data", (part) => { said += part; }).on("end", () => resolve(said));
    }).on("error", () => resolve("none"));
  });
  try {
    takeOnlyOurs();
    expect(await asked(outside)).toBe("/a-page"); // without the setting anybody may
    for (const [name, value] of Object.entries({ ...BY_NAME, LEAFPEEK_ADDRESS: `http://localhost:${port}` })) vi.stubEnv(name, value);
    expect(await asked("localhost")).toBe("/a-page");
    expect(await asked("127.0.0.1")).toBe("/a-page");
    expect(await asked(outside)).toBe("none");
  } finally {
    server.close();
  }
});
