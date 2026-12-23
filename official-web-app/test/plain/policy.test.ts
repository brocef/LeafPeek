// The policy that every page carries (shared/policy.ts), and how proxy.ts puts it on. test/browser/policy.test.ts asks a browser to keep to it.
import { NextRequest } from "next/server";
import { describe, expect, it, vi } from "vitest";
import { config, proxy } from "../../proxy.ts";
import { policyFor } from "../../shared/policy.ts";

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
  const ask = (headers = {}) => {
    const answer = proxy(new NextRequest("https://play.example/", { headers }));
    return { told: answer.headers.get("content-security-policy")!, handedOn: answer.headers.get("x-middleware-request-content-security-policy") };
  };
  const random = (policy: string) => policy.match(/'nonce-([^']*)'/)?.[1];

  it("tells the browser and Next.js the same policy, each time with another random text of 18 bytes", () => {
    const [one, two] = [ask(), ask()];
    for (const { told, handedOn } of [one, two]) {
      expect(handedOn).toBe(told);
      expect(told).toBe(policyFor(random(told)!, false));
      expect(Buffer.from(random(told)!, "base64")).toHaveLength(18);
    }
    expect(random(one.told)).not.toBe(random(two.told));
  });

  it("does not take a policy that whoever asks has written", () => {
    const { told, handedOn } = ask({ "content-security-policy": "script-src 'nonce-MARKER'" });
    expect(told + handedOn).not.toContain("MARKER");
  });

  it("gives the wider one in development only", () => {
    vi.stubEnv("NODE_ENV", "development");
    try {
      expect(ask().told).toContain("'unsafe-eval'");
    } finally {
      vi.unstubAllEnvs();
    }
    expect(ask().told).not.toContain("unsafe");
  });

  it("is asked about every address but those of the build's files and the reader's", () => {
    const matches = (path: string) => new RegExp(`^${config.matcher}$`).test(path);
    for (const path of ["/", "/sign-in", "/news", "/nowhere", "/_next/other", "/_next/static-not", "/reader", "/readers/v1/worker.js"]) expect(matches(path), path).toBe(true);
    for (const path of ["/_next/static/chunks/a.js", "/reader/v1/worker.js"]) expect(matches(path), path).toBe(false);
  });
});
