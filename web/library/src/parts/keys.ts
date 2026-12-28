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
  /** The ids of the fields inside each part, as `fieldsIn` gives them. */
  fields: (readonly string[])[];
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

/** The ids of the text fields inside a section, or under a table's rows, at any depth. */
function fieldsIn(part: ReadPart): string[] {
  const inside = part.type === "section" ? part.parts : part.type === "table" ? part.rows.flatMap((row) => row.detail) : [];
  return inside.flatMap((one) => (one.type === "input" ? [one.id] : fieldsIn(one)));
}

const titleOf = (part: ReadPart): string | null => ("title" in part ? part.title : null);

/** A title without the numbers that stand by themselves, and without signs: "Ann (1)" and "Ann (2)" both give "Ann", but "Ann1" stays,
 * since it can be a player's name. A title without any word stays whole. */
function wordsOf(part: ReadPart): string | null {
  const title = titleOf(part);
  const words = title?.match(/[\p{L}\p{M}\p{N}]+/gu)?.filter((word) => /\p{L}/u.test(word)) ?? [];
  return words.length === 0 ? title : words.join(" ");
}

/**
 * The keys of a new view's parts, given the last view's. A part has the key of the last view's part
 * 1. with the same field ids inside, for sections, and for tables without an id: first one with the same title and all the same
 *    fields, then one with the same title and a field in common, then one whose title has the same words and a field in common;
 * 2. with the same name (the first with the first, where several have one name);
 * 3. for the parts without an id that are left, of the same type: in their order while there are as many as before, otherwise
 *    first the one at the same place in the list, then the next one left. So a section whose title changes stays the same one,
 *    unless a field id is in both: then the other title may mean another thing, and what was typed must not go to it.
 * A part with an id is never taken for one with another id: its text would go to another field.
 * What no rule here can know: whether one field id under one title, or under titles that differ in a number alone, means one
 * thing. A plugin says so by an id that names what the field is for (docs/plugins.md).
 */
export function keyParts(before: KeyedParts | null, parts: readonly ReadPart[]): KeyedParts {
  const old = before ?? { parts: [], keys: [], names: [], fields: [], given: 0 };
  const names = parts.map(nameOf);
  const fields = parts.map(fieldsIn);
  const keys: (string | undefined)[] = parts.map(() => undefined);
  const free = new Set(old.keys.keys());
  const take = (place: number, from: number | undefined) => {
    if (from !== undefined && free.delete(from)) keys[place] = old.keys[from];
  };
  const shareField = (place: number, from: number) => fields[place].some((id) => old.fields[from].includes(id));
  const sameTitle = (place: number, from: number) => titleOf(parts[place]) === titleOf(old.parts[from]);
  const sameFields = (place: number, from: number) => JSON.stringify(fields[place]) === JSON.stringify(old.fields[from]);
  const sameWords = (place: number, from: number) => wordsOf(parts[place]) === wordsOf(old.parts[from]);
  const holding = [...parts.keys()].filter((place) => fields[place].length > 0 && ownId(parts[place]) === null);
  for (const fits of [(place: number, from: number) => sameTitle(place, from) && sameFields(place, from), sameTitle, sameWords]) {
    for (const place of holding) {
      if (keys[place] !== undefined) continue;
      take(place, [...free].find((from) => old.parts[from].type === parts[place].type && ownId(old.parts[from]) === null
        && shareField(place, from) && fits(place, from)));
    }
  }
  const named = new Map<string, number[]>();
  old.names.forEach((name, from) => {
    if (name !== null && free.has(from)) named.set(name, [...(named.get(name) ?? []), from]);
  });
  names.forEach((name, place) => {
    if (name !== null && keys[place] === undefined) take(place, named.get(name)?.shift());
  });
  for (const type of new Set(parts.map((part) => part.type))) {
    const fits = (part: ReadPart) => part.type === type && ownId(part) === null;
    const wanting = () => [...parts.keys()].filter((place) => keys[place] === undefined && fits(parts[place]));
    const left = () => [...free].filter((from) => fits(old.parts[from]));
    const takeByOrder = (place: number, from: number | undefined) => {
      if (from !== undefined && !shareField(place, from)) take(place, from);
    };
    const same = new Set(left());
    if (wanting().length !== same.size) {
      for (const place of wanting()) if (same.has(place)) takeByOrder(place, place);
    }
    const rest = left();
    wanting().forEach((place, at) => takeByOrder(place, rest[at]));
  }
  let { given } = old;
  return { parts, names, fields, keys: keys.map((key) => key ?? String(given++)), given };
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
