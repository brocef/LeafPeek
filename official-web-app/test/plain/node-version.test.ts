// With a Node that is too old, `database/migrate.ts` run by hand would do nothing and seem to work. So installing the packages must
// fail then, and not only warn.
import { execFile } from "node:child_process";
import { copyFileSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { expect, it } from "vitest";

it("npm refuses to install the app's packages with another Node than the app asks for", async () => {
  const folder = mkdtempSync(join(tmpdir(), "leafpeek-test-"));
  try {
    copyFileSync(fileURLToPath(new URL("../../.npmrc", import.meta.url)), join(folder, ".npmrc"));
    const install = (node: string) => {
      writeFileSync(join(folder, "package.json"), JSON.stringify({ name: "a-test", version: "0.0.0", engines: { node } }));
      return new Promise<string>((resolve) => {
        execFile("npm", ["install", "--offline", "--no-audit", "--no-fund"], { cwd: folder, shell: process.platform === "win32" }, (error, _, said) => resolve(error ? said : "installed"));
      });
    };
    expect(await install(">=24")).toBe("installed");
    expect(await install(">=99")).toContain("EBADENGINE");
  } finally {
    rmSync(folder, { recursive: true, force: true });
  }
}, 30_000);
