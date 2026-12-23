// Two starts of the app at once, on one volume of the reader (container/reader.ts), while Postgres loses its connections. The lock is the
// volume's own, so a lost connection does not free it.
import { afterAll, beforeAll, expect, it } from "vitest";
import { lockVolume } from "../../container/reader.ts";
import { emptyDatabase, type Database } from "../database.ts";
import { STARTS, Volume } from "../volume.ts";

let volume: Volume;
let database: Database;
beforeAll(async () => {
  volume = await Volume.open();
  database = await emptyDatabase();
});
afterAll(async () => {
  await database?.[Symbol.asyncDispose]();
  volume?.[Symbol.dispose]();
});

it.each(STARTS)("$name: held at each of its steps, its connections ended; another start waits until it has ended", async ({ version, damaged, steps }) => {
  const begin = () => { volume.reset(); if (damaged) volume.damage(); };
  begin();
  await using whole = volume.run(version, database.address);
  expect(await whole.ended, whole.output).toBe(0);
  expect(whole.output).toContain(`it serves after ${steps} steps`);
  const failed: string[] = [];

  for (let at = 1; at <= steps; at += 1) {
    begin();
    const where = `held at step ${at} of ${steps}`;
    await using first = volume.run(version, database.address, at, "hold");
    const [, held] = await first.line(new RegExp(`step ${at}: (.*)\\nit is held`));
    await database.ask("select pg_terminate_backend(pid) from pg_stat_activity where datname = current_database() and pid <> pg_backend_pid()");
    expect(() => lockVolume(volume.path, 20), where).toThrow("Another start of the app still works on the reader's files.");

    await using second = volume.run("D", database.address);
    await second.line(/it waits for the lock/);
    expect(second.output, where).not.toContain("step 1");
    first.write("\n");
    const good = await first.ended === 0;
    expect(await second.ended, `${where}\n${second.output}`).toBe(0);
    if (!good) {
      failed.push(held!);
      expect(volume.isWhole("D"), where).toBe(true);
      await volume.start(version); // as Docker starts it again
    }
    const now = good ? ["D", version] : [version, "D"];
    expect([volume.listed, volume.there, now.map(volume.isWhole, volume)], where).toEqual([now, [...now].sort(), [true, true]]);
  }
  expect(failed).toEqual(["in the migration"]); // the one step at which it has a connection
}, 120_000);
