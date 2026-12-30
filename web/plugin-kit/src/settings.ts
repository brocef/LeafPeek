import type { Settings } from "./messages.js";

/** Settings as a plugin has them: one object for as long as it runs, which the plugin can only read. */
export class HeldSettings {
  readonly #held: Record<string, string | number | boolean> = {};
  readonly settings: Settings;

  constructor(given: Settings = {}) {
    this.become(given);
    const refuse = (): never => { throw new TypeError("the settings are the player's: a plugin can only read them"); };
    this.settings = new Proxy(this.#held, { set: refuse, defineProperty: refuse, deleteProperty: refuse, setPrototypeOf: refuse, preventExtensions: refuse });
  }

  become(given: Settings): void {
    for (const name of Object.keys(this.#held)) if (!(name in given)) delete this.#held[name];
    Object.assign(this.#held, given);
  }
}
