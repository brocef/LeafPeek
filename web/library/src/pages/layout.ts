// How a plugin's top-level parts are placed on the page's 12-column grid (the parent spec's "Laying out a plugin's parts"):
// each notice alone as a banner; each run of stats as tiles, 3 columns each; each section alone as a card, 12 columns when it
// holds a table or a chart at any depth, otherwise 6; each run of the other parts as one untitled card of 12 columns.
import { keyParts, type KeyedParts } from "../parts/keys.js";
import type { ReadPart } from "../read/types.js";

export type GroupKind = "banner" | "tiles" | "section" | "card";

export interface Group {
  kind: GroupKind;
  /** Columns: of each tile for tiles, of the whole group otherwise. */
  width: 3 | 6 | 12;
  /** The place of its first part among the top-level parts, where its parts' keys begin. */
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

export function groups(parts: readonly ReadPart[]): Group[] {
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

/** A plugin's top-level parts with their keys, in their groups, each group with a key of its own. */
export interface Placed extends KeyedParts {
  groups: Group[];
  groupKeys: string[];
  /** The key of the untitled card that each part stood in, by the part's key. */
  cards: ReadonlyMap<string, string>;
  /** How many cards were given a key so far. */
  cardsGiven: number;
}

/** What a player loses most with, when two cards become one and only one of them can stay: typed text, then a sort or open rows. */
const FIRST: ((part: ReadPart) => boolean)[] = [(part) => part.type === "input", (part) => part.type === "table" || part.type === "chart", () => true];

/** Places the parts, and finds each untitled card again by the parts in it: its first part can change while the others stay. The other groups have the key of their part. */
export function place(before: Placed | null, parts: readonly ReadPart[]): Placed {
  const keyed = keyParts(before, parts);
  const found = groups(parts);
  const groupKeys: (string | undefined)[] = found.map(({ kind, start }) => (kind === "card" ? undefined : keyed.keys[start]));
  const taken = new Set<string>();
  for (const matters of FIRST) {
    found.forEach((group, at) => {
      group.parts.forEach((part, inside) => {
        const card = before?.cards.get(keyed.keys[group.start + inside]);
        if (groupKeys[at] !== undefined || card === undefined || taken.has(card) || !matters(part)) return;
        groupKeys[at] = card;
        taken.add(card);
      });
    });
  }
  let cardsGiven = before?.cardsGiven ?? 0;
  const all = groupKeys.map((key) => key ?? `card ${cardsGiven++}`);
  const cards = new Map(found.flatMap((group, at) => (group.kind === "card" ? group.parts.map((_, inside) => [keyed.keys[group.start + inside], all[at]] as const) : [])));
  return { ...keyed, groups: found, groupKeys: all, cards, cardsGiven };
}
