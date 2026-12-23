// The container's health check: ends with 0 only when Next.js says that it is well. The port is 3000 unless another is given.
const [port = "3000"] = process.argv.slice(2);

/** Milliseconds for the answer. Next.js itself gives the database 5 seconds. */
const LIMIT = 6000;

const isWell = await fetch(`http://localhost:${port}/health`, { signal: AbortSignal.timeout(LIMIT) }).then(({ status }) => status === 200, () => false);
process.exit(isWell ? 0 : 1);

export {}; // makes this file a module, which may wait at its top level
