// A made-up SQLite database of an exact size, for the tests of large files. Its names are made up, no two of its pages are alike, and the same size always gives the same bytes.
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { DatabaseSync } from "node:sqlite";

export const PAGE = 4096;
const IN_ONE_GO = 40_000; // rows, which take some 700 pages
const LEFT = 1000; // pages that the last row fills at most

/** @param pages at least 2,000, each of 4,096 bytes */
export function madeDatabase(pages) {
  const folder = mkdtempSync(join(tmpdir(), "leafpeek-made-")), path = join(folder, "made.sqlite3");
  try {
    const database = new DatabaseSync(path);
    try {
      database.exec(`pragma page_size = ${PAGE}; pragma journal_mode = off; pragma synchronous = off;
        create table offers (id integer primary key, seller text not null, item text not null, price integer not null, seen real not null); create table rest (filling text not null); begin`);
      const count = () => database.prepare("pragma page_count").get().page_count;
      // Each row's numbers by chance follow from those of the row before
      const more = database.prepare(`with recursive made(id, chance) as (select ?, ? union all select id + 1, (chance * 1103515245 + 12345) & 2147483647 from made limit ${IN_ONE_GO})
        insert into offers select id, 'Made-up seller ' || ((chance >> 7) % 5000), 'Made-up item ' || (chance >> 3), 1 + (chance >> 9), 1798400000 + id * 0.25 from made`);
      for (let id = 1; pages - count() > LEFT; id += IN_ONE_GO) more.run(id, id);
      // A long text takes a page for each 4,092 bytes that do not fit beside its row. 489 are the fewest that SQLite leaves there
      const letters = 489 + 100 + (pages - count()) * (PAGE - 4), numbers = Array.from({ length: Math.ceil(letters / 8) }, (_, n) => String(n).padStart(8, "0"));
      database.prepare("insert into rest values (?)").run(numbers.join("").slice(0, letters));
      if (count() !== pages) throw new Error(`the made-up database has ${count()} pages and not ${pages}`);
      database.exec("commit");
    } finally {
      database.close();
    }
    return readFileSync(path);
  } finally {
    rmSync(folder, { recursive: true, force: true });
  }
}
