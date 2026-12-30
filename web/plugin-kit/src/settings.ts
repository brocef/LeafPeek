import type { Settings } from "./messages.js";
import { behind } from "./missing.js";
import { noSuch } from "./words.js";

type Value = string | number | boolean;

/** Settings as a plugin has them: one object for as long as it runs, which the plugin can only read. Its names are those of the start, since LeafPeek always sends every setting. */
export class HeldSettings {
  readonly #held = new Map<string, Value>();
  readonly settings: Settings;

  constructor(given: Settings = {}) {
    const refuse = (): never => { throw new TypeError("the settings are the player's: a plugin can only read them"); };
    const names = Object.keys(given);
    this.settings = Object.create(behind((name) => { throw new TypeError(noSuch("setting", name, names)); }, { set: refuse })) as Settings;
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
