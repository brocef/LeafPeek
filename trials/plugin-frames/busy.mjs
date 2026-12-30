// Keeps `n` cores busy for `minutes`, so that a hidden page gets little time. node busy.mjs <n> <minutes>
// The programs have the lowest ordinary priority (nice 20): other work on the computer goes before them, and macOS's background priority after them. With that background priority they held up no page.
import { spawn } from "node:child_process";
const [n, minutes] = process.argv.slice(2).map(Number), end = Date.now() + minutes * 60000;
if (process.env.ONE) while (Date.now() < end);
else {
  const all = Array.from({ length: n }, () => spawn("nice", ["-n", "20", process.execPath, import.meta.filename, "1", String(minutes)], { env: { ...process.env, ONE: "1" }, stdio: "ignore" }));
  const stop = () => { for (const one of all) one.kill("SIGKILL"); process.exit(0); };
  process.on("SIGTERM", stop); process.on("SIGINT", stop);
}
