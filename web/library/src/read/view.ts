// The view's keys the pages need, read leniently as `read` reads a plugin's panel (docs/displays.md, "The view and the
// messages"): a key that is missing or of the wrong type gives its empty value, and nothing makes it throw.
import { b, BIGGEST, dicts, isDict, n, s, time, whole, within, type Dict, type Json } from "./basics.js";
import { read } from "./read.js";
import { sourceOf, type Source } from "./source.js";
import { TONES, type ReadPart, type Tone } from "./types.js";

export const READING_STATES = ["reading", "waiting", "no_picture"] as const;
export type ReadingState = (typeof READING_STATES)[number];

/** How reading goes: `per_second` is a whole number of 0 or more, or null. */
export interface Reading {
  state: ReadingState;
  reason: string | null;
  per_second: number | null;
  /** The last picture could not be taken, so `areas` and `now` say nothing of the game, and what they said before it still holds. False from an older host. */
  missed: boolean;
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
  /** A number outside the limits that it takes too, and that means no limit; null for none, and from an older host. */
  no_limit: number | null;
  restart: boolean;
  choices: string[] | null;
}

export interface ViewPlugin {
  name: string;
  title: string;
  /** Whether it came with LeafPeek, or was loaded from a file. The host says it, and no plugin can. */
  from: Source;
  on: boolean;
  /** The problem it has, or "" when none. */
  problem: string;
  /** How often LeafPeek has started it again after it ended by itself or had to be ended, since the reader began. 0 also from a host that does not say it. */
  started_again: number;
  /** It wanted to keep a file for which there is no room, neither its own nor LeafPeek's. */
  no_room: boolean;
  /** That file is its database: new records are not being kept. */
  no_room_for_records: boolean;
  /** Its database had no room for what came in after this moment (UTC seconds since 1970, and null where nothing was ever kept), and that is lost. The view says so until it gets `{"type": "seen", "plugin": …}`. Null where nothing is missing. */
  not_kept: { since: number | null } | null;
  /** It keeps a database, and has not begun for some seconds since it opens that. No problem. False also from a host that does not say it. */
  starting: boolean;
  /** No game is shared, and its page is of use all the same: LeafPeek shows what is kept, and runs only such plugins (a reader with `looking`). False in every other view. */
  without_game: boolean;
  /** Milliseconds that it needs for a drawing, on average over the last ones. Null for one that is in LeafPeek's program, and while it is not known. */
  takes: number | null;
  own_page: boolean;
  /** Its settings' values, `started` included. */
  settings: Dict;
  /** Its entry in the view as it came, for a plugin's own page, which reads it itself. */
  entry: Dict;
  panel: ReadPart[];
  /** The parts of `panel` that an excerpt of it is taken from, beside "What is read": without those that tell what does not read (the entry's `explains`), so that a
   * page does not say it twice. */
  excerpt: ReadPart[];
  /** Its parts for web pages alone, which its page draws in place of `panel`; null when it sends none. */
  web_panel: ReadPart[] | null;
  /** The parts of its own card on the Overview, in place of `excerpt`; null when it sends none. */
  overview: ReadPart[] | null;
}

export interface ViewNotice {
  text: string;
  tone: Tone;
}

/** A part of a panel that does not read. The host makes the words. */
export interface ViewUnread {
  /** What does not read, and why where that is known. */
  text: string;
  /** What the player can do, or "". */
  do: string;
  /** The same in at most 48 letters. "" for what is no fault, such as a covered row: a place with little room says nothing of it. */
  short: string;
  /** The plugins that tell it themselves on their panel now. `at`: for each reason the numbers, from 0, of the parts of the panel that tell it; where one of each is drawn, all of it is told. */
  told_by: { plugin: string; at: number[][] }[];
}

/** What LeafPeek reads of a panel now. */
export interface ViewNow {
  panel: string;
  title: string;
  /** What is read, or null while something of the panel fails, or its reader does not say. */
  reads: string | null;
  /** The most important first. */
  unread: ViewUnread[];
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
  /** The seconds a capture can wait: those last asked for on a page, and the most. Null where there is no Capture. */
  wait: { last: number; most: number } | null;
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
  /** What is read of each panel in the picture, or which part is not and why; null when the view does not say, as from an older host. */
  now: ViewNow[] | null;
  /** The panels whose contents are not read, open or not, since no plugin that is on needs them. Empty from an older host, which reads everything. */
  not_needed: string[];
  /** The plugins, by name, for which everything is read while they are on, since LeafPeek cannot tell what they need. Empty from an older host. */
  silent: string[];
  /** The status bar's values by the game state's names, without those not read; null when the view has none, as from an older
   * host. */
  values: Record<string, ViewValue> | null;
  /** The version of each item's icon that is ready, by the item's ID; null when icons are off or the host has none. */
  icons: Record<string, string> | null;
  /** Null for a host that shows its page without them. */
  controls: ViewControls | null;
}

