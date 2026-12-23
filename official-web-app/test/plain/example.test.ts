// .env.example, the list of all settings: it names each one that the app reads and no other, and is right about the files they stand in.
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { parseEnv } from "node:util";
import { describe, expect, it } from "vitest";

const APP = fileURLToPath(new URL("../../", import.meta.url));
const text = (path: string) => readFileSync(APP + path, "utf8");

/** The settings that a text of ours reads. In code: `process.env.A`, `environment["A"]`, `const { A } = process.env`, `settings.A`, `read("A"`, and a name
 * of ours that stands alone in quotes, as in a list. In Compose's files `${A…}`, and in Caddy's `{$A}`. Comments do not count. */
function reads(path: string, whole: string): string[] {
  const find = (from: string, ...patterns: RegExp[]) => patterns.flatMap((pattern) => [...from.matchAll(pattern)].map(([, name]) => name!));
  if (/\.ya?ml$/.test(path)) return find(whole.replace(/(^|\s)#.*/g, ""), /\$\{([A-Z]\w*)/g);
  if (path === "Caddyfile") return find(whole.replace(/(^|\s)#.*/g, ""), /\{\$([A-Z]\w*)/g);
  if (!/\.(ts|tsx|mts|js|mjs)$/.test(path)) return [];
  const code = whole.replace(/\/\*[\s\S]*?\*\//g, "").replace(/(^|\s)\/\/.*/g, "");
  const taken = find(code, /\{([^{}]*)\}\s*=\s*(?:process\.env|environment|settings)\b/g).flatMap((names) => find(names, /([A-Z][A-Z0-9_]+)/g));
  return [...taken, ...find(code, /\b(?:process\.env|environment|settings)\??\.([A-Z]\w*)/g, /\b(?:process\.env|environment)(?:\?\.)?\[["'`]([A-Z]\w*)["'`]\]/g,
    /\bread\(\s*["'`]([A-Z]\w*)["'`]/g, /["'`]((?:LEAFPEEK|DISCORD|SUPABASE)_[A-Z0-9_]*[A-Z0-9])["'`]/g)];
}

const files = execFileSync("git", ["-C", APP, "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--deduplicate"], { encoding: "utf8" })
  .split("\0").filter((path) => path && !path.startsWith("test/"));

const [forPeople, forPrograms, ...more] = text(".env.example").split(/^# =+ .* =+$/m).slice(1);

type Entry = { name: string; about: string; value: string; off: boolean };
/** What a part lists: each setting with the lines above it. */
const entries = (part: string): Entry[] => part.split(/\n{2,}/).flatMap((block) => {
  const [, about, off, name, value] = block.trim().match(/^((?:#.*\n)*)(# )?([A-Z][A-Z0-9_]*)=(.*)$/) ?? [];
  return name ? [{ name, about: about!, value: value!, off: off !== undefined }] : [];
});
/** Every name in front of an equals sign, also one that `entries` could not read. */
const named = (part: string) => [...part.matchAll(/^(?:# ?)?([A-Z][A-Z0-9_]*)=/gm)].map(([, name]) => name!);

it("finds a setting in each way that a file can read one", () => {
  for (const line of ["process.env.NEW_ONE", "environment.NEW_ONE ?? 1", 'process.env["NEW_ONE"]', "const { A: b, NEW_ONE } = process.env;", 'read("NEW_ONE", what)', 'read(\n  "NEW_ONE"']) {
    expect(reads("a.ts", line), line).toContain("NEW_ONE");
  }
  expect(reads("a.ts", 'for (const name of ["LEAFPEEK_NEW"])')).toEqual(["LEAFPEEK_NEW"]);
  expect(reads("a.yaml", "a: ${NEW_ONE:-b}${C:+${D:?e}}")).toEqual(["NEW_ONE", "C", "D"]);
  expect(reads("Caddyfile", "{$NEW_ONE} {")).toEqual(["NEW_ONE"]);
  expect(reads("a.ts", "// process.env.OLD\n/* read(\"OLD\") */ `${CONSTANT}`; address(\"https://a\");")).toEqual([]);
});

it("lists every setting that the app reads, once, and none that nothing reads", () => {
  const read = [...new Set(files.flatMap((path) => reads(path, text(path))))].sort();
  expect(read.length).toBeGreaterThan(10);
  expect(more).toEqual([]);
  expect([...named(forPeople!), ...named(forPrograms!)].sort()).toEqual(read);
});

describe("a setting for people", () => {
  const list = entries(forPeople!);

  it("is one of those that the settings files hold, and the list holds all of these", () => {
    expect(list.map(({ name }) => name)).toEqual(named(forPeople!));
    const held = [".env.development", ".env.production", "settings/env.development.local", "settings/env.production.local", "settings/env.site.local"].flatMap((path) => named(text(path)));
    expect(list.map(({ name }) => name).sort()).toEqual([...new Set(held)].sort());
  });

  it.each(list)("$name: the list says who uses it, and names the files where it stands", ({ name, about }) => {
    const stands = { ".env.development": ".env.development", ".env.production": ".env.production",
      ".env.development.local": "settings/env.development.local", ".env.production.local": "settings/env.production.local", ".env.site.local": "settings/env.site.local" };
    const right = Object.entries(stands).filter(([, path]) => named(text(path)).includes(name)).map(([file]) => file);
    const line = (begin: string) => about.match(new RegExp(`^# ${begin}: (.*)$`, "m"))?.[1] ?? "";
    expect(line("Belongs in").match(/\.env[.a-z]*[a-z]/g)?.sort()).toEqual(right.sort());
    const [dev, docker, site] = ["development", "production", "site"].map((word) => right.some((file) => file.includes(word)));
    expect(line("Used by")).toBe([dev && docker ? "both" : dev ? "npm run dev" : docker ? "Docker" : "", site ? "npm run site" : ""].filter(Boolean).join(", "));
    expect(about.split("\n").length, "it says what the setting is for").toBeGreaterThan(3);
  });

  it("holds no secret, and signing in with a name alone is switched off", () => {
    const values = Object.fromEntries(list.filter(({ value, off }) => value && !off).map(({ name, value }) => [name, value]));
    const development = parseEnv(text(".env.development"));
    expect(values).toEqual({ LEAFPEEK_DATABASE: development.LEAFPEEK_DATABASE, SUPABASE_URL: development.SUPABASE_URL, LEAFPEEK_DOMAIN: "localhost", LEAFPEEK_NETWORK: "172.31.250", LEAFPEEK_SITE_CLOSED: "yes" });
    const name = list.find(({ name }) => name === "LEAFPEEK_NAME_SIGN_IN")!;
    expect(name.off).toBe(true);
    expect(name.about).toContain("on your own computer only");
  });
});

it("what programs give each other stands apart, commented out and without a value", () => {
  const list = entries(forPrograms!);
  expect(list.map(({ name }) => name)).toEqual(named(forPrograms!));
  expect(list.filter(({ value, off }) => value !== "" || !off)).toEqual([]);
  expect(forPrograms).toContain("Never set these by hand");
});
