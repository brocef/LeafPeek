// `npm run test:other-reader`: all tests with the other word in shared/which-reader.ts, so that neither the way to the reader in Rust nor the way back rots. The pages hold the choice from their build on, so the word has to stand in
// the file. It is put back at the end, also when a test fails or the run is stopped. Should it be killed, Git shows the changed file, and `npm run site -- deploy` refuses to go on with a change that is in no commit.
import { spawnSync } from "node:child_process";
import { readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

const folder = fileURLToPath(new URL("../", import.meta.url)), file = fileURLToPath(new URL("../shared/which-reader.ts", import.meta.url));
const LINE = /^(export const READER: Which = )"(rust|python)";$/m;
const before = readFileSync(file, "utf8");
const [, , word] = before.match(LINE) ?? [];
if (!word) throw new Error("shared/which-reader.ts does not hold its word in the usual line any more. Change this program with it.");
const other = word === "rust" ? "python" : "rust";
const npm = (...args) => spawnSync("npm", args, { cwd: folder, stdio: "inherit", shell: process.platform === "win32" }).status;

for (const signal of ["SIGINT", "SIGTERM"]) process.on(signal, () => undefined); // npm gets Ctrl+C too and ends; then what follows is still done
let code = 1;
try {
  console.log(`These tests run with "${other}" in shared/which-reader.ts.`);
  writeFileSync(file, before.replace(LINE, `$1"${other}";`));
  code = npm("test") || npm("run", "test:full");
} finally {
  writeFileSync(file, before);
}
console.log(`shared/which-reader.ts says "${word}" again. The build in .next still has the other reader: \`npm run build\` makes a right one.`);
process.exitCode = code ?? 1;
