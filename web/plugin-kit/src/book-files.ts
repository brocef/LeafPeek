// The plugin's folder while an answer book is played: what the book lays there, and whether the plugin left there what the book says.
import { wrongName } from "./files.js";
import type { Stage } from "./stage.js";
import { isFields } from "./written.js";

/** Node's, in which tests run. */
declare const TextEncoder: new () => { encode(text: string): Uint8Array };
declare const TextDecoder: new (label: string, how: { fatal: boolean; ignoreBOM: boolean }) => { decode(bytes: Uint8Array): string };

/** What lies at a name: the bytes of a file, or a folder in a file's place. */
type Lies = Uint8Array | "folder";

/** What a book says of a file: a text, `{"bytes": hexadecimal digits}` for what is no text, `{"folder": true}`, or null for none. */
export function liesBy(name: string, what: unknown): Lies | null {
  if (wrongName(name)) throw new Error(`"${name}" cannot be the name of a plugin's file`);
  if (what === null) return null;
  if (typeof what === "string") return new TextEncoder().encode(what);
  if (isFields(what) && what.folder === true) return "folder";
  if (isFields(what) && typeof what.bytes === "string" && /^([0-9a-f]{2})*$/.test(what.bytes)) return new Uint8Array((what.bytes.match(/../g) ?? []).map((digits) => parseInt(digits, 16)));
  throw new Error(`${name} is of a kind that is not known here`);
}

/** The value of JSON, or the text itself when it is none, as a line that was cut off. The two never count as the same. */
function valueOf(text: string): { value: unknown } | { "no JSON": string } {
  try {
    return { value: JSON.parse(text) };
  } catch {
    return { "no JSON": text };
  }
}

/** The text of these bytes, or null when they are none. */
function textOf(lies: Lies | undefined): string | null {
  if (lies === undefined || lies === "folder") return null;
  try {
    return new TextDecoder("utf-8", { fatal: true, ignoreBOM: true }).decode(lies);
  } catch {
    return null;
  }
}

/**
 * What counts of a file: the value in `.json`, but each letter of one that was laid and that the plugin only gave another name; in `.jsonl` the value of each line, and whether the last one has an end; and else the whole text or its bytes. So it makes no difference how a plugin writes its JSON.
 * @param laid how a `.jsonl` begins that was laid there. A plugin adds to it and leaves that as it is, so there each letter counts.
 * @param aside whether it is a laid `.json` under another name
 */
function whatCounts(name: string, lies: Lies, laid: string, aside: boolean): unknown {
  if (lies === "folder") return { folder: true };
  const text = textOf(lies);
  if (text === null) return { bytes: [...lies].map((byte) => byte.toString(16).padStart(2, "0")).join("") };
  if (name.endsWith(".json")) return aside ? { laid: text } : valueOf(text);
  if (!name.endsWith(".jsonl")) return text;
  const lines = text.split("\n").map((line) => line.replace(/\r$/, "")), ended = lines.at(-1) === "";
  if (ended) lines.pop();
  return { laid: text.slice(0, laid.length), lines: lines.map(valueOf), ended };
}

/** The folder of one run. A book tells only of what changes. This knows all that lies there by then. */
export class BookFolder {
  readonly #stage: Stage;
  /** As the book has it. */
  readonly #expected = new Map<string, Lies>();
  /** The texts of all lists that were laid, under whatever name they lie by now. */
  readonly #laid: string[] = [];
  /** Each `.json` that was laid, with its text. */
  readonly #laidJson: (readonly [name: string, text: string])[] = [];
  /** What was the same when it was last looked at. */
  readonly #same = new Map<string, readonly [Lies, Lies]>();

  /** The plugin's database, which is compared by its rows (book-database.ts). */
  readonly #database: string | undefined;

  constructor(stage: Stage, database?: string) {
    this.#stage = stage;
    this.#database = database;
  }

  /** Somebody else puts these there, or takes them away. */
  lays(laid: object): void {
    const { files, folders } = this.#stage;
    for (const [name, what] of Object.entries(laid)) {
      const lies = liesBy(name, what);
      files.delete(name);
      folders.delete(name);
      if (lies === "folder") folders.add(name);
      else if (lies) files.set(name, lies);
      this.#expect(name, lies);
      const text = textOf(lies ?? undefined);
      if (text !== null && name.endsWith(".jsonl")) this.#laid.push(text);
      if (text !== null && name.endsWith(".json")) this.#laidJson.push([name, text]);
    }
  }

  /** The plugin changes these, the book says. */
  changes(changed: object): void {
    for (const [name, what] of Object.entries(changed)) this.#expect(name, liesBy(name, what));
  }

  #expect(name: string, lies: Lies | null): void {
    if (lies) this.#expected.set(name, lies);
    else this.#expected.delete(name);
  }

  /** The longest of the laid lists with which this one begins in the book. */
  #laidIn(lies: Lies | undefined): string {
    const text = textOf(lies) ?? "";
    return this.#laid.filter((laid) => text.startsWith(laid)).reduce((longest, one) => (one.length > longest.length ? one : longest), "");
  }

  /** Whether the book has here a laid `.json` that lay under another name: the plugin set it aside, for a person to look at. */
  #isAside(name: string, lies: Lies | undefined): boolean {
    const text = textOf(lies);
    return this.#laidJson.some(([its, laid]) => its !== name && laid === text);
  }

  /** What lies there otherwise than in the book, in the book and now, each by the files' names. Both are empty when nothing does. */
  compared(isSame: (book: unknown, now: unknown) => boolean): [book: object, now: object] {
    const { files, folders } = this.#stage, [book, now]: Record<string, unknown>[] = [{}, {}];
    for (const name of new Set([...this.#expected.keys(), ...files.keys(), ...folders])) {
      if (name === this.#database) continue;
      const expected = this.#expected.get(name), lies = folders.has(name) ? "folder" : files.get(name), before = this.#same.get(name);
      if (expected && lies && before?.[0] === expected && before[1] === lies) continue;
      const laid = this.#laidIn(expected), aside = this.#isAside(name, expected);
      const [wanted, found] = [expected && whatCounts(name, expected, laid, aside), lies && whatCounts(name, lies, laid, aside)];
      if (expected && lies && isSame(wanted, found)) {
        this.#same.set(name, [expected, lies]);
        continue;
      }
      if (expected) book![name] = wanted;
      if (lies) now![name] = found;
    }
    return [book!, now!];
  }
}
