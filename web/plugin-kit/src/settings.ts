import type { Settings } from "./messages.js";
import { FOR_PRINTING, behind } from "./missing.js";
import { noSuch } from "./words.js";

type Value = string | number | boolean;

/** Settings as a plugin has them: one object for as long as it runs, which the plugin can only read. Its names are those of the start, since LeafPeek always sends every setting. */
export class HeldSettings {
  readonly #held = new Map<string, Value>();
  readonly settings: Settings;

  /** `local`: the names of those that are there only in local development. */
  constructor(given: Settings = {}, local: readonly string[] = []) {
    const refuse = (): never => { throw new TypeError("the settings are the player's: a plugin can only read them"); };
    const names = Object.keys(given);
    const missing = (name: string): never => {
      if (local.includes(name)) throw new TypeError(`the setting ${name} is there only in local development, since the manifest says "local: true" of it, and never in a web page. Ask \`"${name}" in settings\` before you read it`);
      throw new TypeError(noSuch("setting", name, names));
    };
    // Each is a function, which Node would print in place of the value
    const answers = { [FOR_PRINTING]: () => Object.fromEntries(this.#held) };
    this.settings = Object.create(behind(missing, { answers, set: refuse })) as Settings;
    for (const [name, value] of Object.entries(given)) {
      this.#held.set(name, value);
      Object.defineProperty(this.settings, name, { enumerable: true, get: () => this.#held.get(name), set: refuse });
    }
    Object.preventExtensions(this.settings);
  }

  become(given: Settings): void {
    for (const [name, value] of Object.entries(given)) if (this.#held.has(name)) this.#held.set(name, value);
  }
}
