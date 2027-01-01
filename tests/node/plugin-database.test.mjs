// A plugin's file with a database, played with the kit as it is built (web/plugin-kit/dist/), which finds SQLite's program beside it. All else of a database is tested in web/plugin-kit/test/.
import assert from "node:assert/strict";
import { existsSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { DatabaseSync } from "node:sqlite";
import { test } from "node:test";
import { pathToFileURL } from "node:url";
import { event, playInTurn, state } from "@leafpeek/plugin-kit/testing";

const STORE = join(import.meta.dirname, "..", "..", "web", "plugin-kit", "built", "plugin-store.wasm");
const PLUGIN = `/* leafpeek-plugin
name: made_up
title: Made Up
version: 1.0.0
kit: 1
events: [mesos_gained]
reads: []
database: true
*/
export default async ({ database, on, draw, end }) => {
  const db = await database.open("mesos.sqlite3");
  db.run("create table if not exists mesos (amount integer)");
  on("mesos_gained", ({ data }) => { db.change("insert into mesos values (?)", [data.amount]); });
  draw(() => [{ type: "stat", label: "Mesos", value: { number: db.ask("select total(amount) as sum from mesos")[0].sum } }]);
  end(() => { db.change("insert into mesos values (1000)"); });
};
`;

test("a plugin's file keeps a database, which any SQLite can read", { skip: existsSync(STORE) ? false : "SQLite's program is not there: npm run build:store" }, async (t) => {
  const folder = mkdtempSync(join(tmpdir(), "leafpeek-plugin-database-")), file = join(folder, "made-up.js"), kept = join(folder, "mesos.sqlite3");
  t.after(() => rmSync(folder, { recursive: true, force: true, maxRetries: 10 }));
  writeFileSync(file, PLUGIN);
  const played = await playInTurn(pathToFileURL(file), [event("mesos_gained", { amount: 40 }), state(), { type: "goodbye" }]);
  await played.ended;
  assert.deepEqual([played.last.panel[0].value, played.log], [{ number: 40 }, []]);
  writeFileSync(kept, played.files["mesos.sqlite3"]);
  const database = new DatabaseSync(kept, { readOnly: true });
  try {
    assert.deepEqual(database.prepare("select amount from mesos").all().map(({ amount }) => amount), [40, 1000]); // with what came at its end
    assert.equal(database.prepare("pragma integrity_check").get().integrity_check, "ok");
  } finally {
    database.close();
  }
});
