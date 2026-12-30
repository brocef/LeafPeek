// What the app keeps in a browser is what the Privacy Policy says (app/privacy/official.tsx).
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { expect, it } from "vitest";

const APP = fileURLToPath(new URL("../../", import.meta.url));
const LOOK = "Look at /privacy first (app/privacy/official.tsx): does it still say all that is kept? Then change the list here.";
const KEEPS = /\b(localStorage|sessionStorage|indexedDB|cookieStore|caches|openDatabase|storageBuckets)\b|\bdocument\s*\.\s*cookie\b|\bnavigator\s*\.\s*storage\b/;

/** What of the app and of the library as it is built reaches a browser, or could. */
const files = ["app", "shared", "node_modules/@leafpeek/web/dist"].flatMap((folder) => readdirSync(join(APP, folder), { recursive: true, encoding: "utf8" })
  .filter((name) => /\.[mc]?[jt]sx?$/.test(name) && !name.endsWith(".d.ts")).map((name) => `${folder}/${name.replaceAll("\\", "/")}`));
/** Without its comments, which may speak of such a thing. */
const code = (path: string) => readFileSync(join(APP, path), "utf8").replace(/\/\*[\s\S]*?\*\//g, "").replace(/(^|\s)\/\/.*/g, "");

it("finds each way to keep something in a browser", () => {
  for (const line of ["localStorage.setItem(a, b)", "window.sessionStorage", "indexedDB.open(name)", "document.cookie = a", "await cookieStore.set(a)", 'caches.open("a")', "navigator.storage.getDirectory()", "navigator.storageBuckets.open(name)"]) {
    expect(KEEPS.test(line), line).toBe(true);
  }
  for (const folder of ["app/", "shared/", "node_modules/"]) expect(files.some((path) => path.startsWith(folder)), folder).toBe(true);
});

it("only the reader's store, the mark beside it, the overlay's key and how pictures are to be taken keep anything in the browser: the sign-in's cookies are the server's, and no script can read them", () => {
  // keeps-apart.js only tries whether a plugin's frame could keep anything: an empty storage with a made-up name, which goes again at once. Nothing of the player is in it, so /privacy need not speak of it
  const tries = "node_modules/@leafpeek/web/dist/reader/plugins/keeps-apart.js";
  expect(files.filter((path) => path !== tries && KEEPS.test(code(path))), LOOK).toEqual(["app/(player)/mark-of-data.ts", "app/(player)/overlay-key.ts", "app/(player)/picture-wishes.ts", "node_modules/@leafpeek/web/dist/reader/store.js"]);
  expect(code(tries)).toMatch(/caches\.delete\(name\)/);
  expect(code(tries)).toMatch(/indexedDB\.deleteDatabase\(name\)/);
});

it("only the sign-in sets cookies", () => {
  const sets = /set-cookie|\bcookies\s*\(|serializeCookie|\.cookies\s*\.\s*set\b/i;
  expect(["proxy.ts", ...files].filter((path) => !path.startsWith("node_modules/") && sets.test(code(path))).sort(), LOOK).toEqual(["app/delete-account/route.ts", "app/send.ts", "proxy.ts", "shared/sign-in.ts"]);
});
