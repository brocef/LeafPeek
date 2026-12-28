// Reads what LeafPeek kept in a database, for the tests.
import assert from "node:assert/strict";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { DatabaseSync } from "node:sqlite";

/** Every row of a database, table by table, once SQLite itself has found the file whole. */
export function rowsOf(content) {
  const folder = mkdtempSync(join(tmpdir(), "leafpeek-records-")), path = join(folder, "records.sqlite3");
  try {
    writeFileSync(path, content);
    const database = new DatabaseSync(path);
    try {
      const all = (asked) => {
        const statement = database.prepare(asked);
        statement.setReturnArrays(true);
        return statement.all();
      };
      assert.deepEqual(all("PRAGMA integrity_check"), [["ok"]]);
      return Object.fromEntries(all("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name").map(([name]) => [name, all(`SELECT * FROM "${name}"`)]));
    } finally {
      database.close();
    }
  } finally {
    rmSync(folder, { recursive: true, force: true });
  }
}
