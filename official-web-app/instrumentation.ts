// Next.js calls this once at its start. When it throws, Next.js stays up and answers 500, so orStop ends the program itself.
export async function register(): Promise<void> {
  // The build also makes a copy for Next.js's other runtime, which this server never uses and which has no Postgres. The
  // condition keeps the imports out of that copy.
  if (process.env.NEXT_RUNTIME === "nodejs") {
    const { checkNumber, ourDatabase } = await import("./shared/database.ts");
    const { startSettings } = await import("./shared/development.ts");
    const { log } = await import("./shared/log.ts");
    const { orStop } = await import("./shared/start.ts");
    const { takeOnlyOurs } = await import("./app/only-ours.ts");
    takeOnlyOurs();
    await orStop(async () => {
      await startSettings(process.env);
      await checkNumber(ourDatabase());
    });
    log("Next.js has started");
  }
}
