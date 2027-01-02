// Runs one of npm's scripts with a temporary folder of its own, and removes that with all that the tests left in it: after a failed test too, and when the run is stopped or killed. A package.json has
//
//     "test": "node tools/in-own-folder.mjs test:within"
//
// and words after `npm test --` reach the script. A test that is started by itself has the system's temporary folder, as any program. What `cargo dev test` does is in rust/dev/src/keeping_out.rs.
//
// A second program removes the folder (`--removes`), since one that is killed does nothing any more. It notices the end of this one, however that came, by its standard input, which closes then.
import { spawn } from "node:child_process";
import { once } from "node:events";
import { lstatSync, mkdtempSync, readdirSync } from "node:fs";
import { rm } from "node:fs/promises";
import { constants, tmpdir } from "node:os";
import { basename, dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const ITSELF = fileURLToPath(import.meta.url), NAME = "leafpeek-web-";

/** What the tests should have removed themselves, such as "2 leafpeek-browser-". What a browser or npm leaves there has other names. */
function leftIn(folder) {
  const found = new Map();
  for (const name of readdirSync(folder)) {
    const [, kind] = /^(leafpeek.*)[A-Za-z0-9]{6}$/.exec(name) ?? [];
    if (kind) found.set(kind, (found.get(kind) ?? 0) + 1);
  }
  return [...found].sort().map(([kind, many]) => `${many} ${kind}`).join(", ");
}

/** Whether this is a folder as `runs` makes it: with such a name, right in the temporary folder, and no link to another place. */
const isOfARun = (folder) => dirname(folder) === resolve(tmpdir()) && /^[A-Za-z0-9]{6}$/.test(basename(folder).slice(NAME.length)) && basename(folder).startsWith(NAME) && lstatSync(folder, { throwIfNoEntry: false })?.isDirectory() === true;

async function removes(folder) {
  process.stdin.resume();
  await once(process.stdin, "end");
  if (!isOfARun(folder)) throw new Error(`${folder} is no temporary folder of a run, so nothing is removed`);
  // Ctrl+C in a terminal reaches this program too, and it has its work still to do
  const left = leftIn(folder);
  if (left) console.error(`The tests left these in the run's temporary folder: ${left}. They are removed with it.`);
  try {
    await rm(folder, { recursive: true, force: true, maxRetries: 20, retryDelay: 50 }); // a program that was just ended can hold its files for a moment. Each try waits 50 ms longer, so 10 seconds at most
  } catch (error) {
    console.error(`The temporary folder of this run stays, which fails no test. Is a program that a test started still running? ${error.message}`);
  }
}

async function runs(script, words) {
  const npm = process.env.npm_execpath;
  if (!script || !npm) throw new Error("npm starts this, by a script of a package.json: node tools/in-own-folder.mjs <another script>");
  const folder = mkdtempSync(join(resolve(tmpdir()), NAME));
  // Started by one that ends at once: whoever stops this program on Windows together with all that it started finds no way to the remover then. That one has the same ways in and out, and "close" waits for both.
  // The way in is a fourth one, since Node closes the usual one as soon as the first of them has ended
  const remover = spawn(process.execPath, [ITSELF, "--starts", folder], { windowsHide: true, stdio: ["ignore", "pipe", "inherit", "pipe"] }), open = remover.stdio?.[3];
  const removed = new Promise((settle) => { remover.once("close", settle); });
  // The first has ended once the second runs, and the tests begin after that. Windows makes a program asleep and then wakes it: whoever is killed between the two leaves one that sleeps for ever
  const isThere = await once(remover, "exit").then(([code]) => { if (code !== 0) throw new Error("see above"); return true; }).catch((error) => {
    console.error(`The temporary folder of this run stays, which fails no test, since the program that removes it could not be started: ${error.message}`);
    return false;
  });
  if (isThere) {
    remover.stdout.resume();
    open.on("error", () => {}); // that program ended early, and has said why
  }
  // Elsewhere than on Windows the tests go on when this program alone is killed. So they hold the other end of that input too, and the folder stays until they have ended
  const holds = isThere && process.platform !== "win32" ? [open] : [];
  const child = spawn(process.execPath, [npm, "run", script, ...(words.length ? ["--", ...words] : [])], { stdio: ["inherit", "inherit", "inherit", ...holds], env: { ...process.env, TMPDIR: folder, TMP: folder, TEMP: folder } });
  // Whoever stops this program waits until the tests have ended. Ctrl+C reaches them by itself, and a second one would keep them from tidying up. On Windows `kill` would end them at once
  process.on("SIGINT", () => {});
  for (const signal of ["SIGTERM", "SIGHUP"]) process.on(signal, () => child.kill(signal));
  const [code, signal] = await once(child, "exit");
  if (isThere) {
    open.destroy(); // and not `end`: Node reads no more from what it gave to another program as well, so it would never see that the other end is closed, and "close" would not come
    await removed;
  }
  process.exitCode = code ?? 128 + constants.signals[signal];
}

const [first, ...others] = process.argv.slice(2);
if (first === "--starts") {
  // `detached`: nor does a terminal that is closed end it
  spawn(process.execPath, [ITSELF, "--removes", ...others], { detached: true, windowsHide: true, stdio: [3, "inherit", "inherit"] }).unref();
} else if (first === "--removes") {
  for (const signal of ["SIGINT", "SIGTERM", "SIGHUP"]) process.on(signal, () => {});
  await removes(...others);
} else {
  await runs(first, others);
}
