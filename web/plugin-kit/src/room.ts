// How much of the limits of a drawing something takes. LeafPeek counts the same (rust/types/src/ui/check.rs); limits.ts says what counts.
import { collected, type Collected } from "./actions.js";
import type { Drawn, ListOf, Room } from "./drawn.js";
import { own } from "./fields.js";
import { COUNTED } from "./limits.js";

// A letter outside of the basic range has two places in a JavaScript text
const letters = (text: unknown): number => (typeof text === "string" ? [...text].length : 0);
const listed = (value: unknown): unknown[] => (Array.isArray(value) ? value : [value]);

function count(room: Room, element: unknown, name: string): void {
  if (typeof element === "string") room.letters += letters(element); // a value can be a text alone
  if (typeof element !== "object" || element === null) return;
  const fields = element as Record<string, unknown>;
  if (name === "piece" && fields.button !== undefined) room.buttons += 1;
  for (const [field, how] of Object.entries(COUNTED[name] ?? {})) {
    const value = fields[field];
    if (value === undefined) continue;
    const [first, of = ""] = how.split(" ");
    if (first === "text" || first === "id") for (const one of listed(value)) room.letters += letters(one);
    if (first === "id") room.ids += 1;
    if (first === "points") room.points += listed(value).length;
    if (first === "value") count(room, value, "value");
    if (first === "one") count(room, value, of);
    if (first === "each" || first === "parts") {
      for (const one of listed(value)) {
        room.entries += 1;
        count(room, one, first === "parts" ? String((one as { type?: unknown } | null)?.type) : of);
      }
    }
  }
}

/** Of what was collected already. */
export function roomOf({ shapes, parts, explains }: Pick<Collected, "shapes" | "parts" | "explains">): Room {
  const room: Room = { shapes: shapes.length, entries: parts.length, points: 0, letters: 0, ids: 0, buttons: 0 };
  for (const shape of shapes) count(room, shape, shape.shape);
  for (const part of parts) {
    // Before there were parts, a row had no type. Such a one is counted in another way
    if (part.type === undefined) throw new TypeError("room does not count a row without a type");
    count(room, part, part.type);
  }
  for (const { when } of [...shapes, ...parts] as { when?: object }[]) for (const group of Object.keys(when ?? {})) room.letters += letters(group);
  room.entries += explains.filter(({ of }) => of.length === 0).length; // one that tells nothing counts too, as in LeafPeek itself
  for (const [...words] of explains.flatMap(({ of }) => of)) {
    room.entries += 1;
    for (const word of words) {
      for (const one of typeof word === "object" ? Object.entries(word) : [[word]]) {
        room.entries += one.length - 1; // a fact is one more
        for (const text of one) room.letters += letters(text);
      }
    }
  }
  return room;
}

export function room(drawn: ListOf<Drawn>): Room {
  return own("what room gives", roomOf(collected(drawn, "room")));
}
