// The policy that every page carries (shared/policy.ts), and how proxy.ts puts it on. test/browser/policy.test.ts asks a browser to keep to it.
import { NextRequest } from "next/server";
import { describe, expect, it, vi } from "vitest";
import { config, proxy } from "../../proxy.ts";
import { policyFor } from "../../shared/policy.ts";
import { renew } from "../../shared/sign-in.ts";

/** The sign-in is always renewed here: the request gets another cookie, and the browser two. */
vi.mock(import("../../shared/sign-in.ts"), () => ({
  renew: vi.fn(async (request: Headers) => {
    const headers = new Headers(request);
    headers.set("cookie", "pass=new");
    return { headers, cookies: ["pass=new; Path=/", "more=new; Path=/"] };
  }),
}));

const OF_A_BUILD = "default-src 'none'; script-src 'self' 'nonce-abc'; style-src 'self'; font-src 'self'; img-src 'self' data:; worker-src 'self'; connect-src 'self'; "
  + "frame-ancestors 'none'; base-uri 'none'; form-action 'self' https://discord.com";

describe("the policy", () => {
  it("of a build lets a page use its own site alone, and run no script that the server did not write", () => {
    expect(policyFor("abc", false)).toBe(OF_A_BUILD);
  });

  it("of `npm run dev` differs in the two things that Next.js's development tools need", () => {
    expect(policyFor("abc", true)).toBe(OF_A_BUILD.replace("'nonce-abc'", "'nonce-abc' 'unsafe-eval'").replace("style-src 'self'", "style-src 'self' 'unsafe-inline'"));
  });
});

describe("proxy.ts", () => {
  const ask = async (headers = {}, path = "/") => {
    const answer = await proxy(new NextRequest(`https://play.example${path}`, { headers }));
    return { told: answer.headers.get("content-security-policy")!, handedOn: answer.headers.get("x-middleware-request-content-security-policy"),
      cookies: answer.headers.getSetCookie(), cookieHandedOn: answer.headers.get("x-middleware-request-cookie") };
  };
  const random = (policy: string) => policy.match(/'nonce-([^']*)'/)?.[1];

  it("tells the browser and Next.js the same policy, each time with another random text of 18 bytes", async () => {
    const [one, two] = [await ask(), await ask()];
    for (const { told, handedOn } of [one, two]) {
      expect(handedOn).toBe(told);
      expect(told).toBe(policyFor(random(told)!, false));
      expect(Buffer.from(random(told)!, "base64")).toHaveLength(18);
    }
    expect(random(one.told)).not.toBe(random(two.told));
  });

  it("does not take a policy that whoever asks has written", async () => {
    const { told, handedOn } = await ask({ "content-security-policy": "script-src 'nonce-MARKER'" });
    expect(told + handedOn).not.toContain("MARKER");
  });

  it("gives the wider one in development only", async () => {
    vi.stubEnv("NODE_ENV", "development");
    try {
      expect((await ask()).told).toContain("'unsafe-eval'");
    } finally {
      vi.unstubAllEnvs();
    }
    expect((await ask()).told).not.toContain("unsafe");
  });

  it("renews the sign-in: the new cookies reach the browser, and all that comes after", async () => {
    expect(await ask({ cookie: "pass=old" })).toMatchObject({ cookies: ["pass=new; Path=/", "more=new; Path=/"], cookieHandedOn: "pass=new" });
  });

  it.each(["/health", "/sign-in/end?code=x"])("renews none at %s, and gives the policy there too", async (path) => {
    vi.mocked(renew).mockClear();
    const { told, handedOn, cookies, cookieHandedOn } = await ask({ cookie: "pass=old" }, path);
    expect(renew).not.toHaveBeenCalled();
    expect({ cookies, cookieHandedOn }).toEqual({ cookies: [], cookieHandedOn: "pass=old" });
    expect(handedOn).toBe(told);
    expect(told).toBe(policyFor(random(told)!, false));
  });

  it("is asked about every address but those of the build's files and the reader's", () => {
    const matches = (path: string) => new RegExp(`^${config.matcher}$`).test(path);
    for (const path of ["/", "/sign-in", "/news", "/nowhere", "/_next/other", "/_next/static-not", "/reader", "/readers/v1/worker.js"]) expect(matches(path), path).toBe(true);
    for (const path of ["/_next/static/chunks/a.js", "/reader/v1/worker.js"]) expect(matches(path), path).toBe(false);
  });
});
