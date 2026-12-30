// The texts that a plugin's frame is handed, which lie beside worker.js (docs/browser-reader.md). Each is loaded once, when the first plugin needs it. The reader loads them and not the frame, which may load nothing.
import type { Given, Handed } from "./handed.js";
import { type TableName, filesOf } from "./tables.js";

export class PluginFiles {
  readonly #folder: string;
  readonly #load: (address: string) => Promise<string>;
  readonly #texts = new Map<string, Promise<string>>();

  /** @param folder the address of the folder, with a slash at its end */
  constructor(folder: string, load = loaded) {
    [this.#folder, this.#load] = [folder, load];
  }

  /** What a plugin's frame gets.
   * @param tables what the manifest names under `tables` */
  async forPlugin(plugin: Omit<Given, "tables">, tables: readonly TableName[] = []): Promise<Handed> {
    const files = filesOf(tables);
    const [guard, kit, ...texts] = await Promise.all(["plugin-guard.js", "plugin-kit.js", ...files.map((file) => `table-${file}`)].map((name) => this.#text(name)));
    return { guard: guard!, plugin: { kit: kit!, given: { ...plugin, tables: Object.fromEntries(files.map((file, at) => [file, texts[at]!])) } } };
  }

  /** What the frame of a guard alone gets. */
  async forGuard(): Promise<Handed> {
    return { guard: await this.#text("plugin-guard.js"), plugin: null };
  }

  #text(name: string): Promise<string> {
    const text = this.#texts.get(name) ?? this.#load(this.#folder + name);
    this.#texts.set(name, text);
    text.catch(() => this.#texts.delete(name)); // the next plugin tries it again
    return text;
  }
}

async function loaded(address: string): Promise<string> {
  const answer = await fetch(address);
  if (!answer.ok) throw new Error(`${address.split("/").at(-1)} could not be loaded (${answer.status}).`);
  return answer.text();
}
