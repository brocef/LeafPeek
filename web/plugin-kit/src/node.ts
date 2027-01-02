// Runs one plugin's file in Node, for `leafpeek run` on a developer's computer. LeafPeek starts it with one word, what `Given` holds as JSON, and then sends the messages of
// docs/plugins.md, "In another language", one a line. In a web page the frame does the same work.
//
// The plugin is not shut in here: loading.ts takes the names away that a web page does not have either, and that is no protection.
import { COMPUTERS_CLOCK } from "./computers-clock.js";
import { DatabasesOfPlugin } from "./database.js";
import { databasesOnDisk } from "./databases-on-disk.js";
import { Errors, errorRow } from "./errors.js";
import { type Disk, onDisk } from "./files-on-disk.js";
import { Running } from "./kit.js";
import { bytesOf, loadedFrom, textOf, withoutMark } from "./loading.js";
import { LONGEST_FILE, manifestOf } from "./manifest.js";
import type { Draw, Hello, ToPlugin } from "./protocol.js";
import { storeInNode } from "./store-in-node.js";
import { tableTexts } from "./tables.js";

/** What LeafPeek's core read in the manifest, and where things lie (rust/leafpeek/src/with_node.rs). */
interface Given {
  file: string;
  events: string[];
  reads: string[];
  local_settings: string[];
  /** Bytes that the databases of a plugin that comes with LeafPeek may have beside its small files. Null for any other plugin. */
  room_for_databases: number | null;
  /** Whether the plugin keeps a database. */
  database: boolean;
  tables: string[];
  tables_folder: string;
  /** The number of LeafPeek's process. A test that starts this program itself leaves it out. */
  leafpeek?: number;
  /** Of the manifest's text, when LeafPeek read it. */
  manifest: string;
}

interface Bytes {
  length: number;
  subarray(from: number): Bytes;
}
interface Modules {
  "node:buffer": { Buffer: { from(text: string): Bytes } };
  "node:crypto": { createHash(kind: "sha256"): { update(text: string): { digest(how: "hex"): string } }; hash(kind: "sha256", bytes: Uint8Array, how: "buffer"): Uint8Array; randomUUID(): string };
  "node:fs": Disk["fs"] & { readFileSync(file: string, encoding: "utf8"): string; writeSync(to: number, bytes: Bytes): number };
  "node:path": Disk["path"];
  "node:worker_threads": { Worker: new (code: string, how: { eval: true; workerData: unknown }) => { unref(): void } };
  "node:url": { pathToFileURL(file: string): { href: string } };
}
declare const process: {
  argv: string[];
  exit(code: number): never;
  getBuiltinModule<Name extends keyof Modules>(name: Name): Modules[Name];
  /** With 0 it ends nothing, and is an error where there is no such program. */
  kill(program: number, signal: 0): void;
  pid: number;
  platform: string;
  ppid: number;
  on(event: "uncaughtException" | "unhandledRejection", does: (error: unknown) => void): void;
  stdin: AsyncIterable<string> & { setEncoding(encoding: "utf8"): void };
};
/** A clock that never goes back. */
declare const performance: { now(): number };
declare const setImmediate: (does: () => void) => void;

const [OUTPUT, ERRORS] = [1, 2];
/** How long the plugin has to end when LeafPeek is gone, in milliseconds. While LeafPeek runs, it is LeafPeek that ends the program. */
const PATIENCE = 2000;

/** Writes at once and waits until it is taken. So nothing is lost when the program ends, and a plugin that draws more than LeafPeek reads is held up. Gives whether somebody reads it. */
function write(to: number, line: string): boolean {
  const { writeSync } = process.getBuiltinModule("node:fs");
  try {
    for (let left = process.getBuiltinModule("node:buffer").Buffer.from(`${line}\n`); left.length > 0; left = left.subarray(writeSync(to, left))) ;
    return true;
  } catch {
    return false;
  }
}

/** Whether a program with this number runs. One of another user's may not be asked, and is there. */
function isThere(program: number): boolean {
  try {
    process.kill(program, 0);
    return true;
  } catch (error) {
    return (error as { code?: unknown }).code === "EPERM";
  }
}

/**
 * What a thread of its own does: it ends this program when LeafPeek is gone and the plugin never gives way, as in a loop without an end. Until then nothing here
 * could hear that the input has ended. A program whose parent is gone gets another one.
 */
