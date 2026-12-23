// Signing in with a name alone is for local development. Here is everything else: a site as people run it does not have it, and no
// program starts when its setting is there. Nor does a build hold the other route of development. name-sign-in.test.ts has `npm run dev`.
import { randomUUID } from "node:crypto";
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { afterAll, beforeAll, describe, expect, inject, it } from "vitest";
import { serverDatabase, signInDatabase, type Database } from "../database.ts";
import { runFile, runNext } from "../program.ts";
import { Server } from "../server.ts";
import { BESIDE, BY_NAME, DEVELOPMENT_KEY, GOOD, holdsASecret } from "../settings.ts";

const BUILD = fileURLToPath(new URL("../../.next/", import.meta.url));
const MENTIONS = /sign-in\/name|NAME_SIGN_IN|local use|problem=name|A name is/i;
const FORM = { "content-type": "application/x-www-form-urlencoded" };

let database: Database;
let server: Server;
beforeAll(async () => {
  database = await serverDatabase();
  server = await Server.start(database.address);
});
afterAll(async () => {
  await server?.[Symbol.asyncDispose]();
  await database?.[Symbol.asyncDispose]();
});

describe("a site", () => {
  it("answers at the route as at any unknown address", async () => {
    const visitor = server.visitor();
    for (const [method, body] of [["GET"], ["POST", "name=mallory"], ["PUT", "name=mallory"]] as const) {
      const [ours, unknown] = await Promise.all(["/sign-in/name", "/sign-in/nome"].map((path) => visitor.go(path, { method, body, headers: body ? FORM : {} })));
      expect(ours!.status, method).toBe(404);
      // But for the address in them, and the random text of each answer's policy.
      const compared = (answer: typeof ours) => ({ ...answer, html: answer!.html.replaceAll("nome", "name").replace(/(nonce(?:=|\\":\\)")[^"\\]*/g, "$1") });
      expect(compared(ours), method).toEqual(compared(unknown));
    }
    await using accounts = signInDatabase();
    expect(await accounts.ask("select from auth.users where email like 'mallory@%'")).toEqual([]);
  });

  it("does not mention it on a page, also not when the page's address asks", async () => {
    const visitor = server.visitor();
    const [asked, unknown] = [await visitor.go("/sign-in?problem=name"), await visitor.go("/sign-in?problem=nome")];
    expect(asked.text).toBe(unknown.text);
    for (const { text } of [asked, await visitor.go("/sign-in")]) expect(text).not.toMatch(MENTIONS);
    expect((await visitor.go("/sign-in")).html).not.toMatch(MENTIONS);
    await visitor.signIn(server.discord);
    expect((await visitor.go("/")).html).not.toMatch(MENTIONS);
  });

  it("was built without the route, and no file for the browser mentions it", () => {
    const routes = readFileSync(join(BUILD, "app-path-routes-manifest.json"), "utf8");
    expect(routes).toContain("/sign-in/start");
    expect(routes).not.toContain("/sign-in/name");
    const files = readdirSync(join(BUILD, "static"), { recursive: true, withFileTypes: true }).filter((entry) => entry.isFile());
    expect(files.length).toBeGreaterThan(5);
    for (const { parentPath, name } of files) expect(MENTIONS.test(readFileSync(join(parentPath, name), "utf8")), name).toBe(false);
    const drawn = readdirSync(join(BUILD, "server/app"), { recursive: true, encoding: "utf8" });
    expect(drawn.some((path) => /sign-in.start/.test(path))).toBe(true);
    expect(drawn.filter((path) => /sign-in.name/.test(path))).toEqual([]);
  });
});

it("an account with an e-mail address and a password, made at the sign-in program itself, is nobody to the app", async () => {
  const auth = inject("auth");
  const ask = async (path: string, body: object, key = "") => (await fetch(auth + path, { method: "POST", headers: { "content-type": "application/json", authorization: `Bearer ${key}` }, body: JSON.stringify(body) })).json();
  const account = { email: `${randomUUID()}@example.org`, password: randomUUID() };
  const { id } = await ask("/admin/users", { ...account, email_confirm: true, user_metadata: { provider: "discord", full_name: "Mallory" } }, DEVELOPMENT_KEY);
  const visitor = server.visitor();
  visitor.session = await ask("/token?grant_type=password", account);
  expect(visitor.session?.user.id).toBe(id);
  expect(await visitor.go("/")).toMatchObject({ status: 307, to: "/sign-in" });
  expect(await visitor.go("/news", { method: "POST" })).toMatchObject({ status: 401, news: { account: null } });
  expect((await visitor.go("/sign-in")).status).toBe(200);
});

it("no file for the browser holds anything of Supabase's: neither its library nor a key", () => {
  for (const { parentPath, name } of readdirSync(join(BUILD, "static"), { recursive: true, withFileTypes: true }).filter((entry) => entry.isFile())) {
    expect(/supabase|sb_secret|gotrue/i.test(readFileSync(join(parentPath, name), "utf8")), name).toBe(false);
  }
});

it("a build holds no route for the reader's files, which only development needs", async () => {
  expect(readFileSync(join(BUILD, "app-path-routes-manifest.json"), "utf8")).not.toContain("/reader");
  expect(readdirSync(join(BUILD, "server/app"), { recursive: true, encoding: "utf8" }).filter((path) => /reader/.test(path))).toEqual([]);
  expect((await fetch(`${server.address}/reader/v1/worker.js`)).status).toBe(404); // the proxy answers these addresses for players, so proxy.ts leaves them out
});

describe("with the setting, every program ends and says why", () => {
  const real = () => ({ ...GOOD, LEAFPEEK_DATABASE: database.address, LEAFPEEK_NAME_SIGN_IN: "yes" });
  /** All that can be written into a settings file, as if the program was local. */
  const madeLocal = () => ({ ...BY_NAME, LEAFPEEK_DATABASE: database.address });
  const REFUSED = /^LEAFPEEK_NAME_SIGN_IN lets anybody sign in as anybody.*it was not started by `npm run dev`/m;

  const programs = {
    "the settings check of the container": (settings: Record<string, string>) => runFile("container/settings.ts", { ...BESIDE, ...settings }),
    "the container's start": (settings: Record<string, string>) => runFile("container/start.ts", settings, "0"),
    "the migration step": (settings: Record<string, string>) => runFile("database/migrate.ts", settings),
  };

  it.each(Object.entries(programs))("%s", async (_, run) => {
    for (const settings of [real(), madeLocal(), { ...madeLocal(), NODE_ENV: "development" }]) {
      await using program = run(settings);
      expect(await program.ended).toBe(2);
      expect(program.output).toMatch(REFUSED);
      expect(holdsASecret(program.output)).toBe(false);
    }
  });

  it("`next start`, also when it is told that this is development: the build itself says what it is", async () => {
    for (const settings of [real(), madeLocal(), { ...madeLocal(), NODE_ENV: "development" }]) {
      await using program = runNext(settings);
      expect(await program.ended).toBe(2);
      expect(program.output).toMatch(/^LEAFPEEK_NAME_SIGN_IN lets anybody sign in as anybody.*it runs in production mode/m);
    }
  });
});
