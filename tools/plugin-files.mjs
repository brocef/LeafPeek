// The files among the reader's by which a plugin runs shut in a page (docs/browser-reader.md, "How a plugin is shut in"), LeafPeek's own plugins among them, and the policy of its frame.
import { createHash } from "node:crypto";
import { readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { withoutHead } from "./made-of.mjs";
import { TREE } from "./program-parts.mjs";

const KIT = "web/plugin-kit", TABLES = "leafpeek/tables", OWN = "plugins/built";
export const FRAME = "plugin-frame.html";
/** Of the game's tables those that a plugin can ask for (web/library/src/reader/plugins/tables.ts). */
export const TABLE_FILES = ["equipment.json", "items.json", "maps.json", "pictures.json", "shared-icons.json"];

const SCRIPT = /<script>([^]*)<\/script>/;

/** What a frame with this script may load: that script, and code that it is handed as text. `'wasm-unsafe-eval'` lets WebAssembly run, which a plugin's database needs (SQLite), and no text as a script. It has no word on connections, so `default-src 'none'` holds for them. A worker that is made from a text has the policy of what made
 * it, so all of this holds for the guard and the plugin too. */
const loads = (script) => `default-src 'none'; script-src 'sha256-${createHash("sha256").update(script).digest("base64")}' blob: 'wasm-unsafe-eval'; worker-src blob:`;

/** The frame's file from its form. The policy stands in the file too, so that a plugin cannot reach the internet where a server forgets to send it. */
export function frameOf(form, script) {
  if (/<\/script|<!--/i.test(script)) throw new Error("the frame's script would end the element that it stands in");
  return form.replaceAll("\r\n", "\n").replace("SCRIPT", () => script).replace("POLICY", () => loads(script));
}

/** The policy with which a server sends the frame's file, **in the place of** the one for the other files: a browser holds to both, and the other one forbids this script. The last two words count only in a header. By `sandbox` the file is
 * shut in also where somebody opens its address by itself. */
export function framePolicy(file) {
  const [, script] = SCRIPT.exec(String(file)) ?? [];
  if (script === undefined) throw new Error(`${FRAME} holds no script`);
  return `${loads(script)}; frame-ancestors 'self'; sandbox allow-scripts`;
}

/** The same JSON with every letter beyond Latin-1 written as an escape. With a single such letter a browser keeps two bytes for each letter of a text, and it keeps a table several times: in the frame, the guard and the plugin. */
export const oneByte = (json) => json.replace(/[\u0100-\uffff]/g, (letter) => `\\u${letter.charCodeAt(0).toString(16).padStart(4, "0")}`);

/** The files, by their names beside worker.js. SQLite's program is not among them, since cargo makes it (build-reader.mjs). */
export function pluginFiles(tree = TREE) {
  const text = (path) => readFileSync(join(tree, path), "utf8").replaceAll("\r\n", "\n"), built = (name) => text(`${KIT}/built/${name}`);
  return {
    [FRAME]: Buffer.from(frameOf(text(`${KIT}/${FRAME}`), withoutHead(built("plugin-frame.js")))),
    ...Object.fromEntries(["plugin-guard.js", "plugin-kit.js", "plugin-database.js"].map((name) => [name, Buffer.from(built(name))])),
    // LeafPeek's own, whole: such a file has to begin with its manifest (web/library/src/reader/plugins/own.ts)
    ...Object.fromEntries(readdirSync(join(tree, OWN)).filter((name) => name.endsWith(".js")).sort().map((name) => [`own-${name}`, Buffer.from(text(`${OWN}/${name}`))])),
    ...Object.fromEntries(TABLE_FILES.map((name) => [`table-${name}`, Buffer.from(oneByte(text(`${TABLES}/${name}`)))])),
  };
}
