// Builds the plugin kit into dist/. `scripts/types.mjs` adds its types, each entry's in one file.
import { fileURLToPath } from "node:url";
import { defineConfig } from "vitest/config";

const source = (name: string): string => fileURLToPath(new URL(`src/${name}.ts`, import.meta.url));

export default defineConfig({
  publicDir: false,
  build: {
    target: "es2022",
    minify: false,
    lib: { entry: { index: source("index"), running: source("running"), testing: source("testing") }, formats: ["es"] },
  },
  test: { environment: "node", include: ["test/**/*.test.ts"] },
});
