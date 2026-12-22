// Removes what a container test made in Docker once its standard input ends: when the test is done, and also when the test's
// process was killed. Called with the name of the test's Compose project, and removes only what bears that name, and with the test's
// temporary folder.
import { execFileSync } from "node:child_process";
import { once } from "node:events";
import { rmSync } from "node:fs";

const [project, folder] = process.argv.slice(2);
if (!/^leafpeek-test-[0-9a-f]+$/.test(project ?? "")) throw new Error("not the name of a test's project");
if (!/[\\/]leafpeek-test-\w+$/.test(folder ?? "")) throw new Error("not a test's folder");

const docker = (...args: string[]) => execFileSync("docker", args, { encoding: "utf8", stdio: ["ignore", "pipe", "inherit"] }).split("\n").filter(Boolean);
const LABEL = ["--filter", `label=com.docker.compose.project=${project}`];

for (const signal of ["SIGINT", "SIGTERM"] as const) process.on(signal, () => undefined); // the input's end is the one way to stop it
await once(process.stdin.resume(), "end");

// The networks and volumes can go only after the containers, and an image only after what runs it.
for (const [list, remove] of [
  [["ps", "--all"], ["rm", "--force", "--volumes"]],
  [["network", "ls"], ["network", "rm"]],
  [["volume", "ls"], ["volume", "rm"]],
  [["image", "ls", "--all"], ["image", "rm", "--force"]],
] as const) {
  const found = [...new Set(docker(...list, "--quiet", ...LABEL))];
  if (found.length > 0) docker(...remove, ...found);
}
rmSync(folder!, { recursive: true, force: true });
