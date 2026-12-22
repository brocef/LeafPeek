// Next.js calls this once at its start. When it throws, Next.js stays up and answers 500, so orStop ends the program itself.
export async function register(): Promise<void> {
  // The build also makes a copy for Next.js's other runtime, which this server never uses and which has no Postgres. The
  // condition keeps the imports out of that copy.
  if (process.env.NEXT_RUNTIME === "nodejs") {
    const { checkNumber, nextDatabase } = await import("./shared/database.ts");
    const { log } = await import("./shared/log.ts");
    const { orStop } = await import("./shared/start.ts");
    await orStop(() => checkNumber(nextDatabase()));
    log("Next.js has started");
  }
}
