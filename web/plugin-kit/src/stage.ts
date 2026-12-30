// Where a test plays a plugin.
import { Running } from "./kit.js";
import type { LeafPeek, Plugin } from "./leafpeek.js";
import { notNamed } from "./manifest.js";
import type { Draw, Settings, State, ToPlugin } from "./messages.js";
import { PANELS_OF_READERS, PANELS_OF_VALUES } from "./panels.js";
import { type TableTexts, textsFor } from "./tables.js";
import { type Known, type PluginFile, testedOf } from "./tested.js";

export interface With {
  /** The plugin's settings, where they are others than the manifest's defaults. For a function without a manifest a test has to name all that the plugin reads. */
  settings?: Settings;
  /** The text of the manifest, for a plugin that is given as a function: without the lines around it. */
  manifest?: string;
  /** The game's tables that the plugin uses, by `tableTexts`. Of these the plugin gets those that its manifest names, and without a manifest all. */
  tables?: TableTexts;
  /** Where the plugin believes to run. Without it "page". */
  where?: LeafPeek["where"];
  /** The date and time, with its zone, at LeafPeek's time 0. It goes on with the time of the messages. Without it noon of the first day of 2026, in UTC. */
  date?: string;
  /** Whether it is LeafPeek's development mode, in which `report` is asked for. */
  development?: boolean;
}

/** One plugin, with clocks that stand still between messages. @internal */
export class Stage {
  readonly log: string[] = [];
  readonly manifest?: Known;
  date = "2026-01-01T12:00:00+00:00";
  seconds = 0;
  readonly #plugin: Plugin;
  readonly #given: With;
  #running: Running | undefined;

  constructor(plugin: Plugin | PluginFile, given: With) {
    this.#given = given;
    ({ plugin: this.#plugin, manifest: this.manifest } = testedOf(plugin, given.manifest));
  }

  tell(message: ToPlugin): Draw | null | Promise<null> {
    if (message.type === "hello" || !this.#running) {
      const { settings, where = "page", development, tables } = this.#given;
      const hello = message.type === "hello" ? message : { type: "hello" as const, settings, development };
      const clock = { seconds: () => this.seconds, date: () => this.date };
      const all = { ...hello, settings: { ...this.manifest?.settings, ...hello.settings } };
      this.#running = new Running(this.#plugin, all, { where, clock, manifest: this.manifest, tables: this.manifest ? textsFor(this.manifest.tables, tables) : tables, log: (line) => this.log.push(line) });
      if (message.type === "hello") return null;
    }
    return this.#running.receive(this.manifest && (message.type === "state" || message.type === "now") ? portion(message, this.manifest) : message);
  }
}

/** A state without what belongs to panels that the manifest does not name, as LeafPeek sends it (rust/host/src/plugins/portion.rs). */
function portion<S extends State>(state: S, manifest: Known): S {
  // One that LeafPeek does not know it gives to nobody, and one in a test is a mistake that the types tell of
  const isGiven = (panels: Readonly<Record<string, readonly string[]>>, name: string): boolean => Object.hasOwn(panels, name) && notNamed(panels[name], manifest).length === 0;
  const values = Object.fromEntries(Object.entries(state.values).filter(([name]) => isGiven(PANELS_OF_VALUES, name)));
  return { ...state, values, unread: state.unread.filter(({ reader }) => isGiven(PANELS_OF_READERS, reader)) };
}
