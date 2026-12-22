// Loaded into the session program of a test: it ends when the test's process is gone, also when that was stopped and could clean up
// nothing. Its standard input ends then. Nothing here is part of the server that people run.
process.stdin.on("end", () => process.exit(1)).resume();
process.stdin.unref(); // it does not keep the program from ending
