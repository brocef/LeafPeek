// What is drawn from a picture between two looks. Outlines and labels go where the newest picture has them, with what it read. All else stays as the last look had it: the panel's rows but for the recent
// events, what they explain, what the Debugger remembers, and each mark for what does not read. A mark is all that is red or violet.
//
// So a part that reads in every other picture keeps its mark, or stays without one, until the next look, and does not flicker. This holds for whole areas and values (`withTheLooksMarks`) and for each
// place of a list (`placesOf`).
import type { Area, Helpers, Reading, State } from "@leafpeek/plugin-kit";
import { boxes, isLabelled } from "./areas.js";
import { type Group, type Item, type Label, type Outline, isLabel, isOutline } from "./geometry.js";
import { drawn, isCurrent, isItemValue, items } from "./items.js";
import type { Remembered } from "./memory.js";

/** What the last look gave. */
export interface Look {
  state: State;
  /** All that was drawn from it but the boxes around the areas. */
  drawn: Group[];
}

type Shape = Outline | Label;
type Readings = Record<string, Reading<unknown>>;

/** The value whose items are drawn in this group. */
const VALUES = new Map([["inventory", "inventory"], ["shops", "shop"], ["player_shops", "player_shop"], ["descriptions", "descriptions"]]);

/** Seconds that pictures between show a value at most while no look reads it, counted from the look whose value they replaced first. LeafPeek itself has the same for what it shows. */
const LASTS = 1;

const readingsOf = (state: State): Readings => state.values as Readings;
const readingOf = (state: State, name: string): Reading<unknown> | undefined => readingsOf(state)[name];
const withReadings = (state: State, change: (name: string, one: Reading<unknown>) => Reading<unknown>): State["values"] =>
  Object.fromEntries(Object.entries(readingsOf(state)).map(([name, one]) => [name, change(name, one)])) as State["values"];

/** Whether the look showed this value, read or not. */
const wasShown = (look: State, name: string): boolean => (isItemValue(name) ? drawn(look, name) !== null : isLabelled(look, name));

/** Notes the values that this picture between shows newer than the look before it. */
export function noteReplaced(replaced: Map<string, number>, look: State, now: State): void {
  const taken = look.picture_time;
  if (taken === null) return;
  for (const [name, newer] of Object.entries(readingsOf(now))) {
    const own = readingOf(look, name);
    if (own && newer.read_at > own.read_at && !replaced.has(name)) replaced.set(name, taken);
  }
}

/**
 * The look with the values over it that it did not read and `newest`, the picture drawn before it, still showed; null where there are none. LeafPeek tells of the look first and of what is shown right
 * after it, so without this an older number would stand there for a moment.
 */
export function laidOver(look: State, newest: State, replaced: ReadonlyMap<string, number>): State | null {
  const taken = look.picture_time;
  if (taken === null) return null;
  let isAny = false;
  const values = withReadings(look, (name, own) => {
    const [newer, since] = [readingOf(newest, name), replaced.get(name)];
    if (own.visible || own.value === null || !newer || newer.read_at <= own.read_at || since === undefined || taken - since >= LASTS) return own;
    isAny = true;
    return { ...newer, visible: false };
  });
  return isAny ? { ...look, values } : null;
}

const bits = new DataView(new ArrayBuffer(8));
/** The next smaller number. */
export function justBefore(number: number): number {
  if (number === 0) return -Number.MIN_VALUE;
  bits.setFloat64(0, number);
  bits.setBigUint64(0, bits.getBigUint64(0) + (number > 0 ? -1n : 1n));
  return bits.getFloat64(0);
}

/**
 * The state with what the newest picture read and where, but with the look's word on what reads and how old it is. What the look did not have is as the newest picture has it, if it read there.
 */
function withTheLooksMarks(now: State, look: State): State {
  const taken = now.picture_time ?? now.time;
  const values = withReadings(now, (name, found) => {
    const then = readingOf(look, name);
    if (!then || !wasShown(look, name)) return found;
    const { visible } = then;
    // As old as it is, but never as if read in the newest picture
    return { value: found.value, visible, read_at: isCurrent(look, then) ? Math.max(found.read_at, taken) : Math.min(Math.max(found.read_at, then.read_at), justBefore(taken)) };
  });
  const areas: Record<string, Area> = {};
  for (const [name, area] of Object.entries(now.areas)) {
    const then = Object.hasOwn(look.areas, name) ? look.areas[name] : null;
    if (then) areas[name] = { ...area, reason: then.reason };
    else if (area.reason === "") areas[name] = area;
  }
  for (const [name, then] of Object.entries(look.areas)) if (then.reason !== "" && !Object.hasOwn(now.areas, name)) areas[name] = then;
  return { ...now, values, areas, unread: look.unread, picture_time: taken, new_picture_time: taken }; // it is never the last one sent again
}

