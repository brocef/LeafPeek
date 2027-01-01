// The Debugger: shows on the game everything that LeafPeek reads, and where. Its panel lists what it noticed last, and the items on screen. Each kind of drawing is a group that a display can hide; the
// Debugger always draws all of them. A place that something covers is drawn as it was read before (memory.ts), in violet with its age, never as if read now. A part that does not read has an outline, and a
// line that says which part, why and how far the reading came (unread.ts).
//
// It asks for every picture. From one between two looks it takes the outlines and labels alone (between.ts). The recent events are no part of a picture, so they are listed anew each time.
import type { Drawn, Event, EventKind, LeafPeek, Plugin, State } from "@leafpeek/plugin-kit";
import { boxes, numbers } from "./areas.js";
import { type Look, drawnBetween, laidOver, noteReplaced } from "./between.js";
import { type Group, row, textsOf } from "./geometry.js";
import { Remembered } from "./memory.js";
import { placed } from "./rows.js";
import { fixed, shown, start } from "./words.js";

/** The group of the last events. */
const RECENT = "recent_events";
/** How many of the last events are shown, and how many letters of each. */
const EVENTS = 5;
const LONGEST = 60;
/** The events that are told with all their data. `whereabouts_changed` is told in words. */
const KINDS = [
  "level_up", "died", "death_updated", "revived", "stint_started", "stint_ended", "identity_check_started", "identity_check_ended", "game_window_found", "game_window_lost", "capture_paused", "capture_resumed",
  "problem", "new_item",
] as const satisfies readonly EventKind[];

/** An event's kind and data. What is unknown, no, or 0 is left out. */
function told({ kind, data }: Event<(typeof KINDS)[number]>): string {
  // The pause's length is the only number with a fraction in these events
  const inWords = (value: unknown): string => (typeof value === "number" && (kind === "capture_resumed" || !Number.isInteger(value)) ? fixed(value, 1) : shown(value));
  return `${kind}  ${Object.entries(data).filter(([, value]) => value !== null && value !== false && value !== 0).map(([name, value]) => `${name} ${inWords(value)}`).join(", ")}`;
}

const plugin: Plugin = (leafpeek: LeafPeek) => {
  const { helpers, items } = leafpeek;
  /** The last events, oldest first, each with its time and its words. */
  const last: [time: number, words: string][] = [];
  const memory = new Remembered(helpers, (name) => items.allNamed(name).length > 0);
  /** The world that the last event `whereabouts_changed` named. */
  let world: string | null = null;
  /** The last look, for the pictures between it and the next. */
  let look: Look | null = null;
  /** What the last message showed, a look or not. */
  let newest: State | null = null;
  /** The values that pictures between had newer than the looks, each with the time of the look whose value it replaced first. */
  const replaced = new Map<string, number>();

  const note = (time: number, words: string): void => {
    last.push([time, words]);
    if (last.length > EVENTS) last.shift();
  };
  for (const kind of KINDS) leafpeek.on(kind, (event) => note(event.time, told(event)));
  leafpeek.on("whereabouts_changed", ({ time, data }) => {
    // Kept in words at once, since it names only what changed, and the event before it can have left the list
    note(time, helpers.whereaboutsInWords(data, world));
    world = data.server ?? null;
  });

  /** The last events, newest first. Gains are not among them, since they are shown where the game writes them. */
  const noticed = (now: number): Group => ({ name: RECENT, items: last.map(([time, words]) => row(start(`${fixed(Math.max(now - time, 0)).padStart(4)} s ago  ${words}`, LONGEST), "good")).reverse() });

  /** All that is drawn from a look: the boxes around the areas, and the rest. What is remembered goes by it. */
  const looked = (state: State): [around: Group[], rest: Group[]] => {
    const around = boxes(state);
    const [found, others] = placed(state, memory, state.unread.length > 0 ? around.flatMap((group) => textsOf(group.items)) : [], helpers);
    return [around, [noticed(state.time), ...found, { name: "descriptions", items: numbers(state) }, ...others]];
  };

  const groups = (state: State): Group[] => {
    if (state.look === undefined) return looked(state).flat(); // it is not told of every picture
    const before = newest;
    newest = state;
    let over: State | null = null;
    if (state.look) {
      const [around, rest] = looked(state);
      look = { state, drawn: rest };
      for (const name of [...replaced.keys()]) if (state.values[name as keyof State["values"]]?.visible !== false) replaced.delete(name);
      over = before && laidOver(state, before, replaced);
      if (!over) return [...around, ...rest];
    } else if (look) noteReplaced(replaced, look.state, state);
    if (!look) return []; // nothing is drawn before the first look
    // An event can have come since the look, and the ages go on
    look = { ...look, drawn: look.drawn.map((group) => (group.name === RECENT ? noticed(state.time) : group)) };
    return drawnBetween(over ?? state, look, memory.copy(), helpers);
  };

  leafpeek.draw((state): Drawn[] => groups(state).flatMap(({ name, items }) => items.map((item) => ({ ...item, when: { [name]: true } }))));
};
export default plugin;
