// npm's tests have a temporary folder of the run, which goes with it, however the run ends (tools/in-own-folder.mjs). What stands for npm here is a made-up one.
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, symlinkSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { basename, dirname, join } from "node:path";
import { test } from "node:test";
import { fileURLToPath, pathToFileURL } from "node:url";

const TOOL = fileURLToPath(new URL("../../tools/in-own-folder.mjs", import.meta.url));
// It tells its words and its temporary folder, and leaves a folder and a file there. "fails" ends then, and "waits" only when its input does,
// after some programs more, so that the one that starts the remover has long ended
const NPM = `import { existsSync, mkdirSync, mkdtempSync, writeFileSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { tmpdir } from "node:os";
import { join } from "node:path";
const words = process.argv.slice(2);
mkdtempSync(join(tmpdir(), "leafpeek-made-up-"));
mkdirSync(join(tmpdir(), "of a browser"));
writeFileSync(join(tmpdir(), "of a browser", "file"), "");
console.log(JSON.stringify({ words, folders: [process.env.TMPDIR, process.env.TMP, process.env.TEMP] }));
if (words[1] === "fails") process.exitCode = 3;
else process.stdin.resume().once("end", () => {
  for (let n = 0; n < 5; n += 1) spawnSync(process.execPath, ["-e", ""]);
  writeFileSync(process.env.SAYS, existsSync(process.env.TMPDIR) ? "was there" : "was gone");
});
`;

/** The tool with the made-up npm, and what that one told. `over` comes when the tool and all that it started have ended, since each holds the output. */
async function started(t, words, { before = [], asWritten = (folder) => folder } = {}) {
  const home = mkdtempSync(join(tmpdir(), "leafpeek-in-own-"));
  t.after(() => rmSync(home, { recursive: true, force: true, maxRetries: 10 }));
  const within = mkdtempSync(join(home, "system-")), written = asWritten(within), npm = join(home, "npm.mjs"), says = join(home, "says");
  writeFileSync(npm, NPM);
  const child = spawn(process.execPath, [...before, TOOL, ...words], { env: { ...process.env, npm_execpath: npm, SAYS: says, TMPDIR: written, TMP: written, TEMP: written } });
  const wrote = { text: "" }, over = once(child, "close").then(([code]) => code);
  child.stderr.setEncoding("utf8").on("data", (text) => { wrote.text += text; });
  child.stdin.on("error", () => {}); // the one who read it was killed
  t.after(() => child.stdin.destroy()); // so that nothing waits for ever after a failed test
  const [first] = await Promise.race([once(child.stdout.setEncoding("utf8"), "data"), over.then((code) => { throw new Error(`it ended with ${code} before the tests began:\n${wrote.text}`); })]);
  return { child, over, wrote, within, says, told: JSON.parse(first) };
}

