// The policy that every page carries (shared/policy.ts), and how proxy.ts puts it on. test/browser/policy.test.ts asks a browser to keep to it.
import { NextRequest } from "next/server";
import { afterEach, describe, expect, it, vi } from "vitest";
import { config, proxy } from "../../proxy.ts";
import { policyFor } from "../../shared/policy.ts";
import { FORM, frameOf } from "../../shared/reader-files.ts";
import { renew, UNTIL } from "../../shared/sign-in.ts";
import { NOT_THE_READERS, oneOfEach, REFUSED } from "../reader.ts";

/** The sign-in is always renewed here: the request gets another cookie, and the browser two. */
vi.mock(import("../../shared/sign-in.ts"), async (original) => ({
  ...await original(),
  renew: vi.fn(async (request: Headers) => {
    const headers = new Headers(request);
    headers.set("cookie", "pass=new");
    return { headers, cookies: ["pass=new; Path=/", "more=new; Path=/"] };
  }),
}));

const OF_A_BUILD = "default-src 'none'; script-src 'self' 'nonce-abc'; style-src 'self'; font-src 'self'; img-src 'self' data:; worker-src 'self'; connect-src 'self' ws://127.0.0.1:8773; "
  + "frame-ancestors 'none'; base-uri 'none'; form-action 'self' https://discord.com";

describe("the policy", () => {
  it("of a build lets a page use its own site and the overlay on the same computer alone, and run no script that the server did not write", () => {
    expect(policyFor("abc", false)).toBe(OF_A_BUILD);
  });

  it("lets a page show the one file for plugins in a frame, where there is a reader, and differs in nothing else", () => {
    expect(policyFor("abc", false, "", frameOf("play.example", "v1"))).toBe(OF_A_BUILD.replace("connect-src", "frame-src play.example/reader/v1/plugin-frame.html; connect-src"));
  });

  it("of `npm run dev` differs in the two things that Next.js's development tools need", () => {
    expect(policyFor("abc", true)).toBe(OF_A_BUILD.replace("'nonce-abc'", "'nonce-abc' 'unsafe-eval'").replace("style-src 'self'", "style-src 'self' 'unsafe-inline'"));
  });
});

describe("the sign-in form may lead on", () => {
  const form = (supabase: string) => policyFor("abc", false, supabase).match(/form-action (.*)$/)![1];

  it("to Discord, and to Supabase where the browser goes there by its own address", () => {
    expect(form("https://word.supabase.co")).toBe("'self' https://discord.com https://word.supabase.co");
    expect(form("http://localhost:9999")).toBe("'self' https://discord.com http://localhost:9999");
  });

  it("to Discord alone in Docker, where Supabase's program stands behind our own address", () => {
    expect(form("http://auth:9999")).toBe("'self' https://discord.com");
  });
});

describe("proxy.ts", () => {
  afterEach(() => vi.unstubAllEnvs());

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

  it("names the Supabase of the settings in it", async () => {
    vi.stubEnv("SUPABASE_URL", "https://word.supabase.co");
    expect((await ask()).told).toMatch(/form-action 'self' https:\/\/discord\.com https:\/\/word\.supabase\.co$/);
  });

  it("names the frame for plugins of the version and the address in the settings, whoever asks, and none without a version", async () => {
    const frame = async (headers = {}) => (await ask(headers)).told.match(/frame-src [^;]*/)?.[0];
    vi.stubEnv("LEAFPEEK_ADDRESS", "https://play.example:8443");
    expect(await frame()).toBeUndefined();
    vi.stubEnv("LEAFPEEK_READER_VERSION", "0.4.0-3f2a91c07b4e");
    expect(await frame()).toBe("frame-src play.example:8443/reader/0.4.0-3f2a91c07b4e/plugin-frame.html");
    expect(await frame({ host: "evil.example", "x-forwarded-host": "evil.example" })).toBe("frame-src play.example:8443/reader/0.4.0-3f2a91c07b4e/plugin-frame.html");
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

  it.each(["/", "/health", "/sign-in/end"])("takes out the inner header with the end of a request's time when a browser sent it, at %s", async (path) => {
    const answer = await proxy(new NextRequest(`https://play.example${path}`, { headers: { [UNTIL]: "1", kept: "yes" } }));
    const handedOn = answer.headers.get("x-middleware-override-headers")!.split(",");
    expect(handedOn).toContain("kept");
    expect(handedOn).not.toContain(UNTIL);
  });

  it.each(["/health", "/sign-in/end?code=x", "/privacy", "/licences", "/terms", "/robots.txt", "/llms.txt"])("renews none at %s, and gives the policy there too", async (path) => {
    vi.mocked(renew).mockClear();
    const { told, handedOn, cookies, cookieHandedOn } = await ask({ cookie: "pass=old" }, path);
    expect(renew).not.toHaveBeenCalled();
    expect({ cookies, cookieHandedOn }).toEqual({ cookies: [], cookieHandedOn: "pass=old" });
    expect(handedOn).toBe(told);
    expect(told).toBe(policyFor(random(told)!, false));
  });

  it("answers an address with an encoded slash, and what only looks like a file of the reader, with a 404 that nobody keeps", async () => {
    for (const path of ["/reader/x%2f..%2fnews", "/sign-out%5Ceverywhere", "/reader/v1", "/reader/v1/w%6frker.js"]) {
      const answer = await proxy(new NextRequest(`https://play.example${path}`));
      expect([answer.status, answer.headers.get("cache-control")], path).toEqual([404, "no-store"]);
    }
    expect((await proxy(new NextRequest("https://play.example/sign-in/end?code=a%2fb"))).status).toBe(200);
  });

  it("is asked about every address but those of the build's files and those with the form of a reader's file", () => {
    const matches = (path: string) => new RegExp(`^${config.matcher}$`).test(path);
    for (const path of ["/", "/sign-in", "/news", "/nowhere", "/_next/other", "/_next/static-not", ...NOT_THE_READERS.map((path) => path.split("?")[0]!)]) expect(matches(path), path).toBe(true);
    for (const path of ["/_next/static/chunks/a.js", ...Object.keys(oneOfEach("v1")).map((name) => `/reader/v1/${name}`)]) expect(matches(path), path).toBe(false);
    const form = new RegExp(`^/${FORM}`); // the one that next.config.mjs leaves out
    for (const path of REFUSED.map((path) => path.split("?")[0]!)) expect(matches(path), path).toBe(!form.test(path));
  });
});
