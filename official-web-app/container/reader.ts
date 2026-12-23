// Keeps the reader's files of the two versions that started last in a Docker volume, from which the proxy gives them out: a page that is open
// during an update still finds those of its own version. `docs/design.md`, "The reader's files", says why each step is as it is.
//
// The volume holds a folder for each version, and three files that nobody is given: `.lock`; `.started`, the list of the versions that started
// last, the newest first; and `.new`, a file on its way to its place.
import { copyFileSync, mkdirSync, readdirSync, readFileSync, renameSync, rmdirSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { DatabaseSync } from "node:sqlite";
import { isVersion, versionsIn } from "../shared/reader-files.ts";
import { StartProblem } from "../shared/start.ts";

/** Is called after each change with what was done. The tests stop a start there; else it does nothing. */
export type Step = (what: string) => void;
const nothing: Step = () => undefined;

/** Milliseconds that a start waits for another one. */
const LIMIT = 60_000;

const partOf = (to: string) => join(to, ".new");
const listOf = (to: string) => join(to, ".started");

/** The locks that this process holds. Node closes a file of SQLite, and so frees its lock, as soon as nothing refers to it. */
const held = new Set<DatabaseSync>();

/** Takes the lock of the volume, or waits for it. The system frees it when this process ends in any way. Node has no lock for files of its own, so
 * it is the one that SQLite takes on an empty file.
 * @param limit milliseconds to wait at most */
export function lockVolume(to: string, limit: number): { free: () => void } {
  const file = new DatabaseSync(join(to, ".lock"), { timeout: limit });
  try {
    file.exec("begin exclusive");
  } catch (error) {
    file.close();
    if ((error as { errcode?: number }).errcode !== 5) throw error; // 5 is SQLITE_BUSY
    throw new StartProblem(`Another start of the app still works on the reader's files. This one has waited ${limit / 1000} seconds for it, and ends.`);
  }
  held.add(file);
  return { free: () => { held.delete(file); file.close(); } };
}

function isThere(path: string, content: Buffer): boolean {
  try {
    return readFileSync(path).equals(content);
  } catch (error) {
    if ((error as NodeJS.ErrnoException).code === "ENOENT") return false;
    throw error;
  }
}

/** Makes the image's version whole in the volume. A file that is missing or differs is put into its place in one step, so whoever reads it gets the old
 * one or the new one, and never none. No other version is touched.
 * @param from the image's folder, which holds one version or none */
export function bring(from: string, to: string, step = nothing): void {
  const [version, ...more] = versionsIn(from);
  if (version === undefined) return;
  if (more.length > 0) throw new Error("the image holds more than one version of the reader's files");
  const [source, target] = [join(from, version), join(to, version)];
  if (mkdirSync(target, { recursive: true })) step(`made the folder ${version}`);
  const names = readdirSync(source);
  for (const name of names) {
    const content = readFileSync(join(source, name));
    if (isThere(join(target, name), content)) continue;
    copyFileSync(join(source, name), partOf(to)); // cpSync reports a full disk as another error
    step(`copied ${name}`);
    if (!isThere(partOf(to), content)) throw new Error("a file of the reader was not copied as it is");
    renameSync(partOf(to), join(target, name));
    step(`put ${name} into its place`);
  }
  for (const name of readdirSync(target).filter((name) => !names.includes(name))) {
    rmSync(join(target, name), { recursive: true });
    step(`removed ${name}, which does not belong there`);
  }
}

/** The versions that started last, the newest first; none when the list cannot be read. */
function listed(to: string): string[] {
  try {
    const list = JSON.parse(readFileSync(listOf(to), "utf8"));
    return Array.isArray(list) && list.every((name) => typeof name === "string" && isVersion(name)) ? list : [];
  } catch {
    return [];
  }
}

/** Notes that the image's version has started, and only then removes every version but the two that started last. While it knows of one alone, it
 * removes none. */
export function started(from: string, to: string, step = nothing): void {
  const [version] = versionsIn(from);
  if (version === undefined) return;
  const keep = [version, ...listed(to).filter((name) => name !== version)].slice(0, 2);
  writeFileSync(partOf(to), JSON.stringify(keep), { flush: true });
  step("wrote the list");
  renameSync(partOf(to), listOf(to));
  step("put the list into its place");
  if (keep.length < 2) return;
  for (const old of versionsIn(to).filter((name) => !keep.includes(name))) {
    for (const name of readdirSync(join(to, old))) {
      rmSync(join(to, old, name), { recursive: true });
      step(`removed ${old}/${name}`);
    }
    rmdirSync(join(to, old));
    step(`removed ${old}`);
  }
}

/** The part of a start that changes something, under one lock: brings the image's version, changes the database, and notes that the version has
 * started. When any of it fails, no version that was there before is lost. */
export async function withReader(from: string, to: string, change: () => Promise<void>, { limit = LIMIT, step = nothing } = {}): Promise<void> {
  const lock = lockVolume(to, limit);
  try {
    step("took the lock");
    bring(from, to, step);
    await change();
    started(from, to, step);
  } catch (error) {
    if ((error as NodeJS.ErrnoException).code !== "ENOSPC") throw error;
    rmSync(partOf(to), { force: true }); // it takes up the room that is left
    throw new StartProblem("There is no room on the disk for the reader's files. The app keeps two versions of them, and an update needs room for a third.\n"
      + "Make room on the disk where Docker keeps its data, and start the app again. The files of the version before are as they were.");
  } finally {
    lock.free();
  }
}
