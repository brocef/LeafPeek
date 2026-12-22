// The view's keys the pages need, read leniently as `read` reads a plugin's panel (docs/displays.md, "The view and the
// messages"): a key that is missing or of the wrong type gives its empty value, and nothing makes it throw.
import { b, BIGGEST, dicts, isDict, n, s, whole, within, type Dict, type Json } from "./basics.js";
import { read } from "./read.js";
import { TONES, type ReadPart, type Tone } from "./types.js";

export const READING_STATES = ["reading", "waiting", "no_picture"] as const;
export type ReadingState = (typeof READING_STATES)[number];

/** How reading goes: `per_second` is a whole number of 0 or more, or null. */
export interface Reading {
  state: ReadingState;
  reason: string | null;
  per_second: number | null;
}

export const SETTING_TYPES = ["boolean", "integer", "number", "text"] as const;
export type SettingType = (typeof SETTING_TYPES)[number];

/** One setting an owner takes from a display. A limit is a finite number, or null; `choices` a list of text, or null. */
export interface Declaration {
  name: string;
  type: SettingType;
  default: Json;
  description: string;
  minimum: number | null;
  maximum: number | null;
  restart: boolean;
  choices: string[] | null;
}

export interface ViewPlugin {
  name: string;
  title: string;
  on: boolean;
  /** The problem it has, or "" when none. */
  problem: string;
  own_page: boolean;
  shown: boolean;
  /** Its settings' values, `started` and `shown` included. */
  settings: Dict;
  /** Its entry in the view as it came, for a plugin's own page, which reads it itself. */
  entry: Dict;
  panel: ReadPart[];
}

export interface ViewNotice {
  text: string;
  tone: Tone;
}

/** One of the status bar's values: `age` is null when it was accepted from the newest picture, else how many whole seconds ago
 * it was last accepted. */
export interface ViewValue {
  value: number | string;
  age: number | null;
}

/** What a page may ask of the program that shows it, by the names the view gives them. */
export const CONTROLS = ["capture", "screenshots", "configure", "logs", "shut_down"] as const;
export type Control = (typeof CONTROLS)[number];

/** How the capture asked for goes: `left` is how many whole seconds it still waits. */
export type ViewCapture = { state: "counting"; left: number } | { state: "saving" | "saved" | "failed"; text: string };

/** LeafPeek's own controls, which only the program on the player's computer gives its page (docs/displays.md). */
export interface ViewControls {
  /** Whether this page is on the computer that runs LeafPeek. */
  here: boolean;
  /** What is offered; nothing when not `here`. */
  can: Control[];
  /** The command LeafPeek was started with. */
  started_with: string;
  version: string;
  /** The issues page: an https address, or null. */
  report: string | null;
  /** The captures' folder as text, or null where there is no Capture. */
  captures_in: string | null;
  capture: ViewCapture | null;
  /** Why a place could not be opened. */
  told: ViewNotice[];
  /** Whether LeafPeek is ending. */
  stopping: boolean;
}

export interface ReadView {
  plugins: ViewPlugin[];
  reading: Reading;
  /** Each owner's settings: "core", then each plugin by name. */
  declarations: Record<string, Declaration[]>;
  /** The core's settings' values. */
  settings: Dict;
  /** The settings whose values the host holds but could not write to its file, by owner; empty for an older host, which does not
   * say. */
  unsaved: Record<string, string[]>;
  notices: ViewNotice[];
  /** The readers whose panel was found in the picture (the keys of the view's `areas`). */
  areas: string[];
  /** The status bar's values by the game state's names, without those not read; null when the view has none, as from an older
   * host. */
  values: Record<string, ViewValue> | null;
  /** Null for a host that shows its page without them. */
  controls: ViewControls | null;
}

/** The command named when no view has said which one was used. */
export const USUAL_COMMAND = "leafpeek run";

const WAITING: Reading = { state: "waiting", reason: null, per_second: null };

function dict(value: Json): Dict {
  return isDict(value) ? value : {};
}