/** An outline with its number, or a text that stands alone. */
interface Placed {
  shapes: Shape[];
  /** Where an outline is in its area, in the interface's pixels. null for a text. */
  at: string | null;
  /** The number in it, without the word behind that of an empty slot. */
  number: string | null;
  isMark: boolean;
}

/** Whether both can be the same slot or row. An outline without a number can be any. */
const isSame = (one: Placed, other: Placed): boolean => one.at !== null && one.at === other.at && (one.number === other.number || one.number === null || other.number === null);

const isMark = ({ tone }: Shape): boolean => tone === "bad" || tone === "remembered";
const isShape = (item: Item): item is Shape => isOutline(item) || isLabel(item);

/** The shapes of a group, each outline with the number that was written into it. */
function placesOf({ items: its }: Group, area: Area | null): Placed[] {
  const { x: left, y: top, scale } = area ?? { x: 0, y: 0, scale: 1 };
  const found: Placed[] = [];
  /** The outline that came right before. */
  let last: Outline | null = null;
  for (const shape of its.filter(isShape)) {
    if (isOutline(shape)) {
      found.push({ shapes: [shape], at: `${Math.round((shape.x - left) / scale)} ${Math.round((shape.y - top) / scale)}`, number: null, isMark: isMark(shape) });
      last = shape;
      continue;
    }
    const around = found.at(-1);
    if (last && around && !shape.anchor && Math.abs(shape.x - last.x - scale) < 1e-6 && Math.abs(shape.y - last.y - scale) < 1e-6) {
      around.number = shape.text.split(" ")[0];
      around.shapes.push(shape);
    } else found.push({ shapes: [shape], at: null, number: null, isMark: isMark(shape) });
    last = null;
  }
  return found;
}

/** The shapes moved as far as the area went since the look. */
function moved(shapes: Shape[], from: Area | null, to: Area | null): Shape[] {
  const [right, down] = from && to ? [to.x - from.x, to.y - from.y] : [0, 0];
  return right === 0 && down === 0 ? shapes : shapes.map((shape) => ({ ...shape, x: shape.x + right, y: shape.y + down }));
}

/** Everything to draw from a picture between. `memory`: a copy, which nobody uses again. */
export function drawnBetween(now: State, look: Look, memory: Remembered, helpers: Helpers): Group[] {
  const state = withTheLooksMarks(now, look.state);
  const read = items(state, memory, helpers);
  const areaOf = (of: State, group: string): Area | null => {
    const name = VALUES.get(group);
    return name !== undefined && Object.hasOwn(of.areas, name) ? of.areas[name] : null;
  };
  // The look's groups, in its order, so that the panel stays as it is
  const kept = look.drawn.map((group): Group => {
    const { name } = group;
    const [from, to] = [areaOf(look.state, name), areaOf(state, name)];
    const its = read.filter((other) => other.name === name);
    const newest = its.flatMap((other) => placesOf(other, to));
    // The inventory says of each slot that is empty that it is, and has no outline there. A shop's row without one is a row that does not read
    const staysUnread = (name === "shops" || name === "player_shops") && its.length > 0;
    const stays = (one: Placed): boolean => {
      // A mark does not stay where another row or slot stands by now
      if (one.isMark) return !newest.some((other) => !other.isMark && other.at !== null && other.at === one.at && !isSame(other, one));
      return newest.some((other) => other.isMark && isSame(other, one)) || (staysUnread && !newest.some((other) => other.at === one.at));
    };
    return { name, items: [...moved(placesOf(group, from).filter(stays).flatMap(({ shapes }) => shapes), from, to), ...group.items.filter((item) => !isShape(item))] };
  });
  const newer = read.map((group): Group => {
    const marks = look.drawn.filter(({ name }) => name === group.name).flatMap((other) => placesOf(other, areaOf(look.state, group.name))).filter((one) => one.isMark);
    return { name: group.name, items: placesOf(group, areaOf(state, group.name)).filter((one) => !one.isMark && !marks.some((mark) => isSame(mark, one))).flatMap(({ shapes }) => shapes) };
  });
  return [...boxes(state), ...kept, ...newer];
}
