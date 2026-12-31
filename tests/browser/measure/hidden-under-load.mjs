// By hand, on a computer with nothing else to do: whether a plugin is started again though nothing has ended, while the page lies behind another tab and twice as many programs as the computer has cores each keep one busy.
//
//     npm run build
//     node --test tests/browser/measure/hidden-under-load.mjs
//
// It takes 10 minutes; MINUTES=2 makes it shorter. ONLY_PLUGINS=1, on a Mac, slows down the plugins' process alone, by the system's priority for work in the background. It stops only programs that it has started.
import assert from "node:assert/strict";
import { execFileSync, spawn } from "node:child_process";
import { availableParallelism, constants, loadavg, setPriority } from "node:os";
import { test } from "node:test";
import { COUNTS, OURS, isAgain, notHere, opened } from "../beside-the-reader.mjs";

const MINUTES = Number(process.env.MINUTES ?? 10), CORES = availableParallelism();

test(`nothing is started again in ${MINUTES} minutes behind another tab, beside ${2 * CORES} busy programs`, { skip: notHere() }, async (t) => {
  await opened(t, { files: { counts: COUNTS } }, async ({ run, draws, plugins, tools, page }) => {
    await draws();
    const processes = await plugins();
    if (process.env.ONLY_PLUGINS) for (const id of processes) execFileSync("taskpolicy", ["-b", "-p", String(id)]);
    await tools.tab(`${page.address}other.html`);
    assert.equal(await run("hidden()"), true);
    const busy = Array.from({ length: 2 * CORES }, () => spawn(process.execPath, ["-e", `const end = Date.now() + ${(MINUTES + 1) * 60_000}; while (Date.now() < end);`], { stdio: "ignore" }));
    const before = await run("counts()"), loads = [];
    try {
      for (const { pid } of busy) setPriority(pid, constants.priority.PRIORITY_LOW);
      for (let minute = 0; minute < MINUTES; minute += 1) {
        await new Promise((settle) => setTimeout(settle, 60_000)); // the time itself is what is tried
        loads.push(loadavg()[0].toFixed(0)); // always 0 on Windows, which knows no such number
      }
      const after = await run("counts()"), names = [...OURS, "counts"], now = await run("plugins()"), again = isAgain(now, names), log = await run("log()");
      t.diagnostic(`${CORES} cores; load in each minute ${loads.join(" ")}; ${after.drawings - before.drawings} drawings of one plugin; ${after.guards} new guards were started; the reader was held up for ${(await run("held()")).toFixed(0)} ms at most`);
      t.diagnostic(`started again ${again ?? "too often, and one is off"}: ${log.filter((line) => line.includes("crashed")).join("\n") || "nothing"}`);
      assert.equal(again, 0);
    } finally {
      busy.forEach((one) => one.kill("SIGKILL"));
    }
  });
});
