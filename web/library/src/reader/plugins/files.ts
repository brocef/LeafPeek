// The texts that a plugin's frame is handed, which lie beside worker.js (docs/browser-reader.md). Each is loaded once, when the first plugin needs it. The reader loads them and not the frame, which may load nothing.
import type { Given, Handed } from "./handed.js";
import { type TableName, filesOf } from "./tables.js";

/** Milliseconds in which a file has to come. The largest table is some MB. */
const LONGEST = 60_000;
/** The page's frame loads this one, and says nothing when it is not there. */
const FRAME = "plugin-frame.html";
/** What a plugin gets besides whose manifest says `database: true`, and no other one: what the kit has for it, and SQLite's program. */
const FOR_A_DATABASE = ["plugin-database.js", "plugin-store.wasm"];

/** Loads a file. `anew`: from the site, and not from what the browser keeps. */
type Load = (address: string, anew: boolean) => Promise<ArrayBuffer>;

/** Two scripts as one, in which the first is done before the second begins. */
function joined(first: ArrayBuffer, second: ArrayBuffer): ArrayBuffer {
  const both = new Uint8Array(first.byteLength + 1 + second.byteLength);
  both.set(new Uint8Array(first));
  both[first.byteLength] = 10; // a line's end
  both.set(new Uint8Array(second), first.byteLength + 1);
  return both.buffer;
}

const textOf = (bytes: ArrayBuffer): string => new TextDecoder().decode(bytes);

export class PluginFiles {
  readonly #folder: string;
  readonly #load: Load;
  readonly #files = new Map<string, Promise<ArrayBuffer>>();

  /** @param folder the address of the folder, with a slash at its end */
  constructor(folder: string, load: Load = loaded) {
    [this.#folder, this.#load] = [folder, load];
  }

  /** What a plugin's frame gets.
   * @param tables what the manifest names under `tables` */
  async forPlugin(plugin: Omit<Given, "tables" | "store">, tables: readonly TableName[] = []): Promise<Handed> {
    const files = filesOf(tables);
    const all = (names: string[]): Promise<ArrayBuffer[]> => Promise.all(names.map((name) => this.#file(name)));
    const [[guard, kit], its, [script, store]] = await Promise.all([all(["plugin-guard.js", "plugin-kit.js"]), all(files.map((file) => `table-${file}`)), all(plugin.manifest.database ? FOR_A_DATABASE : []), this.#frame()]);
    // Copies, since they are handed over and gone from here then
    return { guard: textOf(guard!), plugin: { kit: script ? joined(script, kit!) : kit!.slice(0), given: { ...plugin, tables: Object.fromEntries(files.map((file, at) => [file, its[at]!.slice(0)])), ...(store && { store: store.slice(0) }) } } };
  }

  /** What the frame of a guard alone gets. */
  async forGuard(): Promise<Handed> {
    const [, guard] = await Promise.all([this.#frame(), this.#file("plugin-guard.js")]);
    return { guard: textOf(guard), plugin: null };
  }

  /** Whether the site still has the frame's file: an older version's are gone once the site has a new one. It is asked each time, since the other files are kept here. Without a connection nobody knows, and the browser may still have it. */
  async #frame(): Promise<void> {
    try {
      await this.#load(this.#folder + FRAME, true);
    } catch (error) {
      if (!(error instanceof TypeError)) throw error; // `fetch` says so when the site cannot be reached
    }
  }

  #file(name: string): Promise<ArrayBuffer> {
    const file = this.#files.get(name) ?? this.#load(this.#folder + name, false);
    this.#files.set(name, file);
    file.catch(() => this.#files.delete(name)); // the next plugin tries it again
    return file;
  }
}

async function loaded(address: string, anew: boolean): Promise<ArrayBuffer> {
  const name = address.split("/").at(-1);
  try {
    const answer = await fetch(address, { signal: AbortSignal.timeout(LONGEST), ...(anew && { cache: "no-store" as const }) });
    if (!answer.ok) throw new Error(`${name} could not be loaded (${answer.status}).`);
    return await answer.arrayBuffer();
  } catch (error) {
    if ((error as Error).name !== "TimeoutError") throw error;
    throw new Error(`${name} did not come within ${LONGEST / 1000} seconds.`);
  }
}
