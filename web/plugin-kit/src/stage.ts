// Where a test plays a plugin.
import { type Around, type Plugin, Running } from "./kit.js";
import type { Draw, Settings, ToPlugin } from "./messages.js";
import type { TableTexts } from "./tables.js";

export interface With {
  /** The plugin's settings. A test has to name all that the plugin reads, since the kit does not know the defaults in the manifest. */
  settings?: Settings;
  /** The game's tables that the plugin uses, by `tableTexts`. A test names them too, as its manifest does. */
  tables?: TableTexts;
  /** Where the plugin believes to run. Without it "page". */
  where?: Around["where"];
  /** The date and time that `leafpeek.clock.date()` gives. */
  date?: string;
  /** What `leafpeek.clock.seconds()` gives until the first state, whose `time` it gives from then on. */
  seconds?: number;
}

/** One plugin, with a clock that stands still between messages. @internal */
export class Stage {
  readonly log: string[] = [];
  date: string;
  seconds: number;
  #running: Running | undefined;

  constructor(private readonly plugin: Plugin, private readonly given: With) {
    this.date = given.date ?? "2026-01-01T12:00:00+00:00";
    this.seconds = given.seconds ?? 0;
  }

  /** `seconds`: what the clock says from now on. Without it a state sets it to its own time. */
  tell(message: ToPlugin, seconds?: number): Draw | null {
    this.seconds = seconds ?? (message.type === "state" || message.type === "now" ? message.time : this.seconds);
    if (message.type === "hello" || !this.#running) {
      const clock = { seconds: () => this.seconds, date: () => this.date };
      const hello = message.type === "hello" ? message : { type: "hello" as const, settings: this.given.settings };
      this.#running = new Running(this.plugin, hello, { where: this.given.where ?? "page", clock, tables: this.given.tables, log: (line) => this.log.push(line) });
      if (message.type === "hello") return null;
    }
    return this.#running.receive(message);
  }
}
