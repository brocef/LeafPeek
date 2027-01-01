// Builds each of LeafPeek's own plugins, plugins/<name>/, into the one file plugins/built/<name>.js, which is committed: `npm run build:plugins`. Each is built by itself, so that no two share a file.
//
// `node plugins/scripts/build.mjs --waiting <name> --into <folder>` builds one that no player has yet, whose manifest is plugin.waiting.yaml, into another folder. Only the measurements use it (tests/browser/measure/gate.mjs).
import { createHash } from "node:crypto";
import { existsSync, readFileSync, readdirSync } from "node:fs";
import { join, resolve } from "node:path";
import { parseArgs } from "node:util";
import { build } from "vite";
import { saysWhatItIsMadeOf } from "../../tools/made-of.mjs";

const { waiting, into = "built" } = parseArgs({ options: { waiting: { type: "string" }, into: { type: "string" } } }).values;
if ((waiting === undefined) !== (into === "built")) throw new Error("--waiting <name> and --into <folder> belong together: the folder built/ has only what players get");
const PLUGINS = join(import.meta.dirname, ".."), MANIFEST = waiting === undefined ? "plugin.yaml" : "plugin.waiting.yaml", INTO = resolve(waiting === undefined ? join(PLUGINS, into) : into);
process.chdir(PLUGINS); // Vite names the sources in the built file from the folder in which it runs
const textOf = (path) => readFileSync(join(PLUGINS, path), "utf8").replaceAll("\r\n", "\n");

/** The manifest, as the comment with which a plugin's file begins. */
const manifestOf = (name) => `/* leafpeek-plugin\n${textOf(`${name}/${MANIFEST}`)}*/\n`;

/** The head of a built file, with a line more for each source that Vite does not name: a file that holds types alone, and the settings for TypeScript. */
function withAllSources(name, code) {
  const sources = ["tsconfig.json", ...readdirSync(join(PLUGINS, name), { recursive: true }).filter((file) => file.endsWith(".ts")).sort().map((file) => `${name}/${file.replaceAll("\\", "/")}`)];
  const missing = sources.filter((path) => !code.includes(` plugins/${path}\n`)).map((path) => `// ${createHash("sha256").update(textOf(path)).digest("hex")} plugins/${path}\n`);
  return code.replace(/^(?=\/\/ [0-9a-f]{64} the rest of this file$)/m, () => missing.join(""));
}

for (const name of readdirSync(PLUGINS).filter((folder) => existsSync(join(PLUGINS, folder, MANIFEST)) && (waiting ?? folder) === folder)) {
  await build({
    configFile: false, root: PLUGINS, publicDir: false, logLevel: "warn",
    build: {
      outDir: INTO, emptyOutDir: false, target: "es2022",
      minify: false, // so that a change can be read in Git
      lib: { entry: join(PLUGINS, name, "index.ts"), formats: ["es"], fileName: () => `${name}.js` },
    },
    plugins: [
      saysWhatItIsMadeOf(import.meta.url, `LeafPeek's plugin ${name} (plugins/${name}/). Built by \`npm run build:plugins\`: never change it by hand.`),
      { name: "leafpeek-manifest-and-all-sources", generateBundle(_, bundle) { for (const file of Object.values(bundle)) file.code = manifestOf(name) + withAllSources(name, file.code); } },
    ],
  });
}
