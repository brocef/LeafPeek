// Two builds of the same source have the same version, so that building the image again announces nothing. `npm run test:full` runs this
// alone, right after its build: it builds once more in the same place, and the other tests then use that build.
import { readFileSync, rmSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { expect, it } from "vitest";
import { versionOf } from "../../shared/version.ts";
import { runFile } from "../program.ts";

const BUILD = fileURLToPath(new URL("../../.next", import.meta.url));
const READER = fileURLToPath(new URL("../../reader", import.meta.url));
const number = () => readFileSync(`${BUILD}/BUILD_ID`, "utf8");

it("a second build has another random number and the same version", async () => {
  rmSync(`${BUILD}/cache`, { recursive: true, force: true }); // as in the image, where nothing is left of a build before
  const [before, version] = [number(), versionOf(BUILD, READER)];
  await using build = runFile("scripts/build.mjs", {});
  expect(await build.ended, build.output).toBe(0);
  expect(number()).not.toBe(before);
  expect(versionOf(BUILD, READER)).toBe(version);
});
