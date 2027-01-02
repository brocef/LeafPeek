// Opens a file as a database: looks at all that SQLite itself would not notice, and has SQLite check the rest. Until all of it is right nothing can be asked or changed, and nothing is ever written here.
import type { Lies } from "./database-place.js";
import { type Module, Program } from "./database-program.js";
import { databaseError, isDatabaseError } from "./database-error.js";
import type { DatabaseError } from "./own-database.js";
import type { FileRecord } from "./own-files.js";

const FIRST_LINE = "SQLite format 3\0";
/** Bytes at the beginning of each database that say what it is. */
const HEADER = 100;
/** What SQLite lays beside a database in which it writes. */
export const JOURNALS = ["-journal", "-wal"];

const STAYS = 'It was not opened, and stays as it is. leafpeek.files.move can put it aside, under another name that ends in ".sqlite3"';
const damaged = (why: string, cause?: unknown): DatabaseError => databaseError("damaged", `the file is no database that can be read: ${why}. ${STAYS}`, cause);
const notUsable = (why: string, cause: unknown): DatabaseError =>
  databaseError("not usable", `SQLite as it is here cannot use the file, though nothing shows that it is damaged: ${why}. Perhaps a newer SQLite or another program made it. ${STAYS}`, cause);
const journal = (why: string): DatabaseError => databaseError("journal", `${why}. The file was not opened, and stays as it is`);

/** Whether there is a journal with something in it. Then the file alone may be half written. */
export function lookForJournals(name: string, files: readonly FileRecord[]): void {
  if (files.some((file) => file.size > 0 && JOURNALS.some((ending) => file.name === name + ending))) throw journal("a journal lies beside this file, so the file alone may be half written: another program, such as version 0.4.0 of LeafPeek, may have been stopped while it wrote. Open it there once more, by which SQLite puts it right. Some programs keep their journal all the same: `pragma journal_mode = delete` there takes it away");
}

/** What the file's own first bytes say, against what there is. */
function lookAtHeader(file: Uint8Array): void {
  const header = new DataView(file.buffer, file.byteOffset, file.byteLength);
  if (file.length < HEADER || [...FIRST_LINE].some((letter, at) => file[at] !== letter.charCodeAt(0))) throw damaged("it does not begin as one of SQLite does");
  const two = header.getUint16(16), page = two === 1 ? 65_536 : two;
  if (page < 512 || (page & (page - 1)) !== 0) throw damaged("the size of its pages is none that SQLite has");
  // 2 says that it is changed through a second file, which cannot be here. LeafPeek never made such a one
  if (file[18] === 2 || file[19] === 2) throw journal("another program keeps the changes of this file in a second one (SQLite calls that WAL), which cannot be done here. `pragma journal_mode = delete` in that program puts them into the file");
  if (file.length % page !== 0) throw damaged("it ends in the middle of a page");
  // SQLite sees no page too many. Its number of pages is right only where the same change wrote it that was the last
  const pages = header.getUint32(28), isRight = pages > 0 && header.getUint32(24) === header.getUint32(92);
  if (isRight && pages * page !== file.length) throw damaged(`it has ${file.length / page} pages, and says itself that it has ${pages}`);
}

/** A new copy of SQLite's program with this file in it. An empty one counts as a new database, as for SQLite. */
export function opened(module: Module, { bytes, mayBecome }: Lies, now: () => number): Program {
  const file = bytes ?? new Uint8Array();
  if (file.length > 0) lookAtHeader(file);
  const program = new Program(module, now);
  try {
    program.open(file, mayBecome);
  } catch (error) {
    if (isDatabaseError(error) && error.kind === "damaged") throw damaged(error.message, error);
    if (isDatabaseError(error) && error.kind === "refused") throw notUsable(error.message, error); // nothing of it comes from the plugin
    throw error;
  }
  return program;
}
