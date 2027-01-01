// By hand: what it costs to look at what is kept while no game is shared, and then to share the game, with the fullest store that there can be. It takes about six minutes: five rounds of each of three ways, and then a minute or two in which the browser may clear up.
//
//     npm run build
//     caffeinate -i node tests/browser/measure/looking.mjs
//     node tests/browser/measure/looking.mjs --small      the same with few records, in which the numbers decide nothing
//
// All data are made up: the files of tests/from_0_4_0/folder, whose records are filled up with old visits. Each way has a browser of its own, a Chromium without a window with a profile that goes afterwards. The memory is that of the page's
// process, counted as the browser's own Task Manager does (devtools.mjs). Beside it stands what the system says that the process holds ("resident"), the larger number: in it is also what was given back and not yet needed by another program.
// The limits are those of the spec, docs/work/2026-12-31-a-plugin-s-page-is-there-without-a-shared-game-…, section 7. It ends with 1 when one is passed.
import { execFileSync } from "node:child_process";
import { readFileSync, readdirSync, rmSync } from "node:fs";
import { cpus, loadavg, release } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { parseArgs } from "node:util";
import * as browsers from "../../../tools/browser.mjs";
import { filesOf, folderFor, givenOut, noBrowser, noLibrary, noReader, pageWith, picture, reader, scripts, TESTS } from "../page.mjs";
import { fullRecords } from "../records.mjs";
import { noVersion04, version04 } from "../version-04.mjs";
import { Asks } from "./devtools.mjs";
import { median } from "./gate-parts.mjs";

const { values: { small } } = parseArgs({ options: { small: { type: "boolean" } } });
const RECORDS = "plugin-data/market_analyzer/scans.sqlite3", ROUNDS = 5, LIMITS = { memory: 1500, longer: 2000 }; // MB and milliseconds
const WAYS = ["fill", "first opening", "looks, then shares", "shares with another reader each time", "shares again with the same reader"];
const own = (name) => readFileSync(new URL(name, import.meta.url));
const load = () => loadavg()[0].toFixed(1);

/** What the system says that this process holds, in MB. Null on Windows. */
const resident = (pid) => (process.platform === "win32" ? null : Math.round(Number(execFileSync("ps", ["-o", "rss=", "-p", String(pid)], { encoding: "utf8" })) * 1024 / 1e6));

/** Now and then the browser gives no answer for a process as large as this one. Then it is asked again, three times in all. */
async function counted(asks, session) {
  for (let time = 1; ; time += 1) {
    try {
      return await asks.memory(session);
    } catch (error) {
      if (time === 3) throw error;
    }
  }
}

/** Counts as the page asks, until it tells what came of its visit. */
async function counting(page, profile) {
  const asks = await Asks.of(profile), all = [];
  let most = 0, session = null, pid = null;
  const target = async () => (await asks.ask("Target.getTargets")).targetInfos.find(({ type, url }) => type === "page" && url.startsWith(page.address));
  const peaks = setInterval(() => { if (pid) try { most = Math.max(most, resident(pid) ?? 0); } catch { /* the process has just ended */ } }, 200);
  try {
    for (;;) {
      const { where, what } = await page.get(300);
      if (where === "/told") return { told: what, all, most };
      session ??= (await asks.ask("Target.attachToTarget", { targetId: (await target()).targetId, flatten: true })).sessionId;
      if (what.clears) {
        await asks.ask("HeapProfiler.collectGarbage", {}, session);
        await asks.ask("Memory.simulatePressureNotification", { level: "critical" }, session);
        await new Promise((settle) => setTimeout(settle, 5000)); // the browser does not say when it has done so
      }
      const { page: its } = await counted(asks, session);
      [pid] = its.pids;
      const now = resident(pid);
      all.push({ what: what.what, size: Math.round(its.size * 1.048576), resident: now, most: Math.max(most, now ?? 0), parts: its.parts });
      most = 0;
      await asks.ask("Runtime.evaluate", { expression: "counted()" }, session);
    }
  } finally {
    clearInterval(peaks);
    asks.close();
  }
}

test("looking at what is kept, and sharing after it", { skip: noBrowser() || noLibrary() || noReader() || noVersion04() }, async (t) => {
  const folder = folderFor(t), top = join(TESTS, "from_0_4_0", "folder"), say = (line) => t.diagnostic(line);
  const kept = Object.fromEntries(readdirSync(top, { recursive: true, withFileTypes: true }).filter((one) => one.isFile()).map((one) => join(one.parentPath, one.name)).map((path) => [path.slice(top.length + 1).replaceAll("\\", "/"), readFileSync(path)]));
  if (!small) kept[RECORDS] = fullRecords(folder, 199_000_000);
  const files = { "index.html": pageWith("/page.js", '<body><script src="/tells.js"></script>'), "page.js": own("looking-page.js"), "picture.png": picture("shop.png"), ...scripts("reader-that-breaks.js"), ...filesOf("lib/"), ...version04(),
    "kept.json": JSON.stringify(Object.keys(kept)), ...Object.fromEntries(Object.entries(kept).map(([path, data]) => [`kept/${path}`, data])),
    ...Object.fromEntries(Object.entries(reader().files).map(([name, data]) => [`reader/1-0/${name}`, data])) };
  const page = await givenOut(t, files), profile = join(folder, "profile"), found = {};
  const start = (its, address, { log }) => browsers.start(browsers.program(), its, address, { log, more: ["--remote-debugging-port=0"] });
  say(`${process.platform} ${release()}, ${cpus()[0].model.trim()}, ${cpus().length} cores; ${browsers.program()}; ${(kept[RECORDS].length / 1e6).toFixed(2)} MB of records`);
  for (const way of WAYS) {
    files["visit.json"] = JSON.stringify({ way, rounds: ROUNDS });
    rmSync(join(profile, "DevToolsActivePort"), { force: true }); // the last browser's, whose port is closed
    const before = load();
    found[way] = await page.visit(profile, () => counting(page, profile), { gently: true, start });
    if (way === "fill") continue;
    const { told, all } = found[way];
    say(`\n${way} (load ${before} before, ${load()} after): ${JSON.stringify(told)}`);
    for (const { what, size, resident, most, parts } of all) say(`  ${what.padEnd(28)} ${String(size).padStart(5)} MB, resident ${String(resident).padStart(5)}, at most ${String(most).padStart(5)} since the last count (${Object.entries(parts).map(([name, part]) => `${name} ${part.toFixed(0)}`).join(", ")})`);
  }
  const rounds = found["looks, then shares"], counts = [...found["first opening"].all, ...rounds.all], memory = Math.max(...counts.map(({ size, most }) => Math.max(size, most)));
  const [after, without] = [rounds.told, found["shares with another reader each time"].told].map((all) => all.map(({ took }) => took)), longer = Math.max(...after) - median(without);
  const holds = (value, limit) => (value <= limit ? "holds" : "PASSED");
  say(`\nthe most memory at any moment while looking and sharing: ${memory} MB (limit ${LIMITS.memory}: ${holds(memory, LIMITS.memory)})`);
  say(`from the window to the first look, without looking before: ${without.join(", ")} ms; after looking: ${after.join(", ")} ms; longer by at most ${longer} ms (limit ${LIMITS.longer}: ${holds(longer, LIMITS.longer)})`);
  if (!small && (memory > LIMITS.memory || longer > LIMITS.longer)) process.exitCode = 1;
});
