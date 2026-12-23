// A start of the app as far as the reader's volume is concerned, for the tests that stop it midway:
//   <the image's folder> <the volume> <the database's address, or -> [<the step to stop at> <kill or hold>]
// `kill` ends it there by force. `hold` lets it wait until a line is written to it. It writes each step that it has done.
import { readSync, writeSync } from "node:fs";
import pg from "pg";
import { withReader } from "../container/reader.ts";
import { orStop } from "../shared/start.ts";

const [from, to, address, stopAt = "0", how] = process.argv.slice(2) as [string, string, string, string?, string?];
let done = 0;

function step(what: string): void {
  done += 1;
  writeSync(1, `step ${done}: ${what}\n`);
  if (done !== Number(stopAt)) return;
  if (how === "kill") process.kill(process.pid, "SIGKILL");
  writeSync(1, "it is held\n");
  readSync(0, Buffer.alloc(1));
}

/** Stands for the migration, in one transaction as that one, and can be stopped in its middle. */
async function change(): Promise<void> {
  if (address === "-") return step("in the migration");
  const client = new pg.Client({ connectionString: address });
  client.on("error", () => undefined); // the question after it fails
  await client.connect();
  try {
    await client.query("begin");
    step("in the migration");
    await client.query("commit");
  } finally {
    await client.end().catch(() => undefined);
  }
}

writeSync(1, "it waits for the lock\n");
await orStop(() => withReader(from, to, change, { step }));
writeSync(1, `it serves after ${done} steps\n`);
