// Reads what LeafPeek kept in a database, and makes records that nearly fill their room, for the tests.
import assert from "node:assert/strict";
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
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

/** Records of version 0.4.0 with old visits on top, until the file has nearly so many bytes and not more. */
export function fullRecords(folder, most) {
  const path = join(folder, "records.sqlite3");
  writeFileSync(path, readFileSync(new URL("../from_0_4_0/folder/plugin-data/market_analyzer/scans.sqlite3", import.meta.url)));
  const database = new DatabaseSync(path), size = () => database.prepare("select page_count * page_size as size from pragma_page_count, pragma_page_size").get().size;
  const now = Date.now() / 1000;
  database.exec("pragma synchronous = off; begin");
  database.prepare("update visits set started = started - 1.8e9 + ?1, seen = seen - 1.8e9 + ?1").run(now - 86_400);
  const first = database.prepare("select max(id) as id from visits").get().id + 1, count = 1000;
  for (let from = first; size() < most - 3_000_000; from += count) {
    const numbers = `with recursive n(i) as (select 0 union all select i + 1 from n where i < ${count - 1})`;
    database.exec(`${numbers} insert into visits select ${from} + i, 'Seller ' || i, 'Windia', 1, 'Free Market', 'Made-up wares', ${now} - 4e7, ${now} - 4e7, 1, 0, 1 from n`);
    database.exec(`${numbers}, m(j) as (select 0 union all select j + 1 from m where j < 19) insert into listings select ${from} + i, 'Made-up item ' || (i * 20 + j), null, 'Etc', 1000 + j, 1, 1, 0, 1, null from n, m`);
  }
  // What the shop in the picture sells for 33,333 has sold for more lately
  database.exec(`insert into sales select id, 'Moon Rock', null, 'Etc', 44444, 5, ${now - 90_000} from visits where id < 4`);
  database.exec("commit");
  database.close();
  const bytes = readFileSync(path);
  assert.ok(bytes.length <= most && bytes.length > most - 3_000_000, `${bytes.length} bytes`);
  return bytes;
}
