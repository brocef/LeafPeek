// `npm run dev`, as a developer runs it, on a free port. Next.js allows one such program in a folder at a time.
import { once } from "node:events";
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { createServer, type AddressInfo } from "node:net";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { runTied, type Program } from "./program.ts";

async function freePort(): Promise<string> {
  const server = createServer().listen(0, "localhost");
  await once(server, "listening");
  const { port } = server.address() as AddressInfo;
  server.close();
  await once(server, "close");
  return String(port);
}

export type Dev = { program: Program; port: string; home: string };

/** Starts it, and waits until it is there. It reads no settings file of this computer, but those given here.
 * @param files the names of settings files, or of the reader's files in `reader/`, and what each holds
 * @param more further arguments: the folder for LeafPeek's data, which turns development mode on, and then that of the task files; or `--plain` */
export async function startDev(settings: Record<string, string>, files: Record<string, string | Buffer> = {}, ...more: string[]): Promise<Dev> {
  const port = await freePort();
  const folder = mkdtempSync(join(tmpdir(), "leafpeek-test-"));
  for (const [name, text] of Object.entries(files)) {
    mkdirSync(dirname(join(folder, name)), { recursive: true });
    writeFileSync(join(folder, name), text);
  }
  const program = runTied("scripts/dev.ts", settings, port, folder, ...more);
  void program.ended.finally(() => rmSync(folder, { recursive: true, force: true }));
  try {
    await program.line(/Next\.js has started/);
    return { program, port, home: `http://localhost:${port}` };
  } catch (error) {
    await program.stop();
    throw error;
  }
}
