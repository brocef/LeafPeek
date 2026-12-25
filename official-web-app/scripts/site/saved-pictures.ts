// The pictures of reported problems that the operator has saved to look at them: files of this computer, which go when the picture does.
import { existsSync, lstatSync, mkdirSync, readdirSync, realpathSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { PICTURES } from "../../shared/feedback.ts";
import { StartProblem } from "../../shared/start.ts";

/** Among this computer's temporary files, never in a repository. */
export const FOLDER = join(tmpdir(), "leafpeek-reported-pictures");

const DAY = 24 * 60 * 60 * 1000; // milliseconds
const day = (time: number) => new Date(time).toISOString().slice(0, 10);

/** The last day on which a picture that came then is kept. */
export const lastDay = (came: Date): string => day(came.getTime() + PICTURES.days * DAY);

/** Git ignores this ending, should such a file ever get into a repository all the same. Files with other names are none of ours, and are left alone. */
const NAME = /^problem-([0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})-until-(\d{4}-\d\d-\d\d)\.untracked\.png$/;

const saved = (folder: string) => (existsSync(folder) ? readdirSync(folder) : []).flatMap((name) => {
  const [, report, until] = NAME.exec(name) ?? [];
  return report && until ? [{ path: join(folder, name), report, until }] : [];
});

/** The reports of which a picture lies here. */
export const reportsSaved = (folder: string): string[] => [...new Set(saved(folder).map(({ report }) => report))];

/** Deletes the files whose last day is over. */
export function dropPastTheirDay(folder: string, now = Date.now()): void {
  for (const { path, until } of saved(folder)) if (until < day(now)) rmSync(path, { force: true });
}

/** Deletes the files of every report but these. */
export function dropAllBut(folder: string, reports: string[]): void {
  for (const { path, report } of saved(folder)) if (!reports.includes(report)) rmSync(path, { force: true });
}

/** The folder, for its owner's eyes alone. Another user of this computer could have made it first where the temporary files are everybody's. */
function ownFolder(folder: string): string {
  mkdirSync(folder, { recursive: true, mode: 0o700 });
  const { uid, mode } = lstatSync(folder), windows = process.platform === "win32"; // there the folder of temporary files is the user's own
  if (!lstatSync(folder).isDirectory() || (!windows && (uid !== process.getuid!() || (mode & 0o077) !== 0))) throw new StartProblem(`Others could look into ${folder}. Nothing was saved. Delete it, and try again.`);
  const real = realpathSync(folder);
  for (let above = real; ; above = dirname(above)) {
    if (existsSync(join(above, ".git"))) throw new StartProblem(`${folder} lies in a repository. Nothing was saved.`);
    if (dirname(above) === above) return real;
  }
}

/** Saves the picture for its owner's eyes alone, in the place of an earlier file of it.
 * @returns where */
export function saveFile(folder: string, report: string, came: Date, png: Uint8Array): string {
  const path = join(ownFolder(folder), `problem-${report}-until-${lastDay(came)}.untracked.png`);
  rmSync(path, { force: true });
  writeFileSync(path, png, { flag: "wx", mode: 0o600 }); // made anew, so that it has these rights and leads nowhere else
  return path;
}
