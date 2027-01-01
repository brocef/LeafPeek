// SQLite's program for a plugin in Node: the file that `npm run build:store` writes. Git does not keep it, since another Clang gives other bytes.
import { databaseError } from "./database-program.js";

declare const process: { getBuiltinModule(name: "node:fs"): { readFileSync(file: URL): Uint8Array } };
declare const URL: new (file: string, beside: string) => URL;
interface URL { readonly href: string }

/** As seen from src/ and from dist/, which lie beside it. Where this stands in the call itself, Vite puts the whole file into what it builds. */
const STORE = "../built/plugin-store.wasm";

export async function storeInNode(): Promise<Uint8Array> {
  const at = new URL(STORE, (import.meta as unknown as { url: string }).url);
  try {
    return process.getBuiltinModule("node:fs").readFileSync(at);
  } catch (error) {
    throw databaseError("refused", "SQLite's program is not there. `npm run build:store`, at the top of LeafPeek's repository, makes it", error);
  }
}
