// How a plugin's top-level parts are placed on the page's 12-column grid (the parent spec's "Laying out a plugin's parts"):
// each notice alone as a banner; each run of stats as tiles, 3 columns each; each section alone as a card, 12 columns when it
// holds a table or a chart at any depth, otherwise 6; each run of the other parts as one untitled card of 12 columns.
import type { ReadPart } from "../read/types.js";

export type GroupKind = "banner" | "tiles" | "section" | "card";

export interface Group {
  kind: GroupKind;
  /** Columns: of each tile for tiles, of the whole group otherwise. */
  width: 3 | 6 | 12;
  /** The place of its first part among the top-level parts, so each part keeps its key across views. */
  start: number;
  parts: ReadPart[];
}

function holdsWide(part: ReadPart): boolean {
  if (part.type === "table" || part.type === "chart") return true;
  return part.type === "section" && part.parts.some(holdsWide);
}

function kindOf(part: ReadPart): GroupKind {
  if (part.type === "notice") return "banner";
  if (part.type === "stat") return "tiles";
  return part.type === "section" ? "section" : "card";
}

export function groups(parts: ReadPart[]): Group[] {
  const found: Group[] = [];
  parts.forEach((part, place) => {
    const kind = kindOf(part);
    const last = found.at(-1);
    if (last && last.kind === kind && (kind === "tiles" || kind === "card")) {
      last.parts.push(part);
      return;
    }
    const width = kind === "tiles" ? 3 : kind === "section" && !holdsWide(part) ? 6 : 12;
    found.push({ kind, width, start: place, parts: [part] });
  });
  return found;
}
