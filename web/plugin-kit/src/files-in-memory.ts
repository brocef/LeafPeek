// A plugin's files in a test: they lie in memory, by the rules that hold in LeafPeek.
import { type Folder, refusal, wrongName } from "./files.js";

const text = (globalThis as unknown as { TextEncoder: new () => { encode(text: string): Uint8Array } }).TextEncoder;

/** The files that a test puts there before the plugin starts. */
export function laid(files: Readonly<Record<string, string | Uint8Array>> = {}): Map<string, Uint8Array> {
  return new Map(Object.entries(files).map(([name, content]) => {
    if (wrongName(name)) throw new TypeError(`the test's files: "${name}" cannot be the name of a plugin's file`);
    return [name, typeof content === "string" ? new text().encode(content) : new Uint8Array(content)];
  }));
}

/** @param room bytes that all of them may have together
 * @param folders the names at which a folder lies in a file's place, as a person can make one. Nothing is read from it or written there. */
export function inMemory(files: Map<string, Uint8Array>, folders: ReadonlySet<string> = new Set(), room?: number): Folder {
  const list = () => [...files].map(([name, { length }]) => ({ name, size: length })).sort((one, other) => (one.name < other.name ? -1 : 1));
  return async (wanted) => {
    if (wanted.does !== "list" && (folders.has(wanted.name) || (wanted.does === "move" && folders.has(wanted.to)))) return { refused: "failed" };
    const refused = refusal(wanted, list(), room);
    if (refused) return { refused };
    switch (wanted.does) {
      case "list": return { files: list() };
      case "read": return { bytes: files.get(wanted.name)?.slice() ?? null };
      case "write": files.set(wanted.name, wanted.bytes); break;
      case "append": files.set(wanted.name, new Uint8Array([...(files.get(wanted.name) ?? []), ...wanted.bytes])); break;
      case "move": files.set(wanted.to, files.get(wanted.name)!); // and it goes from its old name
      case "remove": files.delete(wanted.name);
    }
    return {};
  };
}
