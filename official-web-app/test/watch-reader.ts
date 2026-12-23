// Reads the reader's files again and again, in a thread of its own, as the proxy does while a start works on them. It is told to begin with a list
// of files, each with the checksum that it should have, and to stop with "stop"; then it tells what it met that no player may meet.
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { setImmediate } from "node:timers/promises";
import { parentPort } from "node:worker_threads";

export type Watched = { path: string; good: string };
export type Met = { rounds: number; wrong: string[] };

function sumOf(path: string): string {
  try {
    return createHash("sha256").update(readFileSync(path)).digest("hex");
  } catch {
    return "missing";
  }
}

let over = false;
parentPort!.on("message", async (told: Watched[] | "stop") => {
  if (told === "stop") return void (over = true);
  over = false;
  const files = told.map((file) => ({ ...file, now: sumOf(file.path) })); // a damaged one may stay so until it is replaced
  parentPort!.postMessage("reading");
  const met: Met = { rounds: 0, wrong: [] };
  while (!over || met.rounds === 0) {
    for (const file of files) {
      const sum = sumOf(file.path);
      if (sum !== file.now && sum !== file.good) met.wrong.push(`${file.path}: ${sum === "missing" ? sum : "neither the old nor the new one"}`);
      if (sum === file.good) file.now = sum; // from here on nothing else is right
    }
    met.rounds += 1;
    await setImmediate();
  }
  parentPort!.postMessage(met);
});
