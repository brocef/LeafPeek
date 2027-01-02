// The plugin's database while an answer book is played: what the book lays there, and whether the plugin's rows are those that the book tells of.
import { liesBy } from "./book-files.js";
import { putIn } from "./databases-in-memory.js";
import { type Module, Program, moduleOf } from "./database-program.js";
import type { Stage } from "./stage.js";
import { storeInNode } from "./store-in-node.js";
import { isFields } from "./written.js";

/** Of which database a book tells, and how its rows are found in the plugin's. */
export interface BookDatabase {
  /** The plugin's file whose rows the book tells. What the book lays under a name that ends in `.sqlite3` lies there, whatever the name. */
  file: string;
  /** Makes the bytes of what a book lays there. Without it: these tables with these rows. */
  made?: (laid: { schema: string[]; rows: Record<string, unknown[][]> }) => Uint8Array | Promise<Uint8Array>;
  /** For each table of the book a question that gives its rows. Without it: each table as it stands, with its rowid first. One that leaves out the number with which each row of the book begins gives the rows by what stands first then, such as `order by visit, n`. */
  asks?: Record<string, string>;
}

type Row = readonly unknown[];
/** Says where two values differ first, and nothing where they do not. */
type Difference = (book: unknown, now: unknown, at: string) => string | undefined;

/** Bytes that a laid database may have. */
const ROOM = 100_000_000;
/** A name that no column has. */
const NUMBER = "the row's number";
const quoted = (name: string): string => `"${name.replaceAll('"', '""')}"`;
const clock = (): number => 0;
// Not called `module`: a test runner can put the built kit into a function that has a `module` already
let sqlite: Promise<Module> | undefined;
const compiled = (): Promise<Module> => (sqlite ??= storeInNode().then(moduleOf));

/** Whether this is a row's number. A text such as "1" is none, though as an object's key it is the same as 1. */
const isNumber = (number: unknown): boolean => typeof number === "number" && Number.isInteger(number);

/** An object for the rows, by their numbers, which have to be whole ones and each another. */
const byNumber = (rows: Iterable<Row>): Record<string, Row> => Object.fromEntries([...rows].map((row) => [String(row[0]), row]));

/** The order that SQLite has for values: nothing, then numbers, then texts by their letters' numbers. */
function inOrder(one: unknown, other: unknown): number {
  const rank = (value: unknown): number => (value === null ? 0 : typeof value === "number" ? 1 : 2);
  if (rank(one) !== rank(other)) return rank(one) - rank(other);
  if (typeof one === "number") return one - (other as number);
  const [its, others] = [one, other].map((value) => Array.from(String(value), (letter) => letter.codePointAt(0)!)) as [number[], number[]];
  const at = its.findIndex((letter, place) => letter !== others[place]);
  return at < 0 ? its.length - others.length : its[at]! - (others[at] ?? -1);
}

