// The settings files: which are tracked by Git and hold no secret, which are this computer's own, and how `npm run dev` reads them.
import { execFileSync } from "node:child_process";
import { createHmac } from "node:crypto";
import { chmodSync, existsSync, lstatSync, mkdtempSync, readFileSync, rmSync, statSync, symlinkSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { parseEnv } from "node:util";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { ENVIRONMENTS, makeLocalFiles, readFiles } from "../../scripts/settings.ts";
import { Program, runFile } from "../program.ts";

const REPOSITORY = fileURLToPath(new URL("../../../", import.meta.url));
const APP = join(REPOSITORY, "official-web-app");
const git = (...args: string[]) => execFileSync("git", ["-C", REPOSITORY, ...args], { encoding: "utf8", maxBuffer: 1 << 28 }).split("\0").filter(Boolean);
const tracked = () => git("ls-files", "-z").filter((path) => /(^|\/)\.env[^/]*$/.test(path));
const template = (environment: string) => readFileSync(join(APP, `settings/env.${environment}.local`), "utf8");

let folder: string;
beforeEach(() => { folder = mkdtempSync(join(tmpdir(), "leafpeek-test-")); });
afterEach(() => rmSync(folder, { recursive: true, force: true }));

describe("in Git", () => {
  it("are only the files without a secret: each holds these settings and no other", () => {
    const names = Object.fromEntries(tracked().map((path) => [path, Object.keys(parseEnv(readFileSync(join(REPOSITORY, path), "utf8"))).sort()]));
    expect(names).toEqual({
      "official-web-app/.env.development": ["LEAFPEEK_DATABASE", "SUPABASE_SECRET_KEY", "SUPABASE_URL"],
      "official-web-app/.env.production": ["LEAFPEEK_DOMAIN", "LEAFPEEK_NETWORK"],
      "official-web-app/.env.example": expect.any(Array), // the list of all settings: example.test.ts holds it to having no secret
    });
    for (const path of tracked()) expect(readFileSync(join(REPOSITORY, path), "utf8"), path).not.toMatch(/[0-9a-f]{32}/i);
  });

  it("what .env.development holds opens nothing but the two programs that compose.dev.yaml opens to this computer alone", () => {
    const { LEAFPEEK_DATABASE, SUPABASE_URL, SUPABASE_SECRET_KEY } = parseEnv(readFileSync(join(APP, ".env.development"), "utf8"));
    const compose = readFileSync(join(APP, "compose.dev.yaml"), "utf8");
    const [, password] = compose.match(/POSTGRES_PASSWORD: (\S+)/)!;
    const [, secret] = compose.match(/GOTRUE_JWT_SECRET: (\S+)/)!;
    expect([...compose.matchAll(/^ *(?:ports: \[|- )"([\d.:]+:\d+)"/gm)].map(([, port]) => port)).toEqual(["127.0.0.1:54329:5432", "127.0.0.1:9999:9999"]);
    expect([LEAFPEEK_DATABASE, SUPABASE_URL]).toEqual([`postgres://postgres:${password}@localhost:54329/leafpeek`, "http://localhost:9999"]);
    const [head, body, sign] = SUPABASE_SECRET_KEY!.split(".");
    expect(sign).toBe(createHmac("sha256", secret!).update(`${head}.${body}`).digest("base64url"));
  });

  it("is no file of this computer's own, and Git ignores each of them in any folder", () => {
    expect(git("ls-files", "-z").filter((path) => /(^|\/)\.env(\..*)?\.local$|(^|\/)\.env$/.test(path))).toEqual([]);
    const own = ["", "official-web-app/", "web/"].flatMap((place) => [".env", ".env.local", ".env.development.local", ".env.production.local", ".env.site.local", ".env.test.local"].map((name) => place + name));
    // --no-index: also one that somebody added by force would be named here.
    expect(git("check-ignore", "--no-index", ...own).join("").trim().split("\n")).toEqual(own);
  });

  it.each(ENVIRONMENTS)("the pattern of .env.%s.local names what a person must fill in, and every setting is empty", (environment) => {
    const settings = parseEnv(template(environment));
    expect(Object.keys(settings).sort()).toEqual(["DISCORD_CLIENT_ID", "DISCORD_CLIENT_SECRET", ...(environment === "development" ? ["LEAFPEEK_NAME_SIGN_IN"] : ["LEAFPEEK_CONTACT", "LEAFPEEK_DATABASE_PASSWORD", "LEAFPEEK_DISCORD_WEBHOOK", "LEAFPEEK_SECRET"])]);
    expect(Object.values(settings).filter(Boolean)).toEqual([]);
  });
});

it("the pattern of .env.site.local holds no secret: only which projects are the site, and that it is closed", () => {
  expect({ ...parseEnv(template("site")) }).toEqual({ SUPABASE_POOLER: expect.stringMatching(/^postgres:\/\/postgres\.\w+@[\w.-]+:6543\/postgres$/), LEAFPEEK_DATABASE: "", LEAFPEEK_CONTACT: "", LEAFPEEK_SITE_CLOSED: "yes",
    VERCEL_PROJECT_ID: expect.stringMatching(/^prj_\w+$/), VERCEL_ORG_ID: expect.stringMatching(/^team_\w+$/) });
});

describe("making this computer's own files", () => {
  const path = (environment: string) => join(folder, `.env.${environment}.local`);

  it("makes those that are missing, which only their owner may read", () => {
    makeLocalFiles(ENVIRONMENTS, folder);
    for (const environment of ENVIRONMENTS) {
      expect(readFileSync(path(environment), "utf8")).toBe(template(environment));
      if (process.platform !== "win32") expect(statSync(path(environment)).mode & 0o777).toBe(0o600);
    }
  });

  it("makes only the one that is asked for", () => {
    makeLocalFiles(["development"], folder);
    expect([existsSync(path("development")), existsSync(path("production"))]).toEqual([true, false]);
  });

  it("leaves one that is there as it is: filled, empty, closed to everybody, or a link that leads nowhere", () => {
    writeFileSync(path("development"), "");
    writeFileSync(path("production"), "LEAFPEEK_SECRET=mine\n", { mode: 0o644 });
    chmodSync(path("development"), 0o000); // opening it would fail
    const before = ENVIRONMENTS.map((environment) => statSync(path(environment)));
    makeLocalFiles(ENVIRONMENTS, folder);
    expect(ENVIRONMENTS.map((environment) => statSync(path(environment)))).toEqual(before);
    expect(readFileSync(path("production"), "utf8")).toBe("LEAFPEEK_SECRET=mine\n");
    if (process.platform === "win32") return;
    rmSync(path("production"));
    symlinkSync(join(folder, "nowhere"), path("production"));
    makeLocalFiles(ENVIRONMENTS, folder);
    expect([lstatSync(path("production")).isSymbolicLink(), existsSync(join(folder, "nowhere"))]).toEqual([true, false]);
  });

  it("is part of the first command that everybody runs", () => {
    const { scripts } = JSON.parse(readFileSync(join(APP, "package.json"), "utf8"));
    expect(scripts.settings).toBe("node scripts/settings.ts");
    expect(scripts.library).toMatch(/ && npm run settings$/);
  });
});

describe("`npm run dev` takes a setting", () => {
  const write = (own: string, shared: string) => {
    writeFileSync(join(folder, ".env.development.local"), own);
    writeFileSync(join(folder, ".env.development"), shared);
  };
  const read = (environment: Record<string, string | undefined> = {}) => {
    readFiles(folder, environment);
    const { LEAFPEEK_NAME_SIGN_IN: _, DISCORD_CLIENT_ID: __, DISCORD_CLIENT_SECRET: ___, ...rest } = environment;
    return rest;
  };

  it("from the environment, else from the computer's own file, else from the tracked one", () => {
    write("A=own\nB=own\n", "A=shared\nB=shared\nC=shared\n");
    expect(read({ A: "environment" })).toEqual({ A: "environment", B: "own", C: "shared" });
  });

  it("as missing when it is empty, wherever that is: an empty one hides nothing", () => {
    write("A=\nB=\nC=\n", "A=shared\nB=shared\nD=\n");
    expect(read({ A: "environment", B: "" })).toEqual({ A: "environment", B: "shared", C: "", D: "" });
  });

  it("with no $ in it, wherever it comes from: Next.js would put another text in its place, and the migration would not", () => {
    write("A=own$HOME\nB=own\n", "C=shared\n");
    expect(() => read()).toThrow(/^A must not hold a \$/);
    expect(() => read({ A: "environment", C: "MARKER$HOME" })).toThrow(/^C must not hold a \$(?!.*MARKER)/);
    expect(read({ A: "environment", D: "in no file$HOME" })).toMatchObject({ A: "environment", B: "own" });
  });

  it("from no file of another environment", () => {
    writeFileSync(join(folder, ".env.production.local"), "A=production\n");
    writeFileSync(join(folder, ".env.production"), "A=production\n");
    expect(read()).toEqual({});
  });
});

it("Next.js, which reads the files by itself and again at each change, changes nothing of what `npm run dev` has read", async () => {
  const [own, shared] = [join(folder, ".env.development.local"), join(folder, ".env.development")];
  writeFileSync(own, "LEAFPEEK_SECRET=own\nLEAFPEEK_DATABASE=\nDISCORD_CLIENT_ID=\n");
  writeFileSync(shared, "LEAFPEEK_DATABASE=shared\nLEAFPEEK_SECRET=shared\n");
  writeFileSync(join(folder, "look.mjs"), `
    import { appendFileSync } from "node:fs";
    import next from ${JSON.stringify(pathToFileURL(createRequire(import.meta.url).resolve("@next/env")).href)};
    import { readFiles } from ${JSON.stringify(new URL("../../scripts/settings.ts", import.meta.url).href)};
    const ours = () => JSON.stringify(Object.entries(process.env).filter(([name, value]) => /^(LEAFPEEK|DISCORD)_/.test(name) && value !== "").sort());
    readFiles(${JSON.stringify(folder)}, process.env);
    console.log(ours());
    next.loadEnvConfig(${JSON.stringify(folder)}, true);
    console.log(ours());
    appendFileSync(${JSON.stringify(own)}, "LEAFPEEK_NAME_SIGN_IN=yes\\nDISCORD_CLIENT_SECRET=new\\nDISCORD_CLIENT_ID=new\\nLEAFPEEK_DATABASE=new\\n");
    next.loadEnvConfig(${JSON.stringify(folder)}, true, console, true);
    console.log(ours());`);
  await using program = new Program(process.execPath, [join(folder, "look.mjs")]);
  expect(await program.ended, program.output).toBe(0);
  const expected = JSON.stringify([["LEAFPEEK_DATABASE", "shared"], ["LEAFPEEK_SECRET", "own"]]);
  expect(program.output.split("\n").filter((line) => line.startsWith("["))).toEqual([expected, expected, expected]);
});

describe("`npm run dev` ends and says what to do", () => {
  const dev = (settings: Record<string, string> = {}) => runFile("scripts/dev.ts", settings, "0", folder);

  it("when a new clone has nothing filled in: the file is there, and is named", async () => {
    await using program = dev();
    expect(await program.ended).toBe(2);
    expect(program.output).toContain("DISCORD_CLIENT_ID is missing. Copy it from");
    expect(program.output).toContain("LEAFPEEK_NAME_SIGN_IN=yes there is enough");
    expect(program.output).toContain("official-web-app/.env.development.local");
    expect(readFileSync(join(folder, ".env.development.local"), "utf8")).toBe(template("development"));
  });

  it.each([".env", ".env.local"])("when a file of the old way is left, %s, and shows nothing of it", async (name) => {
    writeFileSync(join(folder, name), "LEAFPEEK_SECRET=MARKER\n");
    await using program = dev();
    expect(await program.ended).toBe(2);
    expect(program.output).toContain(`official-web-app/${name} is not used any more. Move`);
    expect(program.output).not.toContain("MARKER");
  });
});