/** The command named when no view has said which one was used. */
export const USUAL_COMMAND = "leafpeek run";

const WAITING: Reading = { state: "waiting", reason: null, per_second: null, missed: false };

function dict(value: Json): Dict {
  return isDict(value) ? value : {};
}

const again = (count: Json): number => (within(count, BIGGEST) && Number.isInteger(count) && count > 0 ? count : 0);

function notKept(said: Json): ViewPlugin["not_kept"] {
  return isDict(said) ? { since: time(said.since) } : null;
}

function plugin(entry: Dict, view: Dict): ViewPlugin | null {
  const name = s(entry.name);
  if (name === null) return null;
  const { panel, web_panel, overview } = read(entry);
  const explains = new Set(Array.isArray(entry.explains) ? entry.explains : []);
  const excerpt = explains.size === 0 || !Array.isArray(entry.panel) ? panel : read({ ...entry, panel: entry.panel.filter((_, at) => !explains.has(at)) }).panel;
  return {
    name, title: s(entry.title) ?? name, from: sourceOf(entry, view), on: b(entry.on), problem: s(entry.problem) ?? "", started_again: again(entry.started_again), no_room: b(entry.no_room), no_room_for_records: b(entry.no_room_for_records), not_kept: notKept(entry.not_kept), starting: b(entry.starting), without_game: b(entry.without_game), takes: again(entry.takes) || null, own_page: b(entry.own_page),
    settings: dict(entry.settings), entry, panel, excerpt, web_panel, overview,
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
    missed: b(value.missed),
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

/** What is said of each panel. An entry without a panel's name, and a part without words, are left out. */
function now(value: Json): ViewNow[] | null {
  if (!Array.isArray(value)) return null;
  return dicts(value).flatMap((entry) => {
    const panel = s(entry.panel);
    if (panel === null) return [];
    const unread = dicts(entry.unread).flatMap((one) => {
      const text = s(one.text);
      const told = dicts(one.told_by).flatMap((by) => {
        const name = s(by.plugin);
        const at = Array.isArray(by.at) ? by.at.map((parts) => (Array.isArray(parts) ? parts.filter((part): part is number => whole(part) && part >= 0) : [])) : [];
        return name === null || at.length === 0 || at.some((parts) => parts.length === 0) ? [] : [{ plugin: name, at }];
      });
      return text === null || text === "" ? [] : [{ text, do: s(one.do) ?? "", short: s(one.short) ?? "", told_by: told }];
    });
    return [{ panel, title: s(entry.title) ?? panel, reads: s(entry.reads), unread }];
  });
}

/** The icons that are ready. An entry that could not be part of an icon's address is left out. */
function icons(value: Json): Record<string, string> | null {
  if (!isDict(value)) return null;
  const found: Record<string, string> = {};
  for (const [item, version] of Object.entries(value)) {
    if (/^[1-9][0-9]{0,15}$/.test(item) && typeof version === "string" && /^[0-9a-f]{8}$/.test(version)) found[item] = version;
  }
  return found;
}

function names(value: Json): string[] {
  return Array.isArray(value) ? value.filter((name): name is string => typeof name === "string") : [];
}

function unsaved(value: Json): Record<string, string[]> {
  const found: Record<string, string[]> = {};
  for (const [owner, list] of Object.entries(dict(value))) {
    if (Array.isArray(list)) found[owner] = names(list);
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
    minimum: limit(entry.minimum), maximum: limit(entry.maximum), no_limit: limit(entry.no_limit), restart: b(entry.restart),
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

function wait(value: Json): ViewControls["wait"] {
  if (!isDict(value)) return null;
  const { last, most } = value;
  const seconds = (found: Json): found is number => typeof found === "number" && Number.isSafeInteger(found) && found >= 0;
  return seconds(last) && seconds(most) && last <= most ? { last, most } : null;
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
    wait: wait(value.wait),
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
    plugins: dicts(found.plugins).map((entry) => plugin(entry, found)).filter((p): p is ViewPlugin => p !== null),
    reading: reading(found.reading),
    declarations,
    settings: dict(found.settings),
    unsaved: unsaved(found.unsaved),
    notices: notices(found.notices),
    areas: Object.keys(dict(found.areas)),
    now: now(found.now),
    not_needed: names(found.not_needed),
    silent: names(found.silent),
    values: values(found.values),
    icons: icons(found.icons),
    controls: controls(found.controls),
  };
}
