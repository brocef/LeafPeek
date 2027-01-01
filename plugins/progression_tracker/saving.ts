// The Tracker's files: the session that goes on in `current.json`, and a line for each that has ended in `sessions.jsonl`. Lists that became full lie beside it as `sessions-1.jsonl`, `sessions-2.jsonl` and so on.
//
// The answer to every use of a file comes later, and LeafPeek can end at any moment. So an ended session is put away in three steps, and whatever happens between two of them the next start can go on from what lies there:
//
// 1. `current.json` is written with the end of the session.
// 2. Its line is added to the list.
// 3. `current.json` is removed. If that is refused, the session is put away all the same, and its copy is in the way until it can be removed or a new session is written over it.
//
// The rules and what can still be lost stand in docs/work/2026-12-29-the-progression-tracker-is-written-with-the-plugin-kit/spec/spec.md, sections 5 and 6.
import type { FileError, PluginFiles } from "@leafpeek/plugin-kit";
import { type KeptSession, isKept } from "./kept.js";

const [CURRENT, LIST] = ["current.json", "sessions.jsonl"];
/** A list that became full, with its number. */
const FULL_LIST = /^sessions-(\d{1,15})\.jsonl$/;
/** Bytes that LeafPeek lets one file have. */
const LARGEST = 1_000_000;
const [LINE_FEED, RETURN] = [10, 13];

/** What the player reads. Each is one line. */
const KEPT = "kept from before; click Resume to go on";
const NOT_SAVED = "could not save the session: ";
const COPY_IS_LEFT = "the last session is saved, but its copy (current.json) could not be removed yet";
const reasonOf = (error: unknown): string | undefined => (error as Partial<FileError> | null)?.reason;
const notSaved = (error: unknown): string => NOT_SAVED + (reasonOf(error) === "no room" ? "there is no room" : "LeafPeek could not write the file");
/** Whether this notice is about saving, and goes once that works again. */
export const isAboutSaving = (notice: string): boolean => notice.startsWith(NOT_SAVED) || notice === COPY_IS_LEFT;

export class Saving {
  readonly #files: PluginFiles;
  readonly #says: (notice: string) => void;
  /** False when current.json could not be opened, or was damaged and could not be moved aside, so it must not be touched. */
  #keeps = true;
  /** Is kept once all that was begun is done. One thing is done after the other. */
  #last: Promise<unknown> = Promise.resolve();
  /** The save of current.json that has not begun, with the newest text for it. So only one waits, however long a file gives no answer. */
  #waiting: { text: string | null } | null = null;
  #owes = false;
  /** What is to be done with a current.json whose session is in the list. One whose values are not those of its line is never removed. */
  #copy: "remove" | "move" | null = null;
  /** An ended session that was found in current.json at the start, as it lies there, until it is put away. Nothing changes it any more. */
  #found: KeptSession | null = null;

  /** @param says takes a notice for the player, or "" when saving went well */
  constructor(files: PluginFiles, says: (notice: string) => void) {
    this.#files = files;
    this.#says = says;
  }

  /** Whether the last write of the session that goes on was refused. */
  get owes(): boolean {
    return this.#owes;
  }

  /** Whether current.json still has a session that is in the list. */
  get copyIsLeft(): boolean {
    return this.#copy !== null;
  }

