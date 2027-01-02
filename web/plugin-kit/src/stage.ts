// Where a test plays a plugin.
import { inMemory, laid } from "./files-in-memory.js";
import { DatabasesOfPlugin } from "./database.js";
import { databasesInMemory } from "./databases-in-memory.js";
import { Running } from "./kit.js";
import type { LeafPeek, Plugin } from "./leafpeek.js";
import { notNamed } from "./manifest.js";
import { type Known, lookAtSettings } from "./declared.js";
import { namedRightly, withoutMark } from "./loading.js";
import type { Settings, State } from "./messages.js";
import { PANELS_OF_READERS, PANELS_OF_VALUES } from "./panels.js";
import type { Draw, ToPlugin } from "./protocol.js";
import { type TableTexts, textsFor } from "./tables.js";
import { storeInNode } from "./store-in-node.js";
import { type PluginFile, type Tested, testedOf } from "./tested.js";
import { noSuch } from "./words.js";

export interface With {
  /** The plugin's settings, where they are others than the manifest's defaults. For a function without a manifest a test has to name all that the plugin reads. */
  settings?: Settings;
  /** The text of the manifest, for a plugin that is given as a function: without the lines around it. */
  manifest?: string;
  /** The game's tables that the plugin uses, by `tableTexts`. Of these the plugin gets those that its manifest names, and without a manifest all. */
  tables?: TableTexts;
  /** The plugin's files, by their names, as they lie there before it starts. */
  files?: Readonly<Record<string, string | Uint8Array>>;
  /** Bytes that the files may have together, and a database with them. Without it 5,000,000, as a plugin from a file has. With less a test can see what its plugin does when there is no room. */
  room?: number;
  /** Where the plugin believes to run. Without it "page". */
  where?: LeafPeek["where"];
  /** The date and time, with its zone, at LeafPeek's time 0. It goes on with the time of the messages. Without it noon of the first day of 2026, in UTC. */
  date?: string;
  /** Whether it is LeafPeek's development mode, in which `report` is asked for. */
  development?: boolean;
}

const WITH = ["settings", "manifest", "tables", "files", "room", "where", "date", "development"];

/** One plugin, with clocks that stand still between messages. @internal */
export class Stage {
  readonly log: string[] = [];
  readonly manifest?: Known;
  date = "2026-01-01T12:00:00+00:00";
  seconds = 0;
  readonly #plugin: Tested["plugin"];
  readonly #given: With;
  /** The settings that the manifest declares, as far as LeafPeek hands them over there. */
  readonly #declared: Known["settings"];
  /** Those that the plugin has now. */
  #settings: Settings = {};
  running: Running | undefined;
  readonly files: Map<string, Uint8Array>;
  /** The names at which a folder lies in a file's place. */
  readonly folders = new Set<string>();
  /** What a database waits for that takes longer than a second, by the clock of the messages. */
  #later: { at: number; does: () => void }[] = [];
  /** In LeafPeek a change goes over within a second, and here at once, so that a test finds it after each message. */
  readonly #after = (does: () => void, milliseconds: number): void => {
    if (milliseconds <= 1000) void Promise.resolve().then(does);
    else this.#later.push({ at: this.seconds + milliseconds / 1000, does });
  };
  readonly #write = (line: string): void => { this.log.push(withoutMark(line)); };

  constructor(plugin: Plugin | PluginFile, given: With) {
    const strange = Object.keys(given).find((name) => !WITH.includes(name));
    if (strange !== undefined) throw new TypeError(`the third argument: ${noSuch("field", strange, WITH, true)}`);
    this.#given = given;
    this.files = laid(given.files);
    ({ plugin: this.#plugin, manifest: this.manifest } = namedRightly(() => testedOf(plugin, given.manifest, this.#write)));
    // A page has none of the settings that are for the player's own computer
    this.#declared = new Map([...(this.manifest?.settings ?? [])].filter(([, { local }]) => !local || given.where === "program"));
  }

  tell(message: ToPlugin): Draw | null | Promise<null> {
    const due = this.#later.filter(({ at }) => at <= this.seconds);
    this.#later = this.#later.filter(({ at }) => at > this.seconds);
    for (const { does } of due) does();
    if (message.type === "hello" || !this.running) {
      const { settings, where = "page", development, tables } = this.#given;
      const hello = message.type === "hello" ? message : { type: "hello" as const, settings, development };
      const clock = { seconds: () => this.seconds, date: () => this.date };
      if (this.manifest) lookAtSettings(hello.settings ?? {}, this.#declared);
      this.#settings = { ...Object.fromEntries([...this.#declared].map(([name, its]) => [name, its.default])), ...hello.settings };
      const texts = this.manifest ? textsFor(this.manifest.tables, tables) : tables;
      this.running = namedRightly(() => new Running(this.#plugin(), { ...hello, settings: this.#settings }, { where, clock, manifest: this.manifest, tables: texts, files: inMemory(this.files, this.folders, this.#given.room), databases: (needs) => new DatabasesOfPlugin({ ...needs, place: databasesInMemory(this.files, { program: storeInNode, after: this.#after, room: this.#given.room, folders: this.folders }) }), log: this.#write }));
      if (message.type === "hello") return null;
    }
    if (message.type === "settings") {
      const strange = Object.keys(message.settings).find((name) => !Object.hasOwn(this.#settings, name));
      if (strange !== undefined) throw new TypeError(`the test's settings: ${noSuch("setting", strange, Object.keys(this.#settings), true)}`);
      if (this.manifest) lookAtSettings(message.settings, this.#declared);
    }
    return this.running.receive(this.manifest && (message.type === "state" || message.type === "now") ? portion(message, this.manifest) : message);
  }
}

/** A state without what belongs to panels that the manifest does not name, as LeafPeek sends it (rust/host/src/plugins/portion.rs). */
function portion<S extends State>(state: S, manifest: Known): S {
  // One that LeafPeek does not know it gives to nobody, and one in a test is a mistake that the types tell of
  const isGiven = (panels: Readonly<Record<string, readonly string[]>>, name: string): boolean => Object.hasOwn(panels, name) && notNamed(panels[name], manifest).length === 0;
  const values = Object.fromEntries(Object.entries(state.values).filter(([name]) => isGiven(PANELS_OF_VALUES, name)));
  return { ...state, values, unread: state.unread.filter(({ reader }) => isGiven(PANELS_OF_READERS, reader)) };
}
