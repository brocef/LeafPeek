// Builds the local app into leafpeek/host/web/app/ (emptied first), with no file inlined and no public folder. A small plugin
// fails the build, naming the file, when it bundled a file of the repository that is not a recorded input: a tracked file can
// import an untracked one, which the record would otherwise leave out.
import { fileURLToPath } from "node:url";
import { defineConfig, type Plugin } from "vite";
import { inputs, notRecorded } from "./scripts/inputs.mjs";

function onlyRecordedInputs(): Plugin {
  return {
    name: "leafpeek-only-recorded-inputs",
    apply: "build",
    generateBundle() {
      const missing = notRecorded([...this.getModuleIds()], inputs());
      if (missing.length > 0) {
        this.error(`the build bundled files that are not recorded inputs (add them to Git, or stop importing them): ${missing.join(", ")}`);
      }
    },
  };
}

export default defineConfig({
  root: fileURLToPath(new URL(".", import.meta.url)),
  publicDir: false,
  build: {
    outDir: "../../leafpeek/host/web/app",
    emptyOutDir: true,
    assetsInlineLimit: 0,
    rollupOptions: {
      // The library's "use client" lines are for Next.js; a browser bundle has no use for them, so the warning is noise.
      onwarn(warning, warn) {
        if (warning.code !== "MODULE_LEVEL_DIRECTIVE") warn(warning);
      },
    },
  },
  plugins: [onlyRecordedInputs()],
});
