// Builds the scripts by which a plugin runs shut in a web page (src/shut-in/) into built/, which is committed: `npm run build:shut-in`. tools/build-reader.mjs puts them among the reader's files.
import { fileURLToPath } from "node:url";
import { build } from "vite";
import { saysWhatItIsMadeOf } from "../../../tools/made-of.mjs";

const at = (path) => fileURLToPath(new URL(`../${path}`, import.meta.url));

for (const [name, source, what] of [["frame", "frame-script", "The script of a plugin's frame"], ["guard", "guard-script", "The guard of a plugin"], ["kit", "kit-script", "The kit, in a plugin's worker"], ["database", "database-script", "The database of a plugin that keeps one, before the kit in its worker"]]) {
  await build({
    configFile: false, root: at("."), publicDir: false, logLevel: "warn",
    build: {
      outDir: "built", emptyOutDir: false, target: "es2022",
      minify: false, // so that a change can be read in Git
      // An ordinary script: Chromium starts no worker of the kind "module" from a text inside such a frame
      lib: { entry: at(`src/shut-in/${source}.ts`), formats: ["iife"], name: "leafpeek", fileName: () => `plugin-${name}.js` },
    },
    plugins: [saysWhatItIsMadeOf(import.meta.url, `${what}. Built by \`npm run build:shut-in\`: never change it by hand.`)],
  });
}
