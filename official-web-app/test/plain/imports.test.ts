// Who may import what, read from the sources themselves (the spec's criterion 2).
import { readdirSync, readFileSync } from "node:fs";
import { dirname, join, relative, resolve, sep } from "node:path";
import { fileURLToPath } from "node:url";
import { expect, it } from "vitest";

const APP = fileURLToPath(new URL("../../", import.meta.url));
const LEFT_OUT = new Set(["node_modules", ".next", "test"]);
const SOURCE = /\.(ts|tsx|mts|js|mjs)$/;

function sources(folder = APP): string[] {
  return readdirSync(folder, { withFileTypes: true }).flatMap((entry) => {
    const path = join(folder, entry.name);
    if (entry.isDirectory()) return LEFT_OUT.has(entry.name) ? [] : sources(path);
    return SOURCE.test(entry.name) ? [relative(APP, path).split(sep).join("/")] : [];
  });
}

/** Whether the text imports this package or a part of it, in any of the ways a file can. */
function imports(text: string, name: string): boolean {
  return new RegExp(`(from|import|require)\\s*\\(?\\s*["'\`]${name}(/[^"'\`]*)?["'\`]`).test(text);
}

const importers = (name: string) => sources().filter((path) => imports(readFileSync(join(APP, path), "utf8"), name));

it("reads the app's sources", () => {
  expect(sources()).toContain("app/layout.tsx");
  expect(sources()).toContain("next.config.mjs");
});

it("knows an import in each of its forms", () => {
  for (const line of ['import { a } from "next/link"', 'import "next"', "await import('next')", 'export * from "next/server"', 'require("next")']) {
    expect(imports(line, "next"), line).toBe(true);
  }
  expect(imports('import a from "nextish"', "next")).toBe(false);
});

it("imports the sign-in library in one file only", () => {
  expect(importers("better-auth").filter((path) => path !== "shared/sign-in.ts")).toEqual([]);
});

it("keeps Next.js out of the session program", () => {
  expect(importers("next").filter((path) => path.startsWith("session/"))).toEqual([]);
});

/** The parts of a text that name a file by its way from this one: "../x" and "./x", in an import or in `new URL`. */
const ways = (text: string) => [...text.matchAll(/["'`](\.\.?\/[^"'`]*)["'`]/g)].map(([, way]) => way!);

it("takes the library only as the package @leafpeek/web, and no other file of the repository", () => {
  const outside = sources().flatMap((path) => ways(readFileSync(join(APP, path), "utf8"))
    .filter((way) => relative(APP, resolve(APP, dirname(path), way)).startsWith("..")).map((way) => `${path}: ${way}`));
  expect(outside).toEqual([]);
  expect(relative(APP, resolve(APP, "app", "../../web/library/src/index.ts")).startsWith("..")).toBe(true);
  expect(ways('import { a } from "../../web/library/src/index.ts"')).toEqual(["../../web/library/src/index.ts"]);
});
