// Signing in with a name alone is for local development. Here is everything else: a site as people run it does not have it, and no
// program starts when its setting is there. Nor does a build hold the other route of development. name-sign-in.test.ts has `npm run dev`.
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { afterAll, beforeAll, describe, expect, it } from "vitest";
import { openRun } from "../../shared/development.ts";
import { serverDatabase, type Database } from "../database.ts";
import { runFile, runNext } from "../program.ts";
import { Server } from "../server.ts";
import { BY_NAME, GOOD, holdsASecret } from "../settings.ts";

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
      expect({ ...ours, html: ours!.html.replaceAll("nome", "name") }, method).toEqual({ ...unknown, html: unknown!.html.replaceAll("nome", "name") });
    }
    expect(await database.ask("select from accounts")).toEqual([]);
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

it("a build holds no route for the reader's files, which only development needs", async () => {
  expect(readFileSync(join(BUILD, "app-path-routes-manifest.json"), "utf8")).not.toContain("/reader");
  expect(readdirSync(join(BUILD, "server/app"), { recursive: true, encoding: "utf8" }).filter((path) => /reader/.test(path))).toEqual([]);
  expect((await server.visitor().go("/reader/v1/worker.js")).status).toBe(404);
});

describe("with the setting, every program ends and says why", () => {
  const real = () => ({ ...GOOD, LEAFPEEK_DATABASE: database.address, LEAFPEEK_NAME_SIGN_IN: "yes" });
  /** All that can be written into a settings file, as if the program was local. */
  const madeLocal = () => ({ ...BY_NAME, LEAFPEEK_DATABASE: database.address });
  const REFUSED = /^LEAFPEEK_NAME_SIGN_IN lets anybody sign in as anybody.*it was not started by `npm run dev`/m;

  const programs = {
    "the settings check of the container": (settings: Record<string, string>) => runFile("container/settings.ts", settings),
    "the container's start": (settings: Record<string, string>) => runFile("container/start.ts", settings, "0", "0"),
    "the migration step": (settings: Record<string, string>) => runFile("database/migrate.ts", settings),
    "the session program": (settings: Record<string, string>) => runFile("session/main.ts", settings, "0", "localhost"),
  };

  it.each(Object.entries(programs))("%s", async (_, run) => {
    for (const settings of [real(), madeLocal(), { ...madeLocal(), NODE_ENV: "development" }]) {
      await using program = run(settings);
      expect(await program.ended).toBe(2);
      expect(program.output).toMatch(REFUSED);
      expect(holdsASecret(program.output)).toBe(false);
    }
  });

  it.each([[], ["0.0.0.0"], ["::"], ["127.0.0.1.evil.example"]])("the session program, when it would listen for others too, case %#", async (...host) => {
    const LEAFPEEK_DEVELOPMENT_RUN = await openRun(); // so that this alone is wrong
    await using program = runFile("session/main.ts", { ...madeLocal(), LEAFPEEK_DEVELOPMENT_RUN }, "0", ...host);
    expect(await program.ended).toBe(2);
    expect(program.output).toMatch(/^LEAFPEEK_NAME_SIGN_IN .*it was not told to listen on localhost/m);
  });

  it("`next start`, also when it is told that this is development: the build itself says what it is", async () => {
    for (const settings of [real(), madeLocal(), { ...madeLocal(), NODE_ENV: "development" }]) {
      await using program = runNext(settings);
      expect(await program.ended).toBe(2);
      expect(program.output).toMatch(/^LEAFPEEK_NAME_SIGN_IN lets anybody sign in as anybody.*it runs in production mode/m);
    }
  });
});
