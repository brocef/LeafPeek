// The check of what a build bundled: every file of the repository it bundled must be a recorded input.
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { notRecorded } from "../scripts/inputs.mjs";

const ROOT = join("/", "repository");
const at = (path: string) => join(ROOT, ...path.split("/"));

describe("notRecorded", () => {
  it("names a file a tracked one imports that is not recorded", () => {
    expect(notRecorded([at("web/local-app/src/main.tsx"), at("web/local-app/src/scratch.ts")], ["web/local-app/src/main.tsx"], ROOT))
      .toEqual(["web/local-app/src/scratch.ts"]);
  });

  it("takes files in node_modules, in the library's dist, virtual ids, queries and files outside the repository", () => {
    expect(notRecorded([
      at("node_modules/react/index.js"), at("web/library/node_modules/x/y.js"), at("web/library/dist/index.js"),
      "\0vite/modulepreload-polyfill.js", "virtual:thing", at("web/local-app/src/main.tsx") + "?used", join("/", "elsewhere", "x.js"),
    ], ["web/local-app/src/main.tsx"], ROOT)).toEqual([]);
  });

  it("does not take a file whose name only begins like the library's dist", () => {
    expect(notRecorded([at("web/library/distant.ts")], [], ROOT)).toEqual(["web/library/distant.ts"]);
  });
});
