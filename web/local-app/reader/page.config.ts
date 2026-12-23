// Builds the small page into build/reader-page/, which Git ignores. `python tools/reader_page.py` puts the reader's files beside it and gives it out.
import { fileURLToPath } from "node:url";
import { defineConfig } from "vite";

export default defineConfig({
  root: fileURLToPath(new URL(".", import.meta.url)),
  base: "./", // so that it can lie in any folder of a site
  publicDir: false,
  build: {
    outDir: "../../../build/reader-page",
    emptyOutDir: true,
    rollupOptions: {
      onwarn(warning, warn) {
        if (warning.code !== "MODULE_LEVEL_DIRECTIVE") warn(warning); // the library's "use client" lines are for Next.js
      },
    },
  },
});
