// Which bodies the guard before Next.js lets through (app/only-ours.ts). An ordinary server stands in its place. What else it refuses, test/database/attack.test.ts shows on a build.
import { once } from "node:events";
import { createServer, request, type Server } from "node:http";
import type { AddressInfo } from "node:net";
import { afterAll, afterEach, beforeAll, expect, it, vi } from "vitest";
import { takeOnlyOurs } from "../../app/only-ours.ts";

let server: Server;
beforeAll(async () => {
  takeOnlyOurs();
  server = createServer((request, response) => void response.end(request.url)).listen(0, "127.0.0.1");
  await once(server, "listening");
});
afterAll(() => { server.close(); });
afterEach(() => { vi.unstubAllEnvs(); });

/** Sends a form, and gives the path that Next.js would get. */
async function sentTo(headers: Record<string, string>, body = "account=x"): Promise<string> {
  const form = request({ host: "127.0.0.1", port: (server.address() as AddressInfo).port, path: "/sign-out", method: "POST", agent: false, headers });
  form.end(body);
  const [answer] = await once(form, "response");
  return (await answer.setEncoding("utf8").toArray()).join("");
}

it("one that does not say its length is refused, but on Vercel, which may take the length away", async () => {
  const unsaid = { "transfer-encoding": "chunked" };
  for (const name of ["VERCEL", "VERCEL_REGION"]) vi.stubEnv(name, undefined);
  expect(await sentTo(unsaid)).toBe("/not-ours");
  for (const [name, value] of [["VERCEL", "1"], ["VERCEL_REGION", "pdx1"]] as const) {
    vi.stubEnv(name, value);
    expect(await sentTo(unsaid), name).toBe("/sign-out");
    vi.stubEnv(name, undefined);
  }
});

it("a long one is refused on Vercel too", async () => {
  vi.stubEnv("VERCEL", "1");
  expect(await sentTo({ "content-length": "100001" }, "x".repeat(100_001))).toBe("/not-ours");
});

it("one address takes a body of 2,600,000 bytes, and no other address does", async () => {
  /** Only says how long the body is, and gives the path that Next.js would get. */
  const says = async (bytes: number, path: string, method = "POST") => {
    const form = request({ host: "127.0.0.1", port: (server.address() as AddressInfo).port, path, method, agent: false, headers: { "content-length": String(bytes) } });
    form.flushHeaders();
    const [answer] = await once(form, "response");
    const got = (await answer.setEncoding("utf8").toArray()).join("");
    form.destroy();
    return got;
  };
  expect(await says(2_600_000, "/feedback/picture")).toBe("/feedback/picture");
  expect(await says(2_600_001, "/feedback/picture")).toBe("/not-ours");
  expect(await says(100_001, "/feedback/picture", "PUT")).toBe("/not-ours");
  for (const path of ["/feedback", "/feedback/picture/", "/feedback/picture/delete", "/feedback/pictures", "/feedback/mine", "/news", "/?/feedback/picture"]) expect(await says(100_001, path), path).toBe("/not-ours");
});
