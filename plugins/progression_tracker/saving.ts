// The Tracker's files: the session that goes on in `current.json`, and a line for each that has ended in `sessions.jsonl`.
//
// This is the part of the plan's step 4a: it reads and writes as long as nothing goes wrong. Step 4b writes it anew, by section 5 of the spec. Until then no player has this plugin.
import type { FileError, PluginFiles } from "@leafpeek/plugin-kit";
import { type KeptSession, isKept } from "./kept.js";

const [CURRENT, LIST] = ["current.json", "sessions.jsonl"];
const LINE_FEED = 10;

/** What was kept from before, and what the player has to know of it. */
export interface Opened {
  kept: KeptSession | null;
  notice: string;
}

export class Saving {
  readonly #files: PluginFiles;
  /** False when current.json could not be opened, or was damaged and could not be moved aside, so it must not be written over. */
  #keeps = true;
  /** Is kept once all that was begun is done. One thing is done after the other. */
  #last: Promise<void> = Promise.resolve();
  readonly #refused: () => void;

  /** @param refused is called when something could not be written */
  constructor(files: PluginFiles, refused: () => void) {
    this.#files = files;
    this.#refused = refused;
  }

  /** The session that was kept. A damaged one is set aside. */
  async open(): Promise<Opened> {
    let text: string | null = "";
    try {
      text = await this.#files.read(CURRENT);
    } catch (error) {
      if ((error as FileError).reason !== "no text") {
        // It is there, but it cannot be opened: what it holds is not known
        this.#keeps = false;
        return { kept: null, notice: "the kept session could not be opened (LeafPeek could not read the file); it is not written over this run" };
      }
    }
    if (text === null) return { kept: null, notice: "" };
    const kept = valueOf(text);
    if (isKept(kept)) return { kept, notice: "kept from before; click Resume to go on" };
    try {
      return { kept: null, notice: `the kept session could not be read; it is kept as ${await this.#setAside()}` };
    } catch {
      this.#keeps = false;
      return { kept: null, notice: "the kept session could not be read or moved aside (LeafPeek could not move the file); it is not written over this run" };
    }
  }

  /** Moves current.json to the first name that is free, for a person to look at. Gives that name. */
  async #setAside(): Promise<string> {
    const names = (await this.#files.list()).map(({ name }) => name);
    for (let number = 1; ; number += 1) {
      const name = `current-damaged${number === 1 ? "" : `-${number}`}.json`;
      if (names.includes(name)) continue;
      await this.#files.move(CURRENT, name);
      return name;
    }
  }

  /** Whether a session with its end has its line in the list. */
  async isInTheList(ended: KeptSession): Promise<boolean> {
    const list = await this.#files.read(LIST).catch(() => null), line = JSON.stringify(ended);
    return (list ?? "").replace(/^\ufeff/, "").split(/[\r\n]/).some((one) => JSON.stringify(valueOf(one)) === line);
  }

  #then(does: () => Promise<void>): void {
    this.#last = this.#last.then(does).catch(this.#refused);
  }

  /** Writes the session that goes on, so that a crash does not lose it. */
  keep(session: KeptSession): void {
    const text = JSON.stringify(session);
    if (this.#keeps) this.#then(() => this.#files.write(CURRENT, text));
  }

  /** Adds an ended session to the list, and takes it out of current.json. */
  putAway(ended: KeptSession): void {
    const line = `${JSON.stringify(ended)}\n`;
    this.#then(async () => {
      const last = (await this.#files.readBytes(LIST))?.at(-1);
      await this.#files.append(LIST, last === undefined || last === LINE_FEED ? line : `\n${line}`); // the last line can be only half there
    });
    this.clear();
  }

  /** Removes current.json. */
  clear(): void {
    if (this.#keeps) this.#then(() => this.#files.remove(CURRENT));
  }

  /** Is kept once all is written. */
  done(): Promise<void> {
    return this.#last;
  }
}

/** The value of JSON, or undefined when it is none. */
function valueOf(text: string): unknown {
  try {
    return JSON.parse(text);
  } catch {
    return undefined;
  }
}
