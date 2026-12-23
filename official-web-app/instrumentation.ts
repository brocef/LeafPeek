// Next.js calls this once at its start. When it throws, Next.js stays up and answers 500, so orStop ends the program itself.
export async function register(): Promise<void> {
  // The build also makes a copy for Next.js's other runtime, which this server never uses and which has no Postgres. The
  // condition keeps the imports out of that copy.
  if (process.env.NEXT_RUNTIME === "nodejs") {
    const { checkNumber, ourDatabase } = await import("./shared/database.ts");
    const { startSettings } = await import("./shared/development.ts");
    const { log } = await import("./shared/log.ts");
    const { orStop, StartProblem } = await import("./shared/start.ts");
    const { takeOnlyOurs } = await import("./app/only-ours.ts");
    takeOnlyOurs();
    await orStop(async () => {
      await startSettings(process.env);
      try {
        await checkNumber(ourDatabase());
      } catch (error) {
        if (error instanceof StartProblem) throw error;
        // The pages open without the database, and /health says that it is away. A program that ended would answer nothing.
        log("the database does not answer", { error });
      }
    });
    log("Next.js has started");
  }
}
