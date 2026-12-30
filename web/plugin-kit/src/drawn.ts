// What a plugin gives the kit to draw: LeafPeek's own elements, with a function on each that can be used.
import type { AtTheTop, ButtonPiece, ChipsPart, InputPart, Part, Shape, TablePart, TableRow, ValueButton } from "./elements.js";
import type { Told, Unread } from "./messages.js";

/** In these lists an entry can be left out, as at the top. */
type WithGaps = "pieces" | "parts" | "detail";

type Fields<T> = { [Name in keyof T]: Name extends WithGaps ? (NonNullable<T[Name]> extends readonly (infer One)[] ? ListOf<WithActions<One>> : never) : WithActions<T[Name]> };

/** Its id is its text, unless you give it another. No two things in one drawing may have the same id. */
type Button<T> = (Omit<T, "id"> & { id?: string; action: () => void }) | (T & { action?: never });

/** An element of LeafPeek's, in which each thing that can be used may have a function that is then called. */
export type WithActions<T> = T extends string | number | boolean | null | undefined ? T
  : T extends readonly unknown[] ? Fields<T>
  : T extends ChipsPart ? Fields<T> & {
    /** Gets the id of the choice. */
    action?: (id: string) => void;
  }
  : T extends InputPart ? Fields<T> & {
    /** Gets what was typed. */
    action?: (text: string) => void;
  }
  : T extends TablePart ? Fields<T> & {
    /** Gets the row, from 0, from which the player wants to see the table. */
    page?: (offset: number) => void;
  }
  : T extends TableRow ? Fields<T> & {
    /** For a click on the row, which then needs an `id`. */
    action?: () => void;
  }
  : T extends ButtonPiece ? Button<T>
  : T extends ValueButton ? ("count" extends keyof T ? T : Button<T>)
  : Fields<T>;

/** A part of a panel, such as a row, a stat or a table. */
export type DrawnPart = WithActions<Part>;

/** What a part says that LeafPeek could not read: entries of `state.unread`, or a reader, a part and a code. LeafPeek then does not say it too. */
export interface Explains {
  explains?: readonly (Unread | Told)[];
}

/** Something on the game itself: an outline, a label or a line. */
export type DrawnShape = WithActions<Shape>;

/** What `draw` gives: parts of the plugin's panel and shapes on the game, in any order. */
export type Drawn = (DrawnPart & AtTheTop & Explains) | (DrawnShape & AtTheTop);

/** An entry that is no object but false, null, 0 or empty is left out, so that `shop && { … }` can stand in a list. It is so at the top, in `pieces`, in `parts` and in a table row's `detail`. */
export type ListOf<T> = readonly (T | null | undefined | false | 0 | "")[];

/** Each has its limit in `leafpeek.limits`. Those of everything that a plugin draws count together. */
export interface Room {
  /** At most `limits.shapes`. */
  shapes: number;
  /** Parts and what stands in them: rows, cells, pieces and so on. At most `limits.entries`. */
  entries: number;
  /** Points of charts. At most `limits.points`. */
  points: number;
  /** Of all texts and ids. At most `limits.letters`. */
  letters: number;
  /** What can be clicked, typed in or paged. At most `limits.ids`. */
  ids: number;
  /** In rows. At most `limits.buttons`. */
  buttons: number;
}
