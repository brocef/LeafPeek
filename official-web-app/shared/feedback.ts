// What a player sends when they report a problem or suggest an improvement: which details of a problem go along, and the rules for all of it. The page and the server use the same functions.
//
// The details are built from the list of fields in `readDetails`, and nothing is searched for names: what is not on the list is not taken. So no character's name goes along, neither the player's nor another's.

export const KINDS = ["problem", "idea"] as const;
export type Kind = (typeof KINDS)[number];

export const STATES = ["new", "planned", "done", "declined"] as const;
export type State = (typeof STATES)[number];

export const LIMITS = {
  accountADay: 5,
  siteADay: 200,
  words: 2000, // letters, as Unicode counts them
  details: 8000, // bytes as JSON
} as const;

/** Of the picture that a player can add to a problem (shared/picture-store.ts). The Privacy Policy and the page say how long it is kept: 28 days at the most. */
export const PICTURES = {
  bytes: 2_600_000, // of one file
  minutes: 60, // after its report
  account: 3, // kept at a time
  site: 100_000_000, // bytes, kept at a time
  days: 25, // so that the 28 hold also when the site's hourly looks for old ones fail for two days
} as const;

/** Where a player is on the way to sharing the game, and what can go wrong there (app/(player)/sharing.ts). */
export const STAGES = ["before", "loading", "checking", "reading", "ended"] as const;
export const TROUBLES = ["no window", "ended before Start", "not shared", "not loaded", "reader stopped"] as const;

/** The jobs that LeafPeek's reader compares with (rust/reader/src/status_bar.rs). */
export const JOBS = ["Beginner", "Swordman", "Fighter", "Page", "Spearman", "Crusader", "White Knight", "Dragon Knight", "Magician", "Wizard", "Cleric", "Mage", "Priest", "Archer", "Hunter",
  "Crossbowman", "Ranger", "Sniper", "Rogue", "Assassin", "Bandit", "Hermit", "Chief Bandit"] as const;
/** Why there is no picture (`CaptureReason` in rust/system/src/windows.rs). */
export const REASONS = ["window_gone", "minimized", "off_screen", "permission_missing", "timed_out", "failed", "stream_lost"] as const;
export const FONT_SETS = ["auto", "crossover", "windows"] as const;
/** What the name of each part of LeafPeek's log begins with. The names are those that LeafPeek's files and folders had up to version 0.3, which was in Python: the reports from then stand in the database, with places in those files. */
export const PARTS = ["__init__", "__main__", "builtin", "cli", "desktop", "devtools", "engine", "extend", "frames", "held", "helpers", "host", "look", "overlay", "own_tree", "platform", "plugin", "plugins", "tables", "tools",
  "ui_parts"] as const;
/** The packages in the folder `rust/`, with which a place in LeafPeek begins since then. Each has its code in `src/`. */
export const PACKAGES = ["around", "dev", "development", "engine", "files", "frames", "helpers", "host", "keeper", "kit-store", "leafpeek", "link", "look", "mac", "mac-dev", "market", "overlay", "overlay-program", "picture", "plugin", "python", "reader", "screen", "server", "system", "telling", "types", "web", "windows", "windows-dev", "yaml"] as const;
/** The packages that are no longer there. A report from an older version, such as 0.4.0, can name a place in them. */
export const EARLIER_PACKAGES = ["debugger", "quester", "tracker"] as const;

const VALUES = ["level", "exp", "exp_percent", "hp", "hp_max", "mp", "mp_max"] as const;
const LEVELS = ["WARNING", "ERROR", "CRITICAL"] as const;

type Given = Record<string, unknown>;

