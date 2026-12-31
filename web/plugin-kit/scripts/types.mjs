// Writes the kit's types into dist/, those of a plugin in one file, so that somebody can take that file alone. TypeScript itself writes one for each source.
import { spawnSync } from "node:child_process";
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, posix } from "node:path";
import { fileURLToPath } from "node:url";

const KIT = fileURLToPath(new URL("..", import.meta.url));
const TSC = join(KIT, "..", "..", "node_modules", "typescript", "bin", "tsc");

function tsc(...words) {
  const done = spawnSync(process.execPath, [TSC, ...words], { cwd: KIT, encoding: "utf8" });
  if (done.status !== 0) throw new Error(`the kit's types:\n${done.stdout}${done.stderr}`);
}

const folder = mkdtempSync(join(tmpdir(), "leafpeek-kit-types-"));
try {
  tsc("-p", "tsconfig.json", "--noEmit", "false", "--declaration", "--emitDeclarationOnly", "--outDir", folder);
  // The formats come from the web library, so TypeScript writes below the folder of both. The kit says their types itself
  const own = join(folder, "plugin-kit", "src");
  // elements.d.ts holds types alone, and TypeScript copies no such file
  const text = (name) => readFileSync([own, join(KIT, "src")].map((of) => join(of, `${name}.d.ts`)).find(existsSync), "utf8");
  const FROM = /^(import|export) (?:type )?(\{[^}]*\}|\*) from "(\.[^"]+)\.js";\n/gm;
  /** The source that another one takes from, by its name below src/. */
  const beside = (name, other) => posix.join(posix.dirname(name), other);
  /** The source of this name and all that its types rest on, but for `known`. */
  const reached = (name, known = new Set(), found = new Set()) => {
    if (known.has(name) || found.has(name)) return found;
    found.add(name);
    for (const [, , , other] of text(name).matchAll(FROM)) reached(beside(name, other), known, found);
    return found;
  };
  const joined = (names) => [...names].map((name) => text(name).replaceAll(FROM, "").replaceAll("\nexport {};\n", "\n").trim()).filter((one) => one !== "").join("\n\n");

  const kit = reached("index");
  // A plugin has no import, so what this file tells of is there as a type alone: a class, a function or a constant is reached through `LeafPeek`
  const VALUE = /^export declare (const|class|function) (\w+)/gm;
  const types = joined(kit);
  // Developers see what index.ts lists, and no other type that those rest on. The list at the end is what makes TypeScript keep the others to the file
  const listedIn = (name) => [
    ...[...text(name).matchAll(/^export (?:declare )?(?:interface|type|class|const|function) (\w+)/gm)].map(([, one]) => one),
    ...[...text(name).matchAll(FROM)].filter(([, how]) => how === "export").flatMap(([, , names, other]) => (names === "*" ? listedIn(beside(name, other)) : names.slice(1, -1).split(",").map((one) => one.trim()))),
  ];
  const listed = listedIn("index").sort();
  const own_alone = types.replaceAll(VALUE, "declare $1 $2").replaceAll(/^export (?:declare )?(interface|type) (?=\w)/gm, "$1 ");
  writeFileSync(join(KIT, "dist", "plugin-kit.d.ts"), `${own_alone}\n\nexport type { ${listed.join(", ")} };\n`);
  for (const entry of ["running", "testing"]) {
    const its = reached(entry, kit), taken = new Set();
    for (const name of its) {
      for (const [, , names, other] of text(name).matchAll(FROM)) if (kit.has(beside(name, other))) for (const one of names.slice(1, -1).split(",")) taken.add(one.replace("type ", "").trim());
    }
    writeFileSync(join(KIT, "dist", `${entry}.d.ts`), `import type { ${[...taken].sort().join(", ")} } from "./plugin-kit.js";\n\n${joined(its)}\n`);
  }
  tsc("--ignoreConfig", "--noEmit", "--strict", "--types", "", "--lib", "es2022", "--module", "nodenext", "dist/plugin-kit.d.ts", "dist/running.d.ts", "dist/testing.d.ts"); // two sources can have one name for two things
} finally {
  rmSync(folder, { recursive: true, force: true, maxRetries: 10 });
}
