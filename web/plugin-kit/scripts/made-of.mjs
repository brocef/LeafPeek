// Puts a checksum of each source, and of the rest of the file, at the head of a built file that is committed, in the form of web/local-app/reader/worker.config.ts. By them
// rust/dev/tests/repository/built.rs finds a file that is older than its sources, or changed by hand.
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { join, relative, sep } from "node:path";

const ROOT = join(import.meta.dirname, "..", "..", "..");
const checksum = (text) => createHash("sha256").update(text.replaceAll("\r\n", "\n")).digest("hex");

/** `config`: the build's own file, which counts too. `what`: what is built, and by which command. @returns {import("vite").Plugin} */
export function saysWhatItIsMadeOf(config, what) {
  return {
    name: "leafpeek-says-what-it-is-made-of",
    generateBundle(_, bundle) {
      for (const file of Object.values(bundle)) {
        if (file.type !== "chunk") continue;
        const sources = [config, ...file.moduleIds.filter((id) => !id.startsWith("\0"))].map((id) => [relative(ROOT, id).split(sep).join("/"), checksum(readFileSync(id, "utf-8"))]).sort();
        file.code = [`// ${what}: never change it by hand.`, ...sources.map(([path, sum]) => `// ${sum} ${path}`), `// ${checksum(file.code)} the rest of this file`, file.code].join("\n");
      }
    },
  };
}
