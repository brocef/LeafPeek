// The container's health check: ends with 0 only when Next.js and the session program both say that they are well. The ports are
// 3000 and 3001 unless others are given.
const [port = "3000", sessionPort = "3001"] = process.argv.slice(2);

/** Milliseconds for both answers. Next.js itself gives the database 5 seconds. */
const LIMIT = 6000;

const isWell = (port: string) =>
  fetch(`http://localhost:${port}/health`, { signal: AbortSignal.timeout(LIMIT) }).then(({ status }) => status === 200, () => false);

const well = await Promise.all([isWell(port), isWell(sessionPort)]);
process.exit(well.every(Boolean) ? 0 : 1);

export {}; // makes this file a module, which may wait at its top level
