// That no run of the tests leaves a program behind, and that what sees to it stays out of the programs' way (end-with-test.mjs).
import { once } from "node:events";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { createServer, type AddressInfo, type Socket } from "node:net";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { afterEach, beforeEach, expect, it } from "vitest";
import { Program, runTied } from "../program.ts";

let folder: string;
beforeEach(() => { folder = mkdtempSync(join(tmpdir(), "leafpeek-test-")); });
afterEach(() => rmSync(folder, { recursive: true, force: true }));

/** Writes a program into the folder, and gives its path. */
function file(name: string, text: string): string {
  writeFileSync(join(folder, name), text);
  return join(folder, name);
}

/** A program that starts others as scripts/dev.ts and container/start.ts do: they share its standard input and output. */
const starting = (...files: string[]) => file("starting.mjs", `
  import { spawn } from "node:child_process";
  for (const file of ${JSON.stringify(files)}) spawn(process.execPath, [file], { stdio: "inherit" });`);

it("when the test's process is killed, a program and all that it started end, and until then each of them writes", async () => {
  // Each program that is started holds a connection to this server, which closes when it ends.
  const here = new Set<Socket>();
  const server = createServer((socket) => { here.add(socket.on("error", () => undefined)); socket.write("welcome"); }).listen(0, "127.0.0.1");
  await once(server, "listening");
  const stays = (name: string) => file(`${name}.mjs`, `
    import { connect } from "node:net";
    connect(${(server.address() as AddressInfo).port}, "127.0.0.1").on("data", () => console.log("${name} is there")).on("close", () => process.exit());`);
  const test = file("test.mjs", `
    import { runTied } from ${JSON.stringify(new URL("../program.ts", import.meta.url).href)};
    const program = runTied(${JSON.stringify(starting(stays("one"), stays("two")))}, {});
    await Promise.all([program.line(/one is there/), program.line(/two is there/)]);
    console.log("both are there");
    await program.ended;`);
  try {
    await using program = new Program(process.execPath, [test]);
    await program.line(/both are there/);
    // Not with `once` of node:events, which fails at an error: Windows resets the connection of a program ended by force.
    const ends = [...here].map((socket) => new Promise((closed) => socket.resume().once("close", closed)));
    expect(ends).toHaveLength(2);
    await program.stop("SIGKILL");
    await Promise.all(ends);
  } finally {
    for (const socket of here) socket.destroy(); // so that a failure leaves none behind either
    server.close();
  }
});

it("the standard input is left to the programs: all that is written to it reaches the one that reads it", async () => {
  const reads = file("reads.mjs", `
    import { createInterface } from "node:readline";
    console.log("it reads");
    for await (const line of createInterface({ input: process.stdin })) console.log("it read " + line + ".");`);
  await using program = runTied(starting(reads), {});
  await program.line(/it reads/);
  for (let line = 1; line <= 50; line += 1) {
    program.write(`${line}\n`);
    await program.line(new RegExp(`it read ${line}\\.`));
  }
});