/** The details of a problem. `undefined` fields are left out of the JSON. */
export type Details = {
  format: 1;
  /** The form told the player that an AI assistant may read it. Whatever lacks this was sent under a notice that promised the opposite, or to a copy of the app that says nothing of it. */
  ai_may_read?: true;
  site?: string;
  reader?: string;
  browser?: string;
  stage?: string;
  trouble?: string;
  /** Width and height. */
  picture?: number[];
  scale?: number;
  status_bar?: number;
  /** By name: x, y, width, height. */
  areas?: Record<string, number[]>;
  reading?: { state?: string; reason?: string; per_second?: number };
  look?: { width?: number; height?: number; took?: number; per_second?: number; slow?: string; not_read?: boolean };
  /** Each with its age in seconds, or null when it is of the newest picture. */
  values?: Record<string, { value: number | string; age: number | null }>;
  /** Whether the character's name was read, also by the reader that folds its letters. The name itself is never taken. */
  name_read?: boolean;
  /** By owner and name. */
  settings?: Record<string, Record<string, boolean | number | string>>;
  plugins?: { name: string; on?: boolean; problem?: boolean }[];
  /** Level, part of LeafPeek, how often. */
  errors?: [string, string, number][];
  /** Files of LeafPeek with a line's number: out of the errors' tracebacks, or where the reader in Rust says that it broke. */
  places?: string[];
};

const group = (value: unknown): Given => (typeof value === "object" && value !== null && !Array.isArray(value) ? value as Given : {});
const list = (value: unknown): unknown[] => (Array.isArray(value) ? value : []);

/** A number that a person can read, with at most three decimals. Beyond a billion no size, time or setting makes sense. */
const number = (value: unknown, most = 1e9) => (typeof value === "number" && Number.isFinite(value) && Math.abs(value) <= most ? Math.round(value * 1000) / 1000 || 0 : undefined);
/** A whole number of up to seven digits: a place, a size, an age, how often. */
const whole = (value: unknown) => (Number.isInteger(value) && Math.abs(value as number) < 1e7 ? (value as number) || 0 : undefined);
const yesOrNo = (value: unknown) => (typeof value === "boolean" ? value : undefined);
const oneOf = (words: readonly string[], value: unknown) => (typeof value === "string" && words.includes(value) ? value : undefined);
const fits = (pattern: RegExp, value: unknown) => (typeof value === "string" && pattern.test(value) ? value : undefined);

/** The name of a setting, a plugin, an area or a part of the log. */
const NAME = /^[a-z][a-z0-9_.]{0,39}$/;
const VERSION = /^[A-Za-z0-9._-]{1,40}$/;
/** Only the first folder, a package of `PACKAGES` or `EARLIER_PACKAGES`, may have a hyphen in its name. */
const PLACE = /^(?=.{1,89}$)([a-z0-9_-]+\/)?[a-z0-9_/]+\.(py|rs):\d{1,7}$/;
/** Control characters, those that change the direction of writing or have no width, line ends, and half a letter, which Postgres refuses. */
const ODD = /[\p{Cc}\p{Cf}\p{Cs}\p{Zl}\p{Zp}]/u;
const free = (value: unknown, longest: number) => (typeof value === "string" && value !== "" && !ODD.test(value) && [...value].length <= longest ? value : undefined);
const isPart = (name: string) => (PARTS as readonly string[]).includes(name);
/** Whether a place that has the form of one lies in LeafPeek: in the code of one of its packages, or, up to version 0.3, in one of its folders or files. */
function isOfLeafPeek(place: string): boolean {
  const [first, second, ...rest] = place.replace(/\.(py|rs):\d+$/, "").split("/");
  return /\.rs:\d+$/.test(place) ? ([...PACKAGES, ...EARLIER_PACKAGES] as readonly string[]).includes(first!) && second === "src" && rest.length > 0 : isPart(first!);
}

/** What `make` gives for each entry with a good name, without those it gives nothing for, at most so many. An object without a prototype, so that no name means something else. */
function named<T>(value: unknown, most: number, make: (value: unknown, name: string) => T | undefined): Record<string, T> | undefined {
  const found = Object.entries(group(value)).filter(([name]) => NAME.test(name)).map(([name, one]) => [name, make(one, name)] as const).filter(([, one]) => one !== undefined).slice(0, most);
  return found.length > 0 ? Object.assign(Object.create(null), Object.fromEntries(found)) : undefined;
}

