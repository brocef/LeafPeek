// Names of players. The rules are those of `same_name` in rust/plugin/src/lib.rs and of `said_of` in rust/reader/src/name_box.rs.
import { aList, aText, kindOf } from "../words.js";
import { ANSWERS } from "../fields.js";
import { LETTERS } from "./letters.js";

/** How many columns the line of the seller's name has in a shop's window. */
const LINE = 85;

/**
 * Whether two names are the same, such as a shop's `seller` and the player's `character_name_folded`. The status bar draws a capital I and a small l alike, so they count as one
 * letter. null when a name is missing.
 */
export function sameName(one: string | null | undefined, other: string | null | undefined): boolean | null {
  for (const name of [one, other]) if (name !== null && name !== undefined) aText(name, "each name that sameName takes");
  return one && other ? one.replaceAll("I", "l") === other.replaceAll("I", "l") : null;
}

/** What letters that were read say of a name. The numbers are places of its letters, from 0. */
export interface NameSaid {
  /** The letters of the name that were seen where they have to stand. */
  agree: number[];
  /** Those in whose place another letter was seen. A letter beside the name speaks against the place after its last. */
  against: number[];
}

/** A letter's width with the space around it, the column in which its ink begins, and how many columns the ink has. */
type Measures = Readonly<Record<string, readonly [advance: number, before: number, ink: number]>>;

/** The letters of the name as the game draws it on the line, in the middle. null for a name with a letter that no name has. */
function drawn(name: string, letters: Measures): { letter: string; begin: number; end: number }[] | null {
  const its = [...name.replaceAll("I", "l")];
  if (!its.every((letter) => Object.hasOwn(letters, letter))) return null;
  let pen = Math.floor((LINE - its.reduce((all, letter) => all + letters[letter][0], 0)) / 2);
  return its.map((letter) => {
    const [advance, before, ink] = letters[letter];
    const begin = pen + before;
    pen += advance;
    return { letter, begin, end: begin + ink };
  });
}

/**
 * Compares the name of a seller with the letters that could be read where something covers a part of it, `seller_letters` of a `player_shop`. One letter against a name means that it
 * is another seller, or that the shop has just changed. Letters that agree prove little: many names have an e in the same place.
 */
export function compareLetters(name: string, seen: readonly (readonly [letter: string, column: number])[]): NameSaid {
  aText(name, "the name, which compareLetters takes first,");
  for (const one of aList(seen, "the letters, which compareLetters takes second, such as player_shop's seller_letters,")) {
    if (!Array.isArray(one) || typeof one[0] !== "string" || typeof one[1] !== "number") throw new TypeError(`compareLetters: one of the letters is no pair of a letter and its column, but ${kindOf(one)}`);
  }
  // Nobody says from which kind of computer the letters are, so the kind that fits better counts
  const found = LETTERS.flatMap((letters: Measures): NameSaid[] => {
    const its = drawn(name, letters);
    if (!its) return [];
    const said: NameSaid = { agree: [], against: [] };
    for (const [text, begin] of seen) {
      const [letter = ""] = text.replaceAll("I", "l");
      if (!Object.hasOwn(letters, letter)) continue;
      const end = begin + letters[letter][2];
      const place = its.findIndex((one) => one.letter === letter && one.begin === begin);
      if (place >= 0) {
        said.agree.push(place);
        continue;
      }
      const under = its.flatMap((one, at) => (one.begin < end && begin < one.end ? [at] : []));
      said.against.push(...(under.length > 0 ? under : [its.length]));
    }
    return [said];
  });
  const [first = { agree: [], against: [] }, second] = found;
  const better = second && (second.against.length - first.against.length || first.agree.length - second.agree.length) < 0;
  return ANSWERS.said.alone(better ? second : first);
}
