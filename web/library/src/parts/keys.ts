"use client";
// Which part of a new view is which part of the last one. React keeps an element, and all that it holds (typed text, cursor and
// focus, open rows, a sort, a folded section, a pressed button), as long as its key stays. So a part gets its key when it first
// comes, and keeps it while it is found again, wherever other parts come or go around it.
import { useState } from "react";
import type { ReadPart } from "../read/types.js";

/** The parts of one list as they were last drawn, each with its key and its name. */
export interface KeyedParts {
  parts: readonly ReadPart[];
  keys: string[];
  names: (string | null)[];
  /** How many keys were given so far: the number of the next new one. */
  given: number;
}

const ownId = (part: ReadPart): string | null => ("id" in part && typeof part.id === "string" ? part.id : null);

/** What a part is known by: its id; without one, the ids of its buttons or choices, or its title. Null where it has none of them. */
function nameOf(part: ReadPart): string | null {
  const id = ownId(part);
  if (id !== null) return JSON.stringify([part.type, "id", id]);
  let known: string[] = [];
  if (part.type === "row") known = part.pieces.flatMap((piece) => ("button" in piece ? [piece.id] : []));
  else if (part.type === "chips") known = part.choices.map((choice) => choice.id);
  else if ("title" in part && part.title !== null) known = [part.title];
  return known.length === 0 ? null : JSON.stringify([part.type, "known by", ...known]);
}

/**
 * The keys of a new view's parts, given the last view's. A part has the key of the last view's part
 * 1. with the same name (the first with the first, where several have one name);
 * 2. for the parts without an id that are left, of the same type: in their order while there are as many as before, otherwise
 *    first the one at the same place in the list, then the next one left. So a section whose title changes stays the same one.
 * A part with an id is never taken for one with another id: its text would go to another field.
 */
export function keyParts(before: KeyedParts | null, parts: readonly ReadPart[]): KeyedParts {
  const old = before ?? { parts: [], keys: [], names: [], given: 0 };
  const names = parts.map(nameOf);
  const keys: (string | undefined)[] = parts.map(() => undefined);
  const free = new Set(old.keys.keys());
  const take = (place: number, from: number | undefined) => {
    if (from !== undefined && free.delete(from)) keys[place] = old.keys[from];
  };
  const named = new Map<string, number[]>();
  old.names.forEach((name, from) => {
    if (name !== null) named.set(name, [...(named.get(name) ?? []), from]);
  });
  names.forEach((name, place) => {
    if (name !== null) take(place, named.get(name)?.shift());
  });
  for (const type of new Set(parts.map((part) => part.type))) {
    const fits = (part: ReadPart) => part.type === type && ownId(part) === null;
    const wanting = () => [...parts.keys()].filter((place) => keys[place] === undefined && fits(parts[place]));
    const left = () => [...free].filter((from) => fits(old.parts[from]));
    const same = new Set(left());
    if (wanting().length !== same.size) {
      for (const place of wanting()) if (same.has(place)) take(place, place);
    }
    const rest = left();
    wanting().forEach((place, at) => take(place, rest[at]));
  }
  let { given } = old;
  return { parts, names, keys: keys.map((key) => key ?? String(given++)), given };
}

/** What `step` makes of the parts and of what it made of the last view's. Kept while drawing, as React has it for what an
 * earlier view said, so that a drawing that React throws away changes nothing. */
export function useKept<T extends { parts: readonly ReadPart[] }>(parts: readonly ReadPart[], step: (before: T | null, parts: readonly ReadPart[]) => T): T {
  const [kept, setKept] = useState(() => step(null, parts));
  if (kept.parts === parts) return kept;
  const next = step(kept, parts);
  setKept(next);
  return next;
}
