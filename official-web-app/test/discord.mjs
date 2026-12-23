// Loaded into the Next.js of a test with NODE_OPTIONS=--import, before anything else: what the server asks Discord goes to the
// test's made-up Discord (discord.ts) instead. Nothing here is part of the server that people run.
const madeUp = process.env.LEAFPEEK_TEST_DISCORD;
const realFetch = globalThis.fetch;

globalThis.fetch = async (input, init) => {
  const address = String(input?.url ?? input);
  if (address.startsWith("http://localhost:")) return realFetch(input, init); // the container's health check asks the server itself
  if (!address.startsWith("https://discord.com/")) {
    process.stdout.write("a test's server asked an outside address\n");
    throw new TypeError("no outside address in a test");
  }
  return realFetch(address.replace("https://discord.com", madeUp), init);
};

// The 15 seconds a sign-in may take are over when the test says so: each such timer asks the made-up Discord, which answers then.
const { setTimeout: realSetTimeout, clearTimeout: realClearTimeout } = globalThis;
const stopped = new WeakSet();
const ours = (work, delay, ...rest) => {
  const timer = realSetTimeout(work, delay, ...rest);
  if (delay === 15_000) {
    realFetch(`${madeUp}/limit`).then(() => {
      if (stopped.has(timer)) return;
      realClearTimeout(timer);
      work(...rest);
    }, () => undefined);
  }
  return timer;
};
globalThis.setTimeout = Object.defineProperties(ours, Object.getOwnPropertyDescriptors(realSetTimeout));
globalThis.clearTimeout = (timer) => {
  if (typeof timer === "object" && timer) stopped.add(timer);
  realClearTimeout(timer);
};