/** A file with these tables and rows. Triggers come last, so that none sees the rows go in. */
async function madeOf({ schema, rows }: { schema: string[]; rows: Record<string, unknown[][]> }): Promise<Uint8Array> {
  const program = new Program(await compiled(), clock), isTrigger = (sql: string): boolean => /^\s*create\s+(temp\s+|temporary\s+)?trigger\b/i.test(sql);
  try {
    program.open(new Uint8Array(), ROOM);
    for (const sql of schema.filter((one) => !isTrigger(one))) program.run(sql);
    program.begin();
    for (const [table, its] of Object.entries(rows)) {
      const { columns, values } = program.ask(`select name from pragma_table_info(${`'${table.replaceAll("'", "''")}'`})`, []);
      if (columns.length === 0 || values.length === 0) throw new Error(`there are rows for ${table}, and no statement makes this table`);
      const into = `insert into ${quoted(table)} (rowid, ${values.map((name) => quoted(String(name))).join(", ")}) values (${["?", ...values.map(() => "?")].join(", ")})`;
      for (const row of its) program.change(into, row);
    }
    program.keep();
    for (const sql of schema.filter(isTrigger)) program.run(sql);
    const look = program.look();
    return look ? putIn(new Uint8Array(), look.size, look.pieces.map(({ bytes }) => bytes)) : new Uint8Array();
  } finally {
    program.letGo();
  }
}

/** The database of one run. A book tells only which rows go and come. This knows all that are there by then. @internal */
export class DatabaseOfRun {
  readonly #stage: Stage;
  readonly #of: BookDatabase;
  /** Each table's rows as the book has them, by their numbers. */
  readonly #known = new Map<string, Map<unknown, Row>>();
  /** The file as it was when its rows were last the book's. */
  #seen: Uint8Array | undefined;

  constructor(stage: Stage, of: BookDatabase) {
    this.#stage = stage;
    this.#of = of;
  }

  /** Somebody else puts this there, or takes away what is there. */
  async lays(name: string, what: unknown): Promise<void> {
    const { files, folders } = this.#stage, { file, made = madeOf } = this.#of;
    files.delete(file);
    folders.delete(file);
    this.#known.clear();
    if (isFields(what) && isFields(what.database)) {
      const { schema = [], rows = {} } = what.database as { schema?: string[]; rows?: Record<string, unknown[][]> };
      for (const [table, its] of Object.entries(rows)) this.#table(table, its);
      files.set(file, new Uint8Array(await made({ schema, rows })));
      this.#seen = undefined; // so that what `made` made is compared with the book too
      return;
    }
    // Of other bytes the book does not say what rows they hold
    const lies = liesBy(name, what);
    if (lies === "folder") folders.add(file);
    else if (lies) files.set(file, lies);
    this.#seen = files.get(file);
  }

  /** The rows of a table, with these new ones. */
  #table(table: string, added: readonly Row[]): Map<unknown, Row> {
    const { asks } = this.#of;
    if (asks && !Object.hasOwn(asks, table)) throw new Error(`the book has a table ${table}, for which \`asks\` has no question`);
    const rows = this.#known.get(table) ?? new Map<unknown, Row>();
    this.#known.set(table, rows);
    for (const row of added) {
      if (!isNumber(row[0])) throw new Error(`the book has a row of ${table} with the number ${JSON.stringify(row[0])}, which is no whole number`);
      if (rows.has(row[0])) throw new Error(`the book has row ${row[0]} of ${table} twice`);
      rows.set(row[0], row);
    }
    return rows;
  }

  /** These rows go and come, the book says. */
  changes(told: unknown): void {
    if (!isFields(told)) throw new Error("its database is no object");
    for (const [table, its] of Object.entries(told)) {
      const { gone = [], new: added = [] } = its as { gone?: Row[]; new?: Row[] }, rows = this.#table(table, []);
      for (const [number] of gone) if (!rows.delete(number)) throw new Error(`the book takes row ${number} out of ${table}, where it is not`);
      this.#table(table, added);
    }
  }

  /** Whether the file is another one than when it was last looked at. */
  get hasChanged(): boolean {
    return this.#stage.files.get(this.#of.file) !== this.#seen;
  }

  /** The first place at which a row is another than in the book. */
  async compared(difference: Difference): Promise<string | undefined> {
    const { asks, file } = this.#of, bytes = this.#stage.files.get(file);
    const program = bytes && new Program(await compiled(), clock);
    let doing = "database: it cannot be opened";
    try {
      if (bytes) program!.open(bytes, bytes.length);
      const there = asks ? Object.keys(asks) : program ? program.ask("select name from sqlite_schema where type = 'table' and name not like 'sqlite_%' order by name", []).values.map(String) : [];
      for (const table of new Set([...this.#known.keys(), ...there])) {
        const question = asks ? asks[table]! : `select rowid as ${quoted(NUMBER)}, * from ${quoted(table)}`;
        doing = `database/${table}: it cannot be asked`;
        const found = program && there.includes(table) ? program.ask(question, []) : { columns: [], values: [] };
        const why = this.#differs(table, found, difference);
        if (why) return why;
      }
    } catch (error) {
      return `${doing}: ${(error as Error).message}`;
    } finally {
      program?.letGo();
    }
    this.#seen = bytes;
    return undefined;
  }

  #differs(table: string, { columns: { length: wide }, values }: { columns: string[]; values: unknown[] }, difference: Difference): string | undefined {
    const at = `database/${table}`, book = [...(this.#known.get(table)?.values() ?? [])].sort(([one], [other]) => inOrder(one, other));
    const now = wide === 0 ? [] : Array.from({ length: values.length / wide }, (_, row) => values.slice(row * wide, (row + 1) * wide));
    const wanted = book[0]?.length ?? wide;
    if (book.length === 0 || now.length === 0) return book.length === now.length ? undefined : `${at}: ${book.length} rows in the book, ${now.length} now`;
    if (wide === wanted - 1) return difference(book.map((row) => row.slice(1)).sort(([one], [other]) => inOrder(one, other)), now, at);
    if (wide !== wanted) return `${at}: a row has ${wanted} values in the book, its number among them, and ${wide} now`;
    const other = now.find(([number]) => !isNumber(number));
    if (other) return `${at}: a row's number is ${JSON.stringify(other[0])} now, which is no whole number`;
    const numbers = new Set<unknown>(), twice = now.find(([number]) => numbers.size === numbers.add(number).size);
    return twice ? `${at}: the number ${twice[0]} stands at two rows now` : difference(byNumber(book), byNumber(now), at);
  }
}