function whole4(value: unknown): number[] | undefined {
  const all = list(value).map(whole);
  return all.length === 4 && !all.includes(undefined) ? all as number[] : undefined;
}

/** Leaves out what is not there, so that nothing but known fields with a value remains. */
function some<T extends object>(fields: T): T | undefined {
  const kept = Object.entries(fields).filter(([, value]) => value !== undefined);
  return kept.length > 0 ? Object.fromEntries(kept) as T : undefined;
}

function valuesOf(value: unknown): Details["values"] {
  const given = group(value);
  const taken = (name: string, read: (value: unknown) => number | string | undefined) => {
    const { value: one, age } = group(given[name]);
    const good = read(one);
    return good === undefined ? [] : [[name, { value: good, age: whole(age) ?? null }] as const];
  };
  const all = [...VALUES.flatMap((name) => taken(name, (one) => number(one, 1e12))), ...taken("job", (job) => oneOf(JOBS, job)), ...taken("map", (map) => free(map, 80))];
  return all.length > 0 ? Object.fromEntries(all) : undefined;
}

/** The whole list of fields. Whatever is given, only these come out, each only when it passes its own check. Given its own result, it gives the same again. */
export function readDetails(value: unknown): Details {
  const given = group(value);
  const { reading, look } = { reading: group(given.reading), look: group(given.look) };
  const size = list(given.picture).map(whole);
  const plugins = list(given.plugins).map(group).flatMap(({ name, on, problem }) => {
    const good = fits(NAME, name);
    return good === undefined ? [] : [some({ name: good, on: yesOrNo(on), problem: yesOrNo(problem) })!];
  }).slice(0, 10);
  const errors = list(given.errors).map(list).flatMap(([level, part, count]): [string, string, number][] => {
    const [kind, name, often] = [oneOf(LEVELS, level), fits(NAME, part), whole(count)];
    return kind && name && isPart(name.split(".")[0]!) && often !== undefined && often > 0 ? [[kind, name, often]] : [];
  }).slice(0, 20);
  const places = list(given.places).flatMap((place) => {
    const good = fits(PLACE, place);
    return good && isOfLeafPeek(good) ? [good] : [];
  }).slice(-10);
  const details: Details = {
    format: 1,
    ...some({
      ai_may_read: given.ai_may_read === true ? given.ai_may_read : undefined,
      site: fits(VERSION, given.site),
      reader: fits(VERSION, given.reader),
      browser: free(given.browser, 300),
      stage: oneOf(STAGES, given.stage),
      trouble: oneOf(TROUBLES, given.trouble),
      picture: size.length === 2 && !size.includes(undefined) ? size as number[] : undefined,
      scale: number(given.scale),
      status_bar: whole(given.status_bar),
      areas: named(given.areas, 40, whole4),
      reading: some({ state: oneOf(["waiting", "reading", "no_picture"], reading.state), reason: oneOf(REASONS, reading.reason), per_second: number(reading.per_second) }),
      look: some({
        width: whole(look.width), height: whole(look.height), took: number(look.took), per_second: number(look.per_second), slow: oneOf(["fewer", "too slow"], look.slow), not_read: yesOrNo(look.not_read),
      }),
      values: valuesOf(given.values),
      name_read: yesOrNo(given.name_read),
      settings: named(given.settings, 11, (owned) => named(owned, 30, (one, name) => yesOrNo(one) ?? number(one) ?? (name === "font_set" ? oneOf(FONT_SETS, one) : undefined))),
      plugins: plugins.length > 0 ? plugins : undefined,
      errors: errors.length > 0 ? errors : undefined,
      places: places.length > 0 ? places : undefined,
    }),
  };
  // No real reader comes near the limit. What tells the least goes first.
  for (const name of ["settings", "areas", "browser"] as const) if (bytesOf(details) > LIMITS.details) delete details[name];
  return details;
}

const bytesOf = (details: Details) => new TextEncoder().encode(JSON.stringify(details)).length;