function plugin(entry: Dict): ViewPlugin | null {
  const name = s(entry.name);
  if (name === null) return null;
  return {
    name, title: s(entry.title) ?? name, on: b(entry.on), problem: s(entry.problem) ?? "", own_page: b(entry.own_page),
    shown: b(entry.shown), settings: dict(entry.settings), entry, panel: read(entry).panel,
  };
}

function reading(value: Json): Reading {
  if (!isDict(value)) return WAITING;
  const state = value.state;
  if (typeof state !== "string" || !(READING_STATES as readonly string[]).includes(state)) return WAITING;
  const perSecond = value.per_second;
  return {
    state: state as ReadingState,
    reason: s(value.reason),
    per_second: within(perSecond, BIGGEST) && Number.isInteger(perSecond) && perSecond >= 0 ? perSecond : null,
  };
}

/** The values that can be read. One whose age is missing or makes no sense is left out: it must not look current. */
function values(value: Json): Record<string, ViewValue> | null {
  if (!isDict(value)) return null;
  const found: Record<string, ViewValue> = {};
  for (const [name, entry] of Object.entries(value)) {
    if (!isDict(entry)) continue;
    const given = n(entry.value) ?? s(entry.value);
    const age = entry.age;
    if (given !== null && (age === null || (whole(age) && age >= 0))) found[name] = { value: given, age };
  }
  return found;
}

function unsaved(value: Json): Record<string, string[]> {
  const found: Record<string, string[]> = {};
  for (const [owner, names] of Object.entries(dict(value))) {
    if (Array.isArray(names)) found[owner] = names.filter((name): name is string => typeof name === "string");
  }
  return found;
}

function limit(value: Json): number | null {
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

function declaration(entry: Dict): Declaration | null {
  const name = s(entry.name);
  const type = entry.type;
  if (name === null || typeof type !== "string" || !(SETTING_TYPES as readonly string[]).includes(type)) return null;
  const choices = entry.choices;
  return {
    name, type: type as SettingType, default: entry.default ?? null, description: s(entry.description) ?? "",
    minimum: limit(entry.minimum), maximum: limit(entry.maximum), restart: b(entry.restart),
    choices: Array.isArray(choices) && choices.every((c) => typeof c === "string") ? (choices as string[]) : null,
  };
}

function notices(value: Json): ViewNotice[] {
  return dicts(value).flatMap((notice) => {
    const text = s(notice.text);
    if (text === null) return [];
    const tone = typeof notice.tone === "string" && (TONES as readonly string[]).includes(notice.tone) ? (notice.tone as Tone) : "info";
    return [{ text, tone }];
  });
}

function capture(value: Json): ViewCapture | null {
  if (!isDict(value)) return null;
  const { state, left } = value;
  if (state === "counting") return whole(left) && left >= 0 ? { state, left } : null;
  const text = s(value.text);
  return text !== null && (state === "saving" || state === "saved" || state === "failed") ? { state, text } : null;
}

function controls(value: Json): ViewControls | null {
  if (!isDict(value)) return null;
  const here = b(value.here);
  const can = value.can;
  const report = s(value.report);
  return {
    here,
    can: here && Array.isArray(can) ? CONTROLS.filter((control) => can.includes(control)) : [],
    started_with: s(value.started_with) || USUAL_COMMAND,
    version: s(value.version) ?? "",
    report: report?.startsWith("https://") ? report : null, // it becomes a link, and "javascript:" is an address too
    captures_in: s(value.captures_in),
    capture: capture(value.capture),
    told: notices(value.told),
    stopping: b(value.stopping),
  };
}

/** The view as the pages draw it. Never throws, whatever JSON it is given. */
export function readView(view: Json): ReadView {
  const found = dict(view);
  const declarations: Record<string, Declaration[]> = {};
  for (const [owner, list] of Object.entries(dict(found.declarations))) {
    declarations[owner] = dicts(list).map(declaration).filter((d): d is Declaration => d !== null);
  }
  return {
    plugins: dicts(found.plugins).map(plugin).filter((p): p is ViewPlugin => p !== null),
    reading: reading(found.reading),
    declarations,
    settings: dict(found.settings),
    unsaved: unsaved(found.unsaved),
    notices: notices(found.notices),
    areas: Object.keys(dict(found.areas)),
    values: values(found.values),
    controls: controls(found.controls),
  };
}
