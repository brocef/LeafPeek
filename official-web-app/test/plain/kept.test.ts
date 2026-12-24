// What the app keeps in a browser and in its own tables is what the privacy notice says (app/privacy/Notice.tsx).
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { expect, it } from "vitest";

const APP = fileURLToPath(new URL("../../", import.meta.url));
const LOOK = "Look at /privacy first (app/privacy/Notice.tsx): does it still say all that is kept? Then change the list here.";
const KEEPS = /\b(localStorage|sessionStorage|indexedDB|cookieStore|caches|openDatabase)\b|\bdocument\s*\.\s*cookie\b|\bnavigator\s*\.\s*storage\b/;

/** What of the app and of the library as it is built reaches a browser, or could. */
const files = ["app", "shared", "node_modules/@leafpeek/web/dist"].flatMap((folder) => readdirSync(join(APP, folder), { recursive: true, encoding: "utf8" })
  .filter((name) => /\.[mc]?[jt]sx?$/.test(name) && !name.endsWith(".d.ts")).map((name) => `${folder}/${name.replaceAll("\\", "/")}`));
/** Without its comments, which may speak of such a thing. */
const code = (path: string) => readFileSync(join(APP, path), "utf8").replace(/\/\*[\s\S]*?\*\//g, "").replace(/(^|\s)\/\/.*/g, "");

it("finds each way to keep something in a browser", () => {
  for (const line of ["localStorage.setItem(a, b)", "window.sessionStorage", "indexedDB.open(name)", "document.cookie = a", "await cookieStore.set(a)", 'caches.open("a")', "navigator.storage.getDirectory()"]) {
    expect(KEEPS.test(line), line).toBe(true);
  }
  for (const folder of ["app/", "shared/", "node_modules/"]) expect(files.some((path) => path.startsWith(folder)), folder).toBe(true);
});

it("no script keeps anything in the browser: the sign-in's cookies are the server's, and no script can read them", () => {
  expect(files.filter((path) => KEEPS.test(code(path))), LOOK).toEqual([]);
});

it("no table of ours holds anything of a player", () => {
  const folder = join(APP, "database/migrations");
  const all = readdirSync(folder).sort().map((name) => readFileSync(join(folder, name), "utf8")).join("\n").replace(/--.*/g, "").toLowerCase();
  const names = (pattern: RegExp) => [...all.matchAll(pattern)].flatMap(([, found]) => found!.split(",").map((name) => name.trim().replace(/^public\./, "")));
  const gone = new Set(names(/drop\s+table\s+(?:if\s+exists\s+)?([^;]+?)(?:\s+cascade)?\s*;/g));
  expect(names(/create\s+(?:unlogged\s+)?table\s+(?:if\s+not\s+exists\s+)?([\w.]+)/g).filter((name) => !gone.has(name)), LOOK).toEqual(["migrations"]);
});
