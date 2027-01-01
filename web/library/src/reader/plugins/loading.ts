// Plugins that the player loads from files, on the worker's side: which questions of the page LeafPeek answers, and what is found out before the first of them runs. What becomes of them is decided in LeafPeek's program
// (rust/host/src/in_browser.rs and plugins/loaded.rs).
import { Broke } from "../broke.js";

/** What a file holds, before any of its code runs. */
export interface PluginFile {
  name: string;
  /** As the file itself gives it. One that stands in for another plugin is shown with that one's. */
  title: string;
  version: string;
  /** Of the whole file. `load` takes only the file that was looked at. */
  checksum: string;
  /** The title of LeafPeek's own plugin whose place it takes, or null. */
  stands_in_for: string | null;
  /** The panels of the game that it reads, and the events that it is told of. */
  reads: string[];
  events: string[];
  /** It is told of every picture. */
  every_picture: boolean;
  /** It gets the names of other players. */
  sees_names: boolean;
  /** It keeps a database. */
  database: boolean;
  /** Bytes that it may keep. */
  keeps: number;
  /** The one with this name that is loaded already, or null. */
  before: { title: string; version: string } | null;
  /** The title of an earlier plugin with this name, whose file is gone and whose data or settings are still there, or null. This one would get them. */
  left_by: string | null;
  /** What it asks for beyond that one, or all that it asks for when there is none: `reads:shop`, `events:died`, `every_picture`, `names`, `database`; `title`, when it has another one than that; and `data`, with `left_by`. The player has to see each. */
  new: string[];
  /** Whether what LeafPeek's own plugin has kept can be copied for it. */
  copy: boolean;
  /** Why not, or null. */
  why_no_copy: string | null;
}

/** One plugin of which something is kept. */
export interface PluginKept {
  name: string;
  /** As its file gives it, or gave it before it was removed. Null where nobody knows it. */
  title: string | null;
  version: string | null;
  stands_in_for: string | null;
  /** LeafPeek's own runs in its place. */
  aside: boolean;
  /** Why it does not run, in words. Empty when it does, or when the player wanted it so. */
  why: string;
  /** What it would get beyond what the player has agreed to, in the words of `PluginFile.new`. It does not run before they agree. */
  asks: string[];
  /** It has its place and is on. */
  on: boolean;
  /** The title under which LeafPeek shows it and with which `why` can begin. Null while it has no place. */
  called: string | null;
  /** It keeps a database and has not begun for a while: it opens its records. No problem. */
  starting: boolean;
  /** Milliseconds that it needs for a drawing, on average over the last ones. Null while that is not known. */
  takes: number | null;
  /** Its file is there, and not only what it had kept. */
  there: boolean;
  files: number;
  bytes: number;
}

/** One of LeafPeek's own plugins, for the same page. */
export interface PluginOwn {
  name: string;
  title: string;
  on: boolean;
  /** One from a file has its place. */
  replaced: boolean;
  /** Empty when there is none. */
  problem: string;
  /** As above. */
  starting: boolean;
  takes: number | null;
}

/** What a page can ask, and what it is answered. A refusal comes as words for the player. */
export interface PluginAsks {
  /** `apart`: whether this browser keeps such plugins apart, so that they may run. Null while that is not known; `look` finds it out. */
  list: { given: object; answer: { apart: boolean | null; plugins: PluginKept[]; own: PluginOwn[] } };
  look: { given: { file: ArrayBuffer }; answer: PluginFile };
  /** `agreed`: all of `new`, once the player has seen it. */
  load: { given: { file: ArrayBuffer; checksum: string; agreed: string[]; copy: boolean }; answer: null };
  /** Starts one that is kept, without its file: one that stands aside, was stopped or turned off, or that would get more than was agreed to. `agreed`: all of its `asks`, once the player has seen it. */
  start: { given: { name: string; agreed: string[] }; answer: null };
  /** LeafPeek's own runs again. The other one keeps what it has, and is back with `start`, or when its file is loaded again. */
  go_back: { given: { name: string }; answer: null };
  /** With `data`, all that it has kept goes too. */
  remove: { given: { name: string; data: boolean }; answer: null };
}
export type PluginAsk = { [Does in keyof PluginAsks]: { does: Does } & PluginAsks[Does]["given"] }[keyof PluginAsks];
export type PluginAnswer = { answer: PluginAsks[keyof PluginAsks]["answer"] } | { why: string };