const WATCH = `const { leafpeek, patience } = require("node:worker_threads").workerData;
const looks = setInterval(() => {
  if (process.ppid === leafpeek) return;
  clearInterval(looks);
  setTimeout(() => process.kill(process.pid, "SIGKILL"), patience);
}, 500);`;
const given = JSON.parse(process.argv[2]) as Given;
// On Windows the system itself ends every plugin with LeafPeek, and a program keeps the number of a parent that is gone
if (process.platform !== "win32") new (process.getBuiltinModule("node:worker_threads").Worker)(WATCH, { eval: true, workerData: { leafpeek: given.leafpeek ?? process.ppid, patience: PATIENCE } }).unref();
/** A line that nobody reads any more is lost, and nothing else: what the plugin changed last is still to be saved. */
const log = (line: string): void => void write(ERRORS, withoutMark(line));
const errors = new Errors(log, COMPUTERS_CLOCK.seconds);
// Such as in a timer. In a web page the plugin goes on after one, and Node would end
for (const event of ["uncaughtException", "unhandledRejection"] as const) process.on(event, (error) => errors.met("a function that was called later", error));

let running: Running | undefined;

/** Until it is over no other message is read: the plugin's function may be async. */
async function start(hello: Hello): Promise<void> {
  try {
    const { href } = process.getBuiltinModule("node:url").pathToFileURL(given.file);
    // LeafPeek looked when it started, and the file is read anew at each start of the plugin
    if (bytesOf(href) > LONGEST_FILE) throw new Error(`the plugin's file has more than ${LONGEST_FILE / 1_000_000} MB`);
    const text = textOf(href);
    const manifest = process.getBuiltinModule("node:crypto").createHash("sha256").update(manifestOf(text) ?? "").digest("hex");
    if (manifest !== given.manifest) log("the manifest has changed since LeafPeek started. Start LeafPeek again, so that it reads the new one");
    const { events, reads, local_settings: localSettings, database, room_for_databases: room } = given;
    const [fs, path, crypto] = [process.getBuiltinModule("node:fs"), process.getBuiltinModule("node:path"), process.getBuiltinModule("node:crypto")];
    const tables = tableTexts(given.tables, (file) => fs.readFileSync(path.join(given.tables_folder, file), "utf8"));
    const disk: Disk = { fs, path, windows: process.platform === "win32", run: { number: process.pid, name: crypto.randomUUID().slice(0, 8), isThere } }, folder = hello.data_folder;
    const files = folder ? onDisk(disk, folder, setTimeout, room !== null) : undefined;
    const place = folder ? databasesOnDisk({ disk, folder, after: setTimeout, now: () => performance.now(), sum: (bytes) => crypto.hash("sha256", bytes, "buffer"), program: storeInNode, room }) : undefined;
    const its = new Running(loadedFrom(href, text, log), hello, { where: "program", clock: COMPUTERS_CLOCK, manifest: { events, reads, localSettings, database }, tables, files, databases: (needs) => new DatabasesOfPlugin({ ...needs, place }), log });
    await its.starting;
    running = its;
  } catch (error) {
    // Another start would fail in the same way. So the program stays, and its panel says why
    errors.met("the start", error);
    send({ type: "draw", shapes: [], panel: [errorRow(error)], data: null });
  }
}

const send = (drawing: Draw): void => { if (!write(OUTPUT, JSON.stringify(drawing))) gone(); };

function end(): void {
  const over = running?.receive({ type: "goodbye" }) ?? Promise.resolve(null);
  void over.then(() => {
    errors.flush();
    process.exit(0);
  });
}

let isGone = false;
/** LeafPeek is not there any more. The plugin still has its end, in which what it changed last is saved. */
function gone(): void {
  if (isGone) return;
  isGone = true;
  setTimeout(() => process.exit(1), PATIENCE);
  end();
}

function receive(message: ToPlugin): void | Promise<void> {
  if (message.type === "hello") return start(message);
  if (message.type === "goodbye") return end();
  const drawing = running?.receive(message);
  if (drawing) send(drawing);
}

/** Handles each message by itself, as a web page does: what waits for a promise goes on before the next one, however many arrive together. Nothing more is read meanwhile. */
async function listen(): Promise<void> {
  let rest = "";
  process.stdin.setEncoding("utf8");
  for await (const text of process.stdin) {
    const lines = (rest + text).split("\n");
    rest = lines.pop() ?? "";
    for (const line of lines) {
      let message: ToPlugin;
      try {
        message = JSON.parse(line) as ToPlugin;
      } catch {
        log("LeafPeek sent a message that cannot be read");
        process.exit(1);
      }
      await receive(message);
      await new Promise<void>((over) => setImmediate(over));
    }
  }
}

void listen().finally(gone);
