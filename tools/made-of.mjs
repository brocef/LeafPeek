// For the scripts that are built and committed, since the step that makes the reader's files (tools/build-reader.mjs) needs no package of npm's: web/library/reader/worker.js and web/plugin-kit/built/. Each begins with a
// checksum of what builds it, of each source in it and of the rest of itself, by which rust/dev/tests/repository/built.rs finds one that is older than its sources, or changed by hand.
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { relative, sep } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = fileURLToPath(new URL("..", import.meta.url)), ITSELF = "the rest of this file";
const checksum = (text) => createHash("sha256").update(text.replaceAll("\r\n", "\n")).digest("hex");

/** For Vite: writes those lines at the head of the script.
 * @param builder the address of what builds it
 * @param head the first line */
export function saysWhatItIsMadeOf(builder, head) {
  return {
    name: "leafpeek-says-what-it-is-made-of",
    generateBundle(_, bundle) {
      for (const file of Object.values(bundle)) {
        if (file.type !== "chunk") continue;
        const sources = [fileURLToPath(builder), fileURLToPath(import.meta.url), ...file.moduleIds.filter((id) => !id.startsWith("\0"))].map((id) => [relative(ROOT, id).split(sep).join("/"), checksum(readFileSync(id, "utf-8"))]).sort();
        file.code = [`// ${head}`, ...sources.map(([path, sum]) => `// ${sum} ${path}`), `// ${checksum(file.code)} ${ITSELF}`, file.code].join("\n");
      }
    },
  };
}

/** Such a script without those lines. */
export function withoutHead(script) {
  const [, ...rest] = script.replaceAll("\r\n", "\n").split(` ${ITSELF}\n`);
  if (!rest.length) throw new Error("the script does not say what it is made of");
  return rest.join(` ${ITSELF}\n`);
}