const LINE = new RegExp(`^\\d{4}-\\d\\d-\\d\\d \\d\\d:\\d\\d:\\d\\d\\.\\d{3} [+-]\\d{4} (${LEVELS.join("|")}) ([a-z][a-z0-9_.]{0,39}): `);
const FILE = /^\s*File "[^"]*\/leafpeek\/([a-z0-9_/]+\.py)", line (\d{1,7}), in [\w<>.]+$/;

/** What the host says of a plugin that broke, as in a browser (rust/host/src/driven/direct.rs). What else is known of it is in a log that never leaves the browser. */
const BROKE = / WARNING host\.driven: the plugin [a-z0-9_-]+ broke at ([a-z0-9_/.: -]+)$/;

/** The first line of the error with which the reader broke off (web/library/src/reader/broke.ts). The place is its file, its line and the column, which is left out. */
const BROKE_OFF = /^Error: LeafPeek broke at ((?:[a-z0-9_-]+\/)?[a-z0-9_/]+\.rs:\d{1,7}):\d+\.$/;

/** Counts the errors in the lines of the log, by level and part, and takes the places in LeafPeek out of the tracebacks of version 0.3 and out of what the reader says. No text of a line is taken. */
function errorsIn(lines: string[]): Pick<Details, "errors" | "places"> {
  const counts = new Map<string, number>();
  const places: string[] = [];
  for (const line of lines) {
    const [, level, part] = LINE.exec(line) ?? [];
    if (level) counts.set(`${level} ${part}`, (counts.get(`${level} ${part}`) ?? 0) + 1);
    const [, file, at] = FILE.exec(line) ?? [];
    if (file) places.push(`${file}:${at}`);
    if (level) places.push(...(BROKE.exec(line)?.[1]?.split(" ") ?? []));
    const [, place] = BROKE_OFF.exec(line) ?? [];
    if (place) places.push(place);
  }
  return { errors: [...counts].map(([both, count]) => [...both.split(" "), count] as [string, string, number]), places };
}

/** What the page has when a problem is reported. */
export type Source = {
  /** Whether this is the official site, whose Privacy Policy says that an AI assistant may read problems. */
  official: boolean;
  site: string;
  reader: string | null;
  browser: string;
  stage: string;
  trouble: string | null;
  /** The reader's newest view (rust/host/src/core/view.rs), or null before the first. */
  view: unknown;
  /** The reader's last look (web/library/src/reader/messages.ts, `Look`), or null. */
  look: unknown;
  /** The lines of its log. */
  lines: string[];
};

/** The details of a problem, out of what the page has. */
export function detailsOf({ official, site, reader, browser, stage, trouble, view, look, lines }: Source): Details {
  const { picture, scale, status_bar, areas, reading, values, settings, plugins } = group(view);
  const { width, height, took, perSecond, slow, problem } = group(look);
  const all = list(plugins).map(group);
  return readDetails({
    ai_may_read: official, site, reader, browser, stage, trouble, picture, scale, status_bar, areas, reading,
    look: look === null ? undefined : { width, height, took, per_second: perSecond, slow, not_read: problem !== null && problem !== undefined },
    values,
    name_read: view === null ? undefined : ["character_name", "character_name_folded"].some((name) => typeof group(group(values)[name]).value === "string"),
    settings: Object.assign(Object.create(null), { core: settings }, Object.fromEntries(all.map(({ name, settings }) => [String(name), settings]))),
    plugins: all.map(({ name, on, problem }) => ({ name, on, problem: Boolean(problem) })),
    ...errorsIn(lines),
  });
}

/** What a player wrote, without the spaces around it, or undefined when it is empty, too long or holds a character that no keyboard makes: Postgres cannot store some of them, and a terminal obeys others. */
export function readWords(text: string): string | undefined {
  const words = text.replace(/\r\n?/g, "\n").replaceAll("\t", " ").trim();
  return words !== "" && [...words].length <= LIMITS.words && !/[\p{Cs}]|(?!\n)\p{Cc}/u.test(words) ? words : undefined;
}
