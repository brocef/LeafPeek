// Builds what runs a plugin's file in Node, src/node.ts, into the one file built/node.mjs. It is committed, so that `leafpeek run` needs no package of npm's.
import { defineConfig } from "vite";
import { saysWhatItIsMadeOf } from "./scripts/made-of.mjs";

export default defineConfig({
  root: import.meta.dirname,
  publicDir: false,
  build: {
    outDir: "built",
    emptyOutDir: true,
    target: "node24",
    minify: false, // so that a change can be read in Git
    lib: { entry: "src/node.ts", formats: ["es"], fileName: () => "node.mjs" },
  },
  plugins: [saysWhatItIsMadeOf(import.meta.filename, "What runs a plugin's file in Node (web/plugin-kit/src/node.ts). Built by `npm run build:kit`")],
});
