// Who may import what, read from the sources themselves (the spec's criterion 2).
import { readdirSync, readFileSync } from "node:fs";
import { dirname, join, relative, resolve, sep } from "node:path";
import { fileURLToPath } from "node:url";
import { expect, it } from "vitest";

const APP = fileURLToPath(new URL("../../", import.meta.url));
const LEFT_OUT = new Set(["node_modules", ".next", "test"]);
/** The reader's own files, in development: made elsewhere. The folder app/reader is ours. */
const READER = join(APP, "reader");
const SOURCE = /\.(ts|tsx|mts|js|mjs)$/;

function sources(folder = APP): string[] {
  return readdirSync(folder, { withFileTypes: true }).flatMap((entry) => {
    const path = join(folder, entry.name);
    if (entry.isDirectory()) return LEFT_OUT.has(entry.name) || path === READER ? [] : sources(path);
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
  expect(sources()).toContain("app/reader/[...path]/route.reader.ts");
  expect(sources().filter((path) => path.startsWith("reader/"))).toEqual([]);
});

it("knows an import in each of its forms", () => {
  for (const line of ['import { a } from "next/link"', 'import "next"', "await import('next')", 'export * from "next/server"', 'require("next")']) {
    expect(imports(line, "next"), line).toBe(true);
  }
  expect(imports('import a from "nextish"', "next")).toBe(false);
});

it("imports the sign-in library in one file only", () => {
  expect(importers("@supabase")).toEqual(["shared/sign-in.ts"]);
});

/** What would make a change of page ask the server, or load a part of the script later, when the server may be away or have another version. */
const ASKS = ["next/link", "next/navigation", "next/dynamic"];
const loadsLater = (text: string) => /\bimport\s*\(/.test(text) || ASKS.some((name) => imports(text, name));

/** The parts of a text that name a file by its way from this one: "../x" and "./x", in an import or in `new URL`. */
const ways = (text: string) => [...text.matchAll(/["'`](\.\.?\/[^"'`]*)["'`]/g)].map(([, way]) => way!);

/** This file and each file of ours that it takes in, by however many steps. */
function withImports(path: string, found = new Set<string>()): Set<string> {
  if (found.has(path)) return found;
  found.add(path);
  for (const way of ways(readFileSync(join(APP, path), "utf8"))) withImports(join(dirname(path), way).split(sep).join("/"), found);
  return found;
}

it("a signed-in player's page asks the server for nothing when another is shown, and loads no part of its script later", () => {
  const page = withImports("app/(player)/Shell.tsx");
  for (const path of ["app/(player)/Profile.tsx", "app/Problem.tsx", "app/Again.tsx"]) expect(page).toContain(path);
  const files = [...new Set([...page, ...sources().filter((path) => path.startsWith("app/(player)/"))])];
  expect(files.filter((path) => loadsLater(readFileSync(join(APP, path), "utf8")))).toEqual([]);
  for (const line of ['import Link from "next/link"', 'import { useRouter } from "next/navigation"', 'import later from "next/dynamic"', 'await import("./Profile.tsx")', "lazy(() => import ('./x'))"]) {
    expect(loadsLater(line), line).toBe(true);
  }
  expect(loadsLater('import { a } from "./important.ts"')).toBe(false);
});

it("takes the library only as the package @leafpeek/web, and no other file of the repository", () => {
  const outside = sources().flatMap((path) => ways(readFileSync(join(APP, path), "utf8"))
    .filter((way) => relative(APP, resolve(APP, dirname(path), way)).startsWith("..")).map((way) => `${path}: ${way}`));
  // It imports nothing from there, but runs the repository's own tools, which make the reader's files and the program that saves.
  expect(outside).toEqual(["scripts/reader.ts: ../../tools/build-reader.mjs", "scripts/results.ts: ../../tools/build-keeper.mjs"]);
  expect(relative(APP, resolve(APP, "app", "../../web/library/src/index.ts")).startsWith("..")).toBe(true);
  expect(ways('import { a } from "../../web/library/src/index.ts"')).toEqual(["../../web/library/src/index.ts"]);
});