  /** Does this once all that was begun before is done. */
  #inTurn<Result>(does: () => Promise<Result>): Promise<Result> {
    const comes = this.#last.then(does);
    this.#last = comes.catch(() => undefined);
    return comes;
  }

  /** The session that was kept, if there is one to show. A damaged one is set aside. One with an end is still to be put away. */
  async open(): Promise<KeptSession | null> {
    let text: string | null = "";
    try {
      text = await this.#files.read(CURRENT);
    } catch (error) {
      if (reasonOf(error) !== "no text") {
        // It is there, but it cannot be opened: what it holds is not known
        this.#keeps = false;
        this.#says("the kept session could not be opened (LeafPeek could not read the file); it is not written over this run");
        return null;
      }
    }
    if (text === null) return null;
    const kept = valueOf(text);
    if (!isKept(kept)) {
      try {
        this.#says(`the kept session could not be read; it is kept as ${await this.#setAside("current-damaged")}`);
      } catch {
        this.#keeps = false;
        this.#says("the kept session could not be read or moved aside (LeafPeek could not move the file); it is not written over this run");
      }
      return null;
    }
    if (kept.ended) {
      this.#found = kept;
      return kept;
    }
    // Its line can be there already, when its end could not be written here. The line is then as long or longer, for whoever plays on has more seconds than the line
    const length = (session: { seconds?: unknown }): number => (typeof session.seconds === "number" ? Math.max(0, session.seconds) : -1);
    if (await this.#isInALList((line) => line.started === kept.started && length(line) >= length(kept)).catch(() => false)) {
      this.#copy = "move";
      await this.clean();
      return null;
    }
    this.#says(KEPT);
    return kept;
  }

  /** Moves current.json to the first of these names that is free, for a person to look at. Gives that name. */
  async #setAside(as: string): Promise<string> {
    const names = (await this.#files.list()).map(({ name }) => name);
    for (let number = 1; ; number += 1) {
      const name = `${as}${number === 1 ? "" : `-${number}`}.json`;
      if (names.includes(name)) continue;
      await this.#files.move(CURRENT, name);
      return name;
    }
  }

  /** The names of the lists that became full, with their numbers. */
  async #fullLists(): Promise<{ name: string; number: number }[]> {
    return (await this.#files.list()).flatMap(({ name }) => {
      const number = FULL_LIST.exec(name)?.[1];
      return number === undefined ? [] : [{ name, number: Number(number) }];
    });
  }

  /** Whether a line of a list is such a one. A full list that cannot be read is passed over. That sessions.jsonl cannot be read is an error, since it can have the line. */
  async #isInALList(isIt: (line: Fields) => boolean): Promise<boolean> {
    const has = async (name: string): Promise<boolean> => (await this.#linesOf(name)).some((text) => {
      const line = valueOf(text.replace(/^\ufeff/, "")); // some editors put this mark before the text
      return isFields(line) && isIt(line);
    });
    if (await has(LIST)) return true;
    for (const { name } of await this.#fullLists()) if (await has(name).catch(() => false)) return true;
    return false;
  }

  /** The lines of a list. In one that is no text, those that are none are passed over. */
  async #linesOf(name: string): Promise<string[]> {
    try {
      return ((await this.#files.read(name)) ?? "").split(/[\r\n]/);
    } catch (error) {
      if (reasonOf(error) !== "no text") throw error;
    }
    return linesIn((await this.#files.readBytes(name)) ?? new Uint8Array());
  }

  /** Writes the session that goes on, so that a crash does not lose it. It takes the place of one that still waits. */
  keep(session: KeptSession): void {
    if (!this.#keeps) return;
    const text = JSON.stringify(session);
    if (this.#waiting) {
      this.#waiting.text = text;
      return;
    }
    const save: { text: string | null } = this.#waiting = { text };
    void this.#inTurn(async () => {
      const { text } = save;
      if (text === null) return; // the session was put away meanwhile
      this.#waiting = null;
      try {
        await this.#files.write(CURRENT, text);
      } catch (error) {
        this.#owes = true;
        this.#says(notSaved(error));
        return;
      }
      [this.#owes, this.#copy] = [false, null];
      this.#says("");
    });
  }

  /**
   * Puts an ended session away. Gives whether its line is in the list now. If not, nothing is lost, and it can be tried again: each time from the beginning, since a message that came late can have changed the session.
   *
   * What is given to `keep` before this is over is written after it.
   */
  putAway(ended: KeptSession): Promise<boolean> {
    if (this.#waiting) this.#waiting.text = null; // this one is newer
    this.#waiting = null;
    return this.#inTurn(async () => {
      try {
        if (!this.#found) await this.#writeTheEnd(ended);
        const there = this.#found && (await this.#isThere(this.#found, ended));
        if (there) this.#copy = there;
        else await this.#add(ended);
      } catch (error) {
        this.#says(notSaved(error));
        return false;
      }
      this.#found = null;
      if (this.#keeps) this.#copy ??= "remove";
      await this.#clean();
      return true;
    });
  }

  /** So that the next start finds the session with its end if LeafPeek stops before the line is there, and knows it again if it stops after that. When it is refused, the line is added all the same. */
  async #writeTheEnd(ended: KeptSession): Promise<void> {
    if (!this.#keeps) return;
    try {
      await this.#files.write(CURRENT, JSON.stringify(ended));
      this.#copy = null;
    } catch {
      // What can come of it stands in the spec's table
    }
  }

  /**
   * What is to be done with the copy of a session from the start when a list has it already, or null. A line is its own as it lies in current.json, or as this version writes it, which can have more in it.
   *
   * One with the same beginning and the same end but other values is its own too: version 0.4.0 wrote current.json at the click on End and added the line up to a minute later, with what was told and seen meanwhile.
   */
  async #isThere(found: KeptSession, ended: KeptSession): Promise<"remove" | "move" | null> {
    const its = [found, ended].map(inOrder);
    let isNewer = false;
    const isSame = await this.#isInALList((line) => {
      if (line.started !== found.started) return false;
      if (line.ended === found.ended) isNewer = true;
      return its.includes(inOrder(line));
    });
    return isSame ? "remove" : isNewer ? "move" : null;
  }

  /** Adds the line. A list that would become too large for it gets the next number first, and a new one begins. */
  async #add(ended: KeptSession): Promise<void> {
    const line = `${JSON.stringify(ended)}\n`, list = await this.#files.readBytes(LIST);
    if (!list || list.length === 0) return this.#files.append(LIST, line);
    const text = list.at(-1) === LINE_FEED ? line : `\n${line}`; // the last line can be only half there
    if (list.length + sizeOf(text) <= LARGEST) return this.#files.append(LIST, text);
    // One above the highest and not the next that is free, so that a higher number is always newer
    const highest = Math.max(0, ...(await this.#fullLists()).map(({ number }) => number));
    await this.#files.move(LIST, `sessions-${highest + 1}.jsonl`);
    return this.#files.append(LIST, line);
  }

  /** Tries once more to get the copy of a session that is in the list out of the way. */
  clean(): Promise<void> {
    return this.#inTurn(() => this.#clean());
  }

  /** Also says that all went well when there is none. */
  async #clean(): Promise<void> {
    try {
      if (this.#copy === "remove") await this.#files.remove(CURRENT);
      if (this.#copy === "move") await this.#setAside("current-in-the-list");
    } catch {
      this.#says(COPY_IS_LEFT);
      return;
    }
    this.#copy = null;
    this.#says("");
  }

  /** Is kept once all that was begun is done. */
  async done(): Promise<void> {
    await this.#last;
  }
}

type Fields = Readonly<Record<string, unknown>>;
const isFields = (value: unknown): value is Fields => typeof value === "object" && value !== null && !Array.isArray(value);

/** The value of JSON, or undefined when it is none. */
function valueOf(text: string): unknown {
  try {
    return JSON.parse(text);
  } catch {
    return undefined;
  }
}

/** A text that is the same for the same value, in whatever order its fields stand. */
const inOrder = (value: unknown): string =>
  JSON.stringify(value, (_, one: unknown) => (isFields(one) ? Object.fromEntries(Object.entries(one).sort(([name], [other]) => (name < other ? -1 : 1))) : one));

/** The bytes of a text of JSON.stringify, which never has the half of a letter in it. */
const sizeOf = (text: string): number => encodeURIComponent(text).replace(/%../g, "%").length;

/** The lines that are text. */
function linesIn(bytes: Uint8Array): string[] {
  const lines: string[] = [];
  for (let from = 0, at = 0; at <= bytes.length; at += 1) {
    if (at < bytes.length && bytes[at] !== LINE_FEED && bytes[at] !== RETURN) continue;
    try {
      lines.push(decodeURIComponent(Array.from(bytes.subarray(from, at), (byte) => `%${byte.toString(16).padStart(2, "0")}`).join("")));
    } catch {
      // These bytes are no text
    }
    from = at + 1;
  }
  return lines;
}
