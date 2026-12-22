// The names of a chart's lines, which stand in a column to the right of the plot: which lines share one name, what it says, and
// how high each name stands. A name is beside its line, or moved up or down just as far as it must be to keep clear of the
// others, so no two names overlap and none covers a point.
import type { ReadChart } from "../read/types.js";

type Reference = ReadChart["references"][number];

/** The height kept for one name, in pixels: the look's small type, 13 at a line of 1.45, rounded up (a test holds the two together). */
export const NAME_HEIGHT = 19;

/** The lines grouped by their value, the highest first; lines of one value keep the order they were given in. */
export function byValue(references: Reference[]): Reference[][] {
  const groups = new Map<number, Reference[]>();
  for (const r of references) groups.set(r.value, [...(groups.get(r.value) ?? []), r]);
  return [...groups.entries()].sort(([a], [b]) => b - a).map(([, group]) => group);
}

export interface NamePiece {
  text: string;
  tone: Reference["tone"];
}

/** The last word every name ends in, with the space before it, when it holds a digit ("Highest 45.82" and "Lowest 45.82" give
 * " 45.82") and leaves something of each name; or else "". */
function sharedFigure(names: string[]): string {
  const figure = /\s\S*\d\S*$/.exec(names[0])?.[0] ?? "";
  return figure !== "" && names.every((name) => name.endsWith(figure) && name.trim() !== figure.trim()) ? figure : "";
}

/** What the one name of a group says: "Highest and Lowest 45.82". Each line's own name keeps its tone; the words between them,
 * and a figure they share, have that tone where all are of one, and are neutral where they differ. */
export function piecesOf(group: Reference[]): NamePiece[] {
  const own = group.filter((r, place) => r.name !== "" && group.findIndex((o) => o.name === r.name) === place);
  if (own.length === 0) return [];
  const figure = own.length > 1 ? sharedFigure(own.map((r) => r.name)) : "";
  const shared = own.every((r) => r.tone === own[0].tone) ? own[0].tone : "neutral";
  const pieces: NamePiece[] = own.flatMap((r, place) => [
    ...(place === 0 ? [] : [{ text: place === own.length - 1 ? " and " : ", ", tone: shared }]),
    { text: r.name.slice(0, r.name.length - figure.length), tone: r.tone },
  ]);
  if (figure !== "") pieces.push({ text: figure, tone: shared });
  return own.every((r) => r.tone === shared) ? [{ text: pieces.map((p) => p.text).join(""), tone: shared }] : pieces;
}

/** The middles of the names, for lines at `heights` (from the top down) in a chart of `height`, which must hold them all: each as near
 * to its line as the others allow. Names that would overlap stand one under another, round the middle of their lines. */
export function placeNames(heights: number[], height: number): number[] {
  // Without the room the names above it take, each name has a place that must not be above the place before it. Neighbours that
  // break this share the mean of their places.
  const runs: { sum: number; count: number }[] = [];
  heights.forEach((line, place) => {
    let run = { sum: line - place * NAME_HEIGHT, count: 1 };
    for (let last = runs.at(-1); last && last.sum / last.count > run.sum / run.count; last = runs.at(-1)) {
      run = { sum: run.sum + last.sum, count: run.count + last.count };
      runs.pop();
    }
    runs.push(run);
  });
  const top = NAME_HEIGHT / 2;
  const bottom = height - NAME_HEIGHT / 2 - (heights.length - 1) * NAME_HEIGHT;
  return runs.flatMap((run) => Array<number>(run.count).fill(Math.max(top, Math.min(bottom, run.sum / run.count))))
    .map((place, index) => place + index * NAME_HEIGHT);
}