test("the folder is the run's own, and goes after a failed test, whose code is kept", async (t) => {
  const { over, wrote, within, told } = await started(t, ["fails", "--one", "two words"]);
  assert.deepEqual(told.words, ["run", "fails", "--", "--one", "two words"]);
  const [folder] = told.folders;
  assert.ok(folder.startsWith(join(within, "leafpeek-web-")), folder);
  assert.deepEqual(told.folders, [folder, folder, folder]);
  assert.equal(await over, 3);
  assert.deepEqual(readdirSync(within), []);
  assert.match(wrote.text, /^The tests left these in the run's temporary folder: 1 leafpeek-made-up-\. They are removed with it\.\r?\n$/);
});

test("it stays as long as the tests run", async (t) => {
  const { child, over, within, says } = await started(t, ["waits"]);
  child.stdin.end();
  assert.equal(await over, 0);
  assert.equal(readFileSync(says, "utf8"), "was there");
  assert.deepEqual(readdirSync(within), []);
});

test("it goes also when the run is killed, once the tests have ended", async (t) => {
  const { child, over, within, says } = await started(t, ["waits"]);
  child.kill("SIGKILL");
  await once(child, "exit");
  child.stdin.end();
  await over;
  assert.deepEqual(readdirSync(within), []);
  // Windows ends with a Node program what that one started
  if (process.platform === "win32") assert.ok(!existsSync(says));
  else assert.equal(readFileSync(says, "utf8"), "was there");
});

test("it goes also where the temporary folder is written in a roundabout way", async (t) => {
  for (const asWritten of [(folder) => `${folder}/.`, (folder) => join(folder, "..").concat("//./", basename(folder)), (folder) => `${folder}/`]) {
    const { over, within, told } = await started(t, ["fails"], { asWritten });
    assert.equal(await over, 3);
    assert.equal(dirname(told.folders[0]), within);
    assert.deepEqual(readdirSync(within), []);
  }
});

test("without the program that removes it the tests run all the same, and their code is kept", async (t) => {
  const home = mkdtempSync(join(tmpdir(), "leafpeek-in-own-")), without = join(home, "without.mjs");
  t.after(() => rmSync(home, { recursive: true, force: true, maxRetries: 10 }));
  writeFileSync(without, `import programs from "node:child_process";
import { syncBuiltinESMExports } from "node:module";
const { spawn } = programs;
programs.spawn = (file, words, how) => spawn(words.includes("--starts") ? "no-such-program" : file, words, how);
syncBuiltinESMExports();
`);
  const before = ["--import", pathToFileURL(without).href];
  const failed = await started(t, ["fails"], { before }), waits = await started(t, ["waits"], { before });
  waits.child.stdin.end();
  assert.deepEqual([await failed.over, await waits.over, readFileSync(waits.says, "utf8")], [3, 0, "was there"]);
  for (const { wrote, within } of [failed, waits]) {
    assert.match(wrote.text, /^The temporary folder of this run stays, which fails no test, since the program that removes it could not be started: .*no-such-program.*\r?\n$/);
    assert.equal(readdirSync(within).length, 1);
  }
});

test("Ctrl+C is not handed on, since the tests have it already", { skip: process.platform === "win32" && "Windows has no SIGINT for one program" }, async (t) => {
  const { child, over, within, says } = await started(t, ["waits"]);
  child.kill("SIGINT");
  child.stdin.end();
  assert.equal(await over, 0);
  assert.equal(readFileSync(says, "utf8"), "was there");
  assert.deepEqual(readdirSync(within), []);
});

test("it goes also when the run is asked to stop", { skip: process.platform === "win32" && "Windows has no SIGTERM" }, async (t) => {
  const { child, over, within } = await started(t, ["waits"]);
  child.kill("SIGTERM");
  assert.equal(await over, 128 + 15);
  assert.deepEqual(readdirSync(within), []);
});

test("it removes nothing but a folder that a run made", async (t) => {
  const home = mkdtempSync(join(tmpdir(), "leafpeek-in-own-")), system = join(home, "system"), kept = join(home, "leafpeek-web-abcdef");
  t.after(() => rmSync(home, { recursive: true, force: true, maxRetries: 10 }));
  const others = [kept, join(system, "leafpeek-web-"), join(system, "leafpeek-web-abcdefg"), join(system, "another-abcdef"), join(system, "leafpeek-web-within", "leafpeek-web-abcdef"), system];
  for (const folder of others) {
    mkdirSync(folder, { recursive: true });
    writeFileSync(join(folder, "file"), "");
  }
  const link = join(system, "leafpeek-web-linked");
  symlinkSync(kept, link, "junction"); // for which Windows asks no rights
  for (const folder of [...others, link, join(system, "leafpeek-web-abcdef", "..", "..", "leafpeek-web-abcdef"), join(system, "leafpeek-web-nobody"), ""]) {
    const child = spawn(process.execPath, [TOOL, "--removes", folder], { env: { ...process.env, TMPDIR: system, TMP: system, TEMP: system }, stdio: ["ignore", "ignore", "pipe"] });
    let said = "";
    child.stderr.setEncoding("utf8").on("data", (text) => { said += text; });
    assert.equal((await once(child, "close"))[0], 1, folder);
    assert.match(said, /is no temporary folder of a run, so nothing is removed/, folder);
    for (const one of others) assert.ok(existsSync(join(one, "file")), one);
    assert.ok(existsSync(link));
  }
});

test("without npm it says how it is started", async () => {
  const child = spawn(process.execPath, [TOOL, "test:within"], { env: { ...process.env, npm_execpath: "" }, stdio: ["ignore", "ignore", "pipe"] });
  let said = "";
  child.stderr.setEncoding("utf8").on("data", (text) => { said += text; });
  const [code] = await once(child, "close");
  assert.equal(code, 1);
  assert.match(said, /npm starts this, by a script of a package\.json/);
});
