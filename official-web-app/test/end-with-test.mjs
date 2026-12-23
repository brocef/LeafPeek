// Loaded into a program of a test, and into every Node program which that one starts: it ends when the test's process is gone, also when that
// was stopped and could clean up nothing. It holds a connection to the test (tie.ts), which the system closes with the test's process.
// Nothing here is part of the server that people run.
//
// It must not read the standard input. A program and those it starts share that, and on Windows one that waits for it holds up the others.
import { connect } from "node:net";

const [port, tie] = new URL(import.meta.url).search.slice(1).split("-");
const test = connect({ host: "127.0.0.1", port: Number(port) });
test.on("error", () => undefined).on("close", () => process.exit(1)).resume();
test.write(`${JSON.stringify({ tie, pid: process.pid, parent: process.ppid, file: process.argv[1] ?? "" })}\n`);
test.unref(); // it does not keep the program from ending
