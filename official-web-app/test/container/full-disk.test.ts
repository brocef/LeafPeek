// An update for which the disk has no room, with a disk of 6 MB for the reader's files (container/reader.ts).
import { randomBytes } from "node:crypto";
import { readFileSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { afterAll, beforeAll, expect, it } from "vitest";
import { NUMBER } from "../../shared/database.ts";
import { App, LOGS, readme, UP } from "./app.ts";

let app: App;
beforeAll(async () => {
  app = await App.open();
  app.writeSettings();
});
afterAll(() => app?.[Symbol.asyncDispose]());

const data: Record<string, Buffer> = {};

/** Runs the README's command with an image that holds this version of the reader, whose files have this many megabytes. */
async function up(version: string, size: number) {
  data[version] ??= randomBytes(size * 1_000_000);
  return app.run(UP, app.withReader(version, { "worker.js": "x", "python.data": data[version] }, { volumes: { reader: { driver_opts: { type: "tmpfs", device: "tmpfs", o: "size=6m" } } } }));
}

const isGivenOut = async (version: string) => {
  const answer = await app.send(`https://localhost/reader/${version}/python.data`);
  return answer.status === 200 && Buffer.from(await answer.arrayBuffer()).equals(data[version]!);
};
const number = async () => Number(await app.sql("select max(number) from migrations"));

it("the start ends and says what to do; the database is as it was, both versions of before are given out, and the one before starts again", async () => {
  for (const version of ["one", "two"]) {
    const { code, output } = await up(version, 1);
    expect(code, output.slice(-3000)).toBe(0);
  }
  // The update that has no room would also change the database.
  const [file, migration] = ["shared/database.ts", `database/migrations/${String(NUMBER + 1).padStart(4, "0")}-of-a-test.sql`].map((path) => join(app.folder, "official-web-app", path)) as [string, string];
  const before = readFileSync(file, "utf8");
  writeFileSync(file, before.replace(/^export const NUMBER = \d+;$/m, `export const NUMBER = ${NUMBER + 1};`));
  writeFileSync(migration, "create table never_made (id integer);");

  expect((await up("three", 5)).code).not.toBe(0);
  const log = (await app.run(LOGS)).output;
  const sentence = "There is no room on the disk for the reader's files";
  expect(log).toContain(sentence);
  expect(readme()).toContain(`"${sentence}"`);
  expect(log).toContain("Make room on the disk where Docker keeps its data, and start the app again.");
  expect(await number()).toBe(NUMBER);
  expect(await Promise.all(["one", "two"].map(isGivenOut))).toEqual([true, true]);

  writeFileSync(file, before);
  rmSync(migration);
  const { code, output } = await up("two", 1);
  expect(code, output.slice(-3000)).toBe(0);
  expect((await app.send("https://localhost/health")).status).toBe(200);
  expect(await Promise.all(["one", "two"].map(isGivenOut))).toEqual([true, true]);
  expect((await app.send("https://localhost/reader/three/python.data")).status).toBe(404);
});
