// The compiled library loads in plain Node, with no window and no document, and nothing that goes into the package belongs to LeafPeek for development (run from the repository's root by `npm test`).
import { readFileSync, statSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { heldBelow, heldBy } from "../../../tools/development-words.mjs";

await import("@leafpeek/web");
await import("@leafpeek/web/share");
await import("@leafpeek/web/reader");
await import("@leafpeek/web/overlay");

const place = new URL("../", import.meta.url), { files } = JSON.parse(readFileSync(new URL("package.json", place), "utf8"));
const held = files.map((name) => [name, fileURLToPath(new URL(name, place))]).flatMap(([name, at]) => (statSync(at).isDirectory() ? heldBelow(at) : heldBy(name, readFileSync(at))));
if (held.length) throw new Error(`The npm package may not be given out: ${held.join(", ")}.`);
