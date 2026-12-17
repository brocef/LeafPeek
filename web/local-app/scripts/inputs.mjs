// What the local app's build is made from, by web/local-app/built-from-rules.json: the one listing both the Vite check
// (vite.config.ts) and the record (record-build.mjs) use, so both see the same inputs. tests/test_built_app.py does the same in
// Python, with no Node.
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { extname, isAbsolute, join, posix, relative, sep } from "node:path";
import { fileURLToPath } from "node:url";

/** The repository's root, three folders up from this file. */
export const ROOT = fileURLToPath(new URL("../../../", import.meta.url));
export const RULES = "web/local-app/built-from-rules.json";
export const APP = "leafpeek/host/web/app";
export const RECORD = "built-from.json";

export function readRules(root = ROOT) {
  return JSON.parse(readFileSync(join(root, RULES), "utf-8"));
}

/** A file's SHA-256, in hex. A text file's (by the rules' text extensions) is taken with \r\n made \n, so a checkout whose Git
 * writes Windows line endings gives the same hash. */
export function hashOf(path, rules) {
  let bytes = readFileSync(path);
  if (rules.text_extensions.includes(extname(path).toLowerCase())) {
    bytes = Buffer.from(bytes.toString("latin1").replaceAll("\r\n", "\n"), "latin1");
  }
  return createHash("sha256").update(bytes).digest("hex");
}

function leftOut(path, rules) {
  const parts = path.split("/");
  return rules.left_out_folders.some((folder) => path === folder || path.startsWith(`${folder}/`))
    || parts.slice(0, -1).some((part) => rules.left_out_folder_names.includes(part))
    || rules.left_out_file_names.includes(parts.at(-1));
}

/** The inputs: files Git tracks under the rules' folders and files, less what they leave out, sorted. Stops, naming the file,
 * at one whose extension is in neither of the rules' lists. */
export function inputs(root = ROOT, rules = readRules(root)) {
  const listed = execFileSync("git", ["-C", root, "ls-files", "-z", "--", ...rules.input_folders, ...rules.input_files])
    .toString("utf-8").split("\0").filter(Boolean);
  const found = [...new Set(listed)].filter((path) => !leftOut(path, rules) && existsSync(join(root, path))).sort();
  for (const path of found) {
    const kind = posix.extname(path).toLowerCase();
    if (!rules.text_extensions.includes(kind) && !rules.binary_extensions.includes(kind)) {
      throw new Error(`${path} is an input of a kind the build does not know (${kind || "no extension"}): add its extension to ${RULES}`);
    }
  }
  return found;
}

/** The files the build wrote, from the app's folder, all but the record itself, sorted. */
export function outputs(root = ROOT) {
  const folder = join(root, APP);
  if (!existsSync(folder)) return [];
  return readdirSync(folder, { recursive: true, withFileTypes: true })
    .filter((entry) => entry.isFile())
    .map((entry) => relative(folder, join(entry.parentPath, entry.name)).split(sep).join("/"))
    .filter((path) => path !== RECORD)
    .sort();
}

/** The repository's files among the modules a build bundled that are not recorded inputs, sorted. Virtual modules (starting
 * with \0, or not a path), files outside the repository, files under node_modules (covered by package-lock.json) and the
 * library's compiled dist/ (covered by web/library's inputs, from which the build has just made it) are left out. */
export function notRecorded(moduleIds, recorded, root = ROOT) {
  const known = new Set(recorded);
  const found = new Set();
  for (const raw of moduleIds) {
    if (raw.startsWith("\0")) continue;
    const id = raw.split("?")[0];
    if (!isAbsolute(id)) continue;
    const path = relative(root, id).split(sep).join("/");
    if (path === ".." || path.startsWith("../") || isAbsolute(path)) continue;
    if (path.split("/").includes("node_modules")) continue;
    if (path === "web/library/dist" || path.startsWith("web/library/dist/")) continue;
    if (!known.has(path)) found.add(path);
  }
  return [...found].sort();
}
