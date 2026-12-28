// Builds LeafPeek's reader for a web page, web/library/src/reader/worker.ts, into the one file web/library/reader/worker.js; and with `--mode rust`
// the one in Rust, rust-worker.ts, into web/library/reader-rust/worker.js. Both are committed, since
// the step that makes the reader's files (docs/browser-reader.md) needs no Node. The file begins with a checksum of this file, of each source in it and of the
// rest of itself, by which tests/test_built_worker.py finds one that is older than its sources, or changed by hand.
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { join, relative, sep } from "node:path";
import { fileURLToPath } from "node:url";
import { defineConfig, type Plugin } from "vite";

const ROOT = fileURLToPath(new URL("../../../", import.meta.url));
const THIS = join(ROOT, "web/local-app/reader/worker.config.ts");
const checksum = (text: string): string => createHash("sha256").update(text.replaceAll("\r\n", "\n")).digest("hex");

function saysWhatItIsMadeOf(): Plugin {
  return {
    name: "leafpeek-says-what-it-is-made-of",
    generateBundle(_, bundle) {
      for (const file of Object.values(bundle)) {
        if (file.type !== "chunk") continue;
        const sources = [THIS, ...file.moduleIds.filter((id) => !id.startsWith("\0"))].map((id) => [relative(ROOT, id).split(sep).join("/"), checksum(readFileSync(id, "utf-8"))]).sort();
        file.code = ["// LeafPeek's reader for a web page. Built by `npm run build:reader`: never change it by hand.",
          ...sources.map(([path, sum]) => `// ${sum} ${path}`), `// ${checksum(file.code)} the rest of this file`, file.code].join("\n");
      }
    },
  };
}

export default defineConfig(({ mode }) => ({
  root: fileURLToPath(new URL(".", import.meta.url)),
  publicDir: false,
  build: {
    outDir: mode === "rust" ? "../../library/reader-rust" : "../../library/reader",
    emptyOutDir: true,
    target: "es2022",
    minify: false, // so that a change can be read in Git
    lib: { entry: fileURLToPath(new URL(`../../library/src/reader/${mode === "rust" ? "rust-worker" : "worker"}.ts`, import.meta.url)), formats: ["es"], fileName: () => "worker.js" },
  },
  plugins: [saysWhatItIsMadeOf()],
}));