/** What is asked of LeafPeek's program. Each throws an error with the reason when it refuses. */
export interface LoadsPlugins {
  /** Says whether this browser keeps plugins from files apart. Before that none of them runs. */
  apart(does: boolean): void;
  plugins_from_files(): string;
  /** Without `asked` the file is only looked at. */
  plugin_file(file: ArrayBuffer, asked?: string): string;
  start_kept(name: string, agreed: readonly string[]): void;
  go_back(name: string): void;
  remove_plugin(name: string, data: boolean): void;
  handle(): string;
}

/** Does something with LeafPeek's program between two steps. What it gives is a step's answer, or empty. False when LeafPeek ends or has ended, and nothing was done. */
export type Does = (asks: () => string) => boolean;

const NOT_THERE = "LeafPeek does not run at the moment.";

export class Loading {
  private reader: LoadsPlugins | null = null;
  private does: Does = () => false;
  /** This browser keeps them apart. Only that is kept, and only here: it does not change while this worker lives. A no can be a browser that was too busy, and is asked anew when the player tries again. */
  private apart = false;
  private finding: Promise<boolean> | null = null;

  /** @param keeps finds out whether this browser keeps them apart
   * @param changed something is to be saved */
  constructor(private readonly keeps: () => Promise<boolean>, private readonly changed: () => void) {}

  /** This LeafPeek runs from now on. The one before it, if any, has ended. */
  is(reader: LoadsPlugins, does: Does): void {
    this.reader = reader;
    this.does = does;
    this.finding = null; // whatever tried it has ended with the plugins of the one before
    if (this.apart) reader.apart(true);
    else if ((JSON.parse(reader.plugins_from_files()) as PluginAsks["list"]["answer"]).plugins.some(({ there }) => there)) void this.found();
  }

  /** Finds it out, and tells LeafPeek. */
  private async found(): Promise<void> {
    for (;;) {
      if (this.apart) return;
      const reader = this.reader!, finding = (this.finding ??= this.keeps()), apart = await finding;
      if (reader !== this.reader) continue; // a new LeafPeek asks anew, since the frame in which it was tried is gone
      if (this.finding !== finding) return; // another one who waited has told it
      this.finding = null;
      this.apart = apart;
      this.does(() => {
        reader.apart(apart);
        return reader.handle();
      });
      return;
    }
  }

  /** Never fails: a fault of LeafPeek's program is for whoever runs it. */
  async ask(ask: PluginAsk, tell: (answer: PluginAnswer) => void): Promise<void> {
    if (!this.reader) return tell({ why: NOT_THERE });
    // First of all, before anything of the file is taken
    if (ask.does === "look" || ask.does === "load" || ask.does === "start") await this.found();
    const done = this.does(() => {
      const reader = this.reader!;
      let answer: PluginAsks[keyof PluginAsks]["answer"];
      try {
        answer = answered(reader, ask);
      } catch (error) {
        tell({ why: (error as Error).message });
        if (error instanceof Broke) throw error;
        return "";
      }
      tell({ answer });
      if (ask.does === "list" || ask.does === "look") return "";
      const step = reader.handle();
      this.changed();
      return step;
    });
    if (!done) tell({ why: NOT_THERE });
  }
}

function answered(reader: LoadsPlugins, ask: PluginAsk): PluginAsks[keyof PluginAsks]["answer"] {
  if (ask.does === "list") return JSON.parse(reader.plugins_from_files());
  if (ask.does === "look") return JSON.parse(reader.plugin_file(ask.file));
  if (ask.does === "load") reader.plugin_file(ask.file, JSON.stringify({ checksum: ask.checksum, agreed: ask.agreed, copy: ask.copy }));
  else if (ask.does === "start") reader.start_kept(ask.name, ask.agreed);
  else if (ask.does === "go_back") reader.go_back(ask.name);
  else reader.remove_plugin(ask.name, ask.data);
  return null;
}
