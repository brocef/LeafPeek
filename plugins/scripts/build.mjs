// Builds each of LeafPeek's own plugins, plugins/<name>/, into the one file plugins/built/<name>.js, which is committed: `npm run build:plugins`. Each is built by itself, so that no two share a file.
import { existsSync, readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { build } from "vite";
import { saysWhatItIsMadeOf } from "../../tools/made-of.mjs";

const PLUGINS = join(import.meta.dirname, "..");

/** The manifest, as the comment with which a plugin's file begins. */
const manifestOf = (name) => `/* leafpeek-plugin\n${readFileSync(join(PLUGINS, name, "plugin.yaml"), "utf8").replaceAll("\r\n", "\n")}*/\n`;

for (const name of readdirSync(PLUGINS).filter((folder) => existsSync(join(PLUGINS, folder, "plugin.yaml")))) {
  await build({
    configFile: false, root: PLUGINS, publicDir: false, logLevel: "warn",
    build: {
      outDir: "built", emptyOutDir: false, target: "es2022",
      minify: false, // so that a change can be read in Git
      lib: { entry: join(PLUGINS, name, "index.ts"), formats: ["es"], fileName: () => `${name}.js` },
    },
    plugins: [
      saysWhatItIsMadeOf(import.meta.url, `LeafPeek's plugin ${name} (plugins/${name}/). Built by \`npm run build:plugins\`: never change it by hand.`),
      { name: "leafpeek-manifest-first", generateBundle(_, bundle) { for (const file of Object.values(bundle)) file.code = manifestOf(name) + file.code; } },
    ],
  });
}
