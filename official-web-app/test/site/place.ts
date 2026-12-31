// A made-up repository with the official site's settings, and the stand-ins for the programs that `npm run site` calls (programs.mjs).
import { execFileSync } from "node:child_process";
import { chmodSync, existsSync, mkdirSync, mkdtempSync, readFileSync, realpathSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { vi } from "vitest";
import { StartProblem } from "../../shared/start.ts";

export const PASSWORD = "0123456789abcdef".repeat(4);
export const KEY = "sb_secret_made-up_and-of-nobody";
export const HOST = "aws-1-us-west-2.pooler.supabase.com";

export type Call = { step: string; args: string[]; input?: string; settings: string[] };

export class Place {
  readonly folder = realpathSync(mkdtempSync(join(tmpdir(), "leafpeek-test-")));
  readonly repository = join(this.folder, "repository");
  readonly app = join(this.repository, "official-web-app");
  readonly environment: Record<string, string>;
  /** What the command itself wrote. */
  output = "";

  constructor() {
    const bin = join(this.folder, "bin");
    mkdirSync(join(this.folder, "tmp"));
    mkdirSync(bin);
    for (const [name, program] of [["vercel", "vercel"], ["npm", "npm"]] as const) {
      const file = join(bin, name);
      writeFileSync(file, `#!/bin/sh\nexec "${process.execPath}" "${fileURLToPath(new URL("programs.mjs", import.meta.url))}" ${program} "$@"\n`);
      chmodSync(file, 0o755);
    }
    this.environment = { PATH: `${bin}:/usr/bin:/bin`, HOME: this.folder, STAND_IN: this.folder, SUPABASE_SECRET_KEY: "MARKER", npm_config_local_prefix: "/nowhere" };
    this.plan({});
    this.write(".gitignore", ".env.*.local*\n.vercel/\n");
    this.write("package.json", "{}");
    this.write("official-web-app/package.json", "{}");
    // The tool that makes the reader runs in this very Node, so it calls the stand-in itself
    this.write("tools/build-reader.mjs", `import { spawnSync } from "node:child_process";
process.exitCode = spawnSync(process.execPath, [${JSON.stringify(fileURLToPath(new URL("programs.mjs", import.meta.url)))}, "node", ...process.argv.slice(1)], { stdio: "inherit" }).status;
`);
    // The real one, which looks at what the stand-ins leave
    this.write("tools/development-words.mjs", readFileSync(new URL("../../../tools/development-words.mjs", import.meta.url), "utf8"));
    this.write("official-web-app/.env.production", "LEAFPEEK_DOMAIN=localhost\n");
    this.git("init", "--quiet", "--initial-branch=main");
    this.commit();
    vi.stubEnv("TMPDIR", join(this.folder, "tmp"));
    vi.spyOn(process.stdout, "write").mockImplementation((text) => { this.output += String(text); return true; });
  }

  plan(plan: object): void {
    writeFileSync(join(this.folder, "plan.json"), JSON.stringify(plan));
  }

  write(path: string, text: string): void {
    mkdirSync(dirname(join(this.repository, path)), { recursive: true });
    writeFileSync(join(this.repository, path), text);
  }

  git(...args: string[]): string {
    return execFileSync("git", ["-C", this.repository, "-c", "user.name=Nobody", "-c", "user.email=nobody@example.invalid", ...args], { encoding: "utf8" });
  }

  commit(): void {
    this.git("add", ".");
    this.git("commit", "--quiet", "--allow-empty", "--message", "made up");
  }

  get calls(): Call[] {
    const file = join(this.folder, "calls");
    return existsSync(file) ? readFileSync(file, "utf8").trim().split("\n").map((line) => JSON.parse(line)) : [];
  }

  steps = () => this.calls.map(({ step }) => step);

  /** The sentences with which a command stopped. */
  async stops(work: Promise<void>): Promise<string> {
    const error = await work.then(() => undefined, (error: unknown) => error);
    if (error instanceof StartProblem) return error.message;
    throw error ?? new Error("it did not stop");
  }

  remove(): void {
    vi.restoreAllMocks();
    vi.unstubAllEnvs();
    rmSync(this.folder, { recursive: true, force: true });
  }
}
