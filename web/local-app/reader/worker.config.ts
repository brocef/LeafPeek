// Builds LeafPeek's reader for a web page, web/library/src/reader/worker.ts, into the one file web/library/reader/worker.js. It is committed, since
// the step that makes the reader's files (docs/browser-reader.md) needs no package of npm's. It begins with the checksums of what it is made of (tools/made-of.mjs).
//
// With `--mode for-development` it builds development/worker.ts, LeafPeek for development, into web/library/reader-development/worker.js. That one is never given out.
import { fileURLToPath } from "node:url";
import { defineConfig } from "vite";
import { saysWhatItIsMadeOf } from "../../../tools/made-of.mjs";

export default defineConfig(({ mode }) => {
  const develops = mode === "for-development";
  return {
    root: fileURLToPath(new URL(".", import.meta.url)),
    publicDir: false,
    build: {
      outDir: develops ? "../../library/reader-development" : "../../library/reader",
      emptyOutDir: true,
      target: "es2022",
      minify: false, // so that a change can be read in Git
      lib: { entry: fileURLToPath(new URL(develops ? "development/worker.ts" : "../../library/src/reader/worker.ts", import.meta.url)), formats: ["es"], fileName: () => "worker.js" },
    },
    plugins: [saysWhatItIsMadeOf(import.meta.url, `LeafPeek's reader for a web page${develops ? ", for development alone" : ""}. Built by \`npm run build:reader\`: never change it by hand.`)],
  };
});
