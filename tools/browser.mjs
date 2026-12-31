// Finds a Chromium on this computer and starts it without a window, for the tests in a real browser (tests/browser/) and for whoever compares what is read there. No driver such as Playwright is needed: a page asks a
// small server of the test's own for what to do, and sends back what it found. It needs nothing but Node.
import { spawn, spawnSync } from "node:child_process";
import { globSync, statSync } from "node:fs";
import { homedir } from "node:os";
import { basename, delimiter, join } from "node:path";

/** There is no browser to use, and why. */
export class Failed extends Error {}

const isFile = (path) => statSync(path, { throwIfNoEntry: false })?.isFile() ?? false;
const numberOf = (folder) => Number(basename(folder).split("-").at(-1));

/** The folder in which Playwright keeps its browsers. */
export function playwrightFolder(env = process.env) {
  const usual = { darwin: join(homedir(), "Library", "Caches"), win32: env.LOCALAPPDATA || join(homedir(), "AppData", "Local") }[process.platform] ?? join(homedir(), ".cache");
  return env.PLAYWRIGHT_BROWSERS_PATH || join(usual, "ms-playwright");
}

/** The browsers that Playwright keeps on this computer: those that never have a window first, and of each kind the newest first. */
export function playwrightS(env = process.env) {
  const folder = playwrightFolder(env), found = [];
  for (const [kind, programs] of [["chromium_headless_shell", ["chrome-headless-shell", "headless_shell"]], ["chromium", ["chrome", "Chromium", "Google Chrome for Testing"]]]) {
    const versions = globSync(`${kind}-*`, { cwd: folder }).filter((name) => new RegExp(`^${kind}-\\d+$`).test(name)).sort((one, other) => numberOf(other) - numberOf(one));
    for (const version of versions) {
      for (const program of programs) {
        for (const pattern of [`*/${program}`, `*/${program}.exe`, `*/*.app/Contents/MacOS/${program}`]) found.push(...globSync(pattern, { cwd: join(folder, version) }).map((path) => join(folder, version, path)));
      }
    }
  }
  return found;
}

function installed(env) {
  if (process.platform === "darwin") return ["Chromium", "Google Chrome", "Microsoft Edge"].map((name) => `/Applications/${name}.app/Contents/MacOS/${name}`);
  if (process.platform === "win32") {
    const roots = ["ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA"].map((name) => env[name]).filter(Boolean);
    return ["Microsoft/Edge/Application/msedge.exe", "Google/Chrome/Application/chrome.exe"].flatMap((program) => roots.map((root) => join(root, program)));
  }
  const folders = (env.PATH ?? "").split(delimiter).filter(Boolean);
  return ["chromium", "chromium-browser", "google-chrome", "microsoft-edge"].flatMap((name) => folders.map((folder) => join(folder, name)));
}

/** The Chromium to use, or null when there is none. Nothing is ever fetched.
 * @param whole leaves out the small one that Playwright keeps besides, which never has a window: it knows no permissions of a site */
export function program(env = process.env, whole = false) {
  const named = env.LEAFPEEK_CHROMIUM;
  if (named && !isFile(named)) throw new Failed(`LEAFPEEK_CHROMIUM names ${named}, which does not exist.`);
  return named || ([...playwrightS(env), ...installed(env)].find((path) => isFile(path) && !(whole && /headless.shell/.test(path))) ?? null);
}

const running = new Set();
const SIGNALS = ["SIGINT", "SIGTERM", "SIGHUP"];
const endAll = () => { for (const one of running) one.kill("SIGKILL"); };
const stopped = () => process.exit(1); // which ends the browsers too

/** Starts this program, and ends it at the latest when this one ends. On Windows that holds however this one ends, since Node ties what it starts to itself there. Elsewhere a program that is killed ends nothing.
 * @param log the number of an open file for what the program writes
 * @returns what `spawn` gives, with `ended`: a promise of its exit code, or of the signal that ended it. And with `gone`: a promise that it and all that it started itself have ended. A browser's helpers hold files
 *   of its profile for a moment longer. They hold its way out too, which closes with the last of them */
export function tied(file, words, log = "ignore") {
  const began = Date.now(), child = spawn(file, words, { stdio: ["ignore", "pipe", log] });
  child.began = began;
  child.stdout.resume(); // nobody reads what it says there
  if (running.size === 0) {
    process.on("exit", endAll);
    for (const signal of SIGNALS) process.on(signal, stopped);
  }
  running.add(child);
  child.gone = new Promise((settle) => { child.once("close", () => settle()); });
  child.ended = new Promise((settle) => {
    const over = (how) => {
      if (!running.delete(child)) return;
      if (running.size === 0) {
        process.off("exit", endAll);
        for (const signal of SIGNALS) process.off(signal, stopped);
      }
      settle(how);
    };
    child.once("exit", (code, signal) => over(code ?? signal));
    child.once("error", (error) => over(String(error))); // it could not be started
  });
  return child;
}

/** On Windows, what a program that `tied` gave has itself started and that still runs, each by its name, its number and its kind, such as "msedge.exe 1234 crashpad-handler". Windows keeps the number of who started a
 * program, also when that one has ended. The number can be another program's by then, so what began before it does not count. Elsewhere, or when Windows does not answer, null. It takes about a second. */
export function leftOf({ pid, began }) {
  if (process.platform !== "win32") return null;
  const asks = `$ErrorActionPreference = 'Stop'; Get-CimInstance Win32_Process -Filter 'ParentProcessId=${Number(pid)}' | ForEach-Object { [pscustomobject]@{ name = $_.Name; pid = $_.ProcessId;
    began = ([DateTimeOffset]$_.CreationDate).ToUnixTimeMilliseconds(); kind = [regex]::Match([string]$_.CommandLine, '--type=([\w.-]+)').Groups[1].Value } | ConvertTo-Json -Compress }`;
  const { status, stdout } = spawnSync(join(process.env.SystemRoot ?? "C:\\Windows", "System32", "WindowsPowerShell", "v1.0", "powershell.exe"), ["-NoProfile", "-NonInteractive", "-Command", asks], { encoding: "utf8", timeout: 20_000, windowsHide: true });
  if (status !== 0) return null;
  return stdout.split(/\r?\n/).filter(Boolean).map((line) => JSON.parse(line)).filter((one) => one.began >= began - 1000).map((one) => `${one.name} ${one.pid} ${one.kind}`.trim());
}

/** A Chromium without a window at this address, with a new and empty `profile`: the browser of the person at this computer is never touched. It reaches this computer only.
 * @param more other options */
export function start(chromium, profile, address, { log, more = [] } = {}) {
  return tied(chromium, [
    "--headless", `--user-data-dir=${profile}`, "--no-first-run", "--no-default-browser-check", "--disable-background-networking", "--disable-sync",
    "--use-mock-keychain", "--password-store=basic", // the profile is thrown away, so the system's store of passwords is not asked
    "--no-proxy-server", "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1", ...(log === undefined ? [] : ["--enable-logging=stderr"]), ...more, address], log);
}
