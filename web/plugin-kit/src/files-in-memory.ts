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

export function inMemory(files: Map<string, Uint8Array>): Folder {
  const list = () => [...files].map(([name, { length }]) => ({ name, size: length })).sort((one, other) => (one.name < other.name ? -1 : 1));
  return async (wanted) => {
    const refused = refusal(wanted, list());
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
