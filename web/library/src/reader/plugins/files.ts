// The texts that a plugin's frame is handed, which lie beside worker.js (docs/browser-reader.md). Each is loaded once, when the first plugin needs it. The reader loads them and not the frame, which may load nothing.
import type { Given, Handed } from "./handed.js";
import { type TableName, filesOf } from "./tables.js";

/** Milliseconds in which a file has to come. The largest table is some MB. */
const LONGEST = 60_000;
/** The page's frame loads this one, and says nothing when it is not there. */
const FRAME = "plugin-frame.html";

/** Loads a text. `anew`: from the site, and not from what the browser keeps. */
type Load = (address: string, anew: boolean) => Promise<string>;

export class PluginFiles {
  readonly #folder: string;
  readonly #load: Load;
  readonly #texts = new Map<string, Promise<string>>();

  /** @param folder the address of the folder, with a slash at its end */
  constructor(folder: string, load: Load = loaded) {
    [this.#folder, this.#load] = [folder, load];
  }

  /** What a plugin's frame gets.
   * @param tables what the manifest names under `tables` */
  async forPlugin(plugin: Omit<Given, "tables">, tables: readonly TableName[] = []): Promise<Handed> {
    const files = filesOf(tables);
    const [, guard, kit, ...texts] = await Promise.all([this.#frame(), ...["plugin-guard.js", "plugin-kit.js", ...files.map((file) => `table-${file}`)].map((name) => this.#text(name))]);
    return { guard: guard!, plugin: { kit: kit!, given: { ...plugin, tables: Object.fromEntries(files.map((file, at) => [file, texts[at]!])) } } };
  }

  /** What the frame of a guard alone gets. */
  async forGuard(): Promise<Handed> {
    const [, guard] = await Promise.all([this.#frame(), this.#text("plugin-guard.js")]);
    return { guard, plugin: null };
  }

  /** Whether the site still has the frame's file: an older version's are gone once the site has a new one. It is asked each time, since the other files are kept here. Without a connection nobody knows, and the browser may still have it. */
  async #frame(): Promise<void> {
    try {
      await this.#load(this.#folder + FRAME, true);
    } catch (error) {
      if (!(error instanceof TypeError)) throw error; // `fetch` says so when the site cannot be reached
    }
  }

  #text(name: string): Promise<string> {
    const text = this.#texts.get(name) ?? this.#load(this.#folder + name, false);
    this.#texts.set(name, text);
    text.catch(() => this.#texts.delete(name)); // the next plugin tries it again
    return text;
  }
}

async function loaded(address: string, anew: boolean): Promise<string> {
  const name = address.split("/").at(-1);
  try {
    const answer = await fetch(address, { signal: AbortSignal.timeout(LONGEST), ...(anew && { cache: "no-store" as const }) });
    if (!answer.ok) throw new Error(`${name} could not be loaded (${answer.status}).`);
    return await answer.text();
  } catch (error) {
    if ((error as Error).name !== "TimeoutError") throw error;
    throw new Error(`${name} did not come within ${LONGEST / 1000} seconds.`);
  }
}
