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
function liesBy(name: string, what: unknown): Lies | null {
  if (wrongName(name)) throw new Error(`"${name}" cannot be the name of a plugin's file`);
  if (what === null) return null;
  if (typeof what === "string") return new TextEncoder().encode(what);
  if (isFields(what) && what.folder === true) return "folder";
  if (isFields(what) && typeof what.bytes === "string" && /^([0-9a-f]{2})*$/.test(what.bytes)) return new Uint8Array((what.bytes.match(/../g) ?? []).map((digits) => parseInt(digits, 16)));
  throw new Error(`${name} is of a kind that is not known here`);
}

/** A line's value, or the line itself when it is no JSON, as one that was cut off. */
function valueOf(text: string): unknown {
  try {
    return JSON.parse(text);
  } catch {
    return text;
  }
}

/** What counts of a file: the value in `.json`, the value of each line in `.jsonl`, and else the whole text or its bytes. So it makes no difference how a plugin writes its JSON. */
function whatCounts(name: string, lies: Lies): unknown {
  if (lies === "folder") return { folder: true };
  let text: string;
  try {
    text = new TextDecoder("utf-8", { fatal: true, ignoreBOM: true }).decode(lies);
  } catch {
    return { bytes: [...lies].map((byte) => byte.toString(16).padStart(2, "0")).join("") };
  }
  if (name.endsWith(".json")) return { values: valueOf(text) };
  if (!name.endsWith(".jsonl")) return text;
  const lines = text.split("\n").map((line) => line.replace(/\r$/, ""));
  if (lines.at(-1) === "") lines.pop();
  return { values: lines.map(valueOf) };
}

/** The folder of one run. A book tells only of what changes. This knows all that lies there by then. */
export class BookFolder {
  readonly #stage: Stage;
  /** As the book has it. */
  readonly #expected = new Map<string, Lies>();
  /** What was the same when it was last looked at. */
  readonly #same = new Map<string, readonly [Lies, Lies]>();

  constructor(stage: Stage) {
    this.#stage = stage;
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

  /** What lies there otherwise than in the book, in the book and now, each by the files' names. Both are empty when nothing does. */
  compared(isSame: (book: unknown, now: unknown) => boolean): [book: object, now: object] {
    const { files, folders } = this.#stage, [book, now]: Record<string, unknown>[] = [{}, {}];
    for (const name of new Set([...this.#expected.keys(), ...files.keys(), ...folders])) {
      const expected = this.#expected.get(name), lies = folders.has(name) ? "folder" : files.get(name), before = this.#same.get(name);
      if (expected && lies && before?.[0] === expected && before[1] === lies) continue;
      const [wanted, found] = [expected && whatCounts(name, expected), lies && whatCounts(name, lies)];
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
