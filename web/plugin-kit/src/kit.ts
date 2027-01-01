// What runs a plugin: the host's messages in, its drawings out. The rules are those of rust/plugin/src/runner.rs.
import { type Drawer, type Use, type Uses, collected, joined, partsOf, plain } from "./actions.js";
import { Clocks } from "./clocks.js";
import type { ComputersClock } from "./computers-clock.js";
import { Errors, errorRow } from "./errors.js";
import { type EventKind, type Events, noKind } from "./events.js";
import { eventFor, own, ownWithin, stateFor } from "./fields.js";
import { type FilesInTurn, type Folder, filesIn } from "./files.js";
import { equal } from "./helpers/common.js";
import { HELPERS } from "./helpers/index.js";
import { cut } from "./in-words.js";
import type { LeafPeek, Plugin } from "./leafpeek.js";
import { LIMITS } from "./limits.js";
import { LOOK } from "./look.js";
import { type Manifest, isTold, notNamed } from "./manifest.js";
import type { Event, State } from "./messages.js";
import { FOR_A_HELPER, behind } from "./missing.js";
import { type Databases, type ForDatabases, NO_DATABASES } from "./no-databases.js";
import { PANELS_OF_VALUES } from "./panels.js";
import type { Draw, Hello, ToPlugin } from "./protocol.js";
import { room } from "./room.js";
import { HeldSettings } from "./settings.js";
import { type TableTexts, tablesOf } from "./tables.js";
import type { Values } from "./values.js";
import { noSuch } from "./words.js";

/** What the plugin runs in. */
export interface Around {
  where: LeafPeek["where"];
  clock: ComputersClock;
  /** What the plugin's manifest names. With it the kit refuses an event or a panel that the plugin uses and did not name. Without it nothing comes there, and nobody says why. */
  manifest?: Manifest;
  /** The tables that the manifest names (`tableTexts`). */
  tables?: TableTexts;
  /** Where the plugin's files lie. */
  files?: Folder;
  /** Makes what does the plugin's databases. Without it, and where the manifest says that the plugin keeps none, `leafpeek.database.open` names the manifest's line. */
  databases?(needs: ForDatabases): Databases;
  /** Takes one line for the plugin's log. */
  log(line: string): void;
}

type Goodbye = Extract<ToPlugin, { type: "goodbye" }>;

/** The functions that a plugin can give once. */
const ONCE = ["draw", "webPanel", "overview", "data", "report", "settingsChanged", "handed", "clicked", "end"] as const;
type Given = { [Name in (typeof ONCE)[number]]?: Parameters<LeafPeek[Name]>[0] };

/** What is the same for every plugin. */
const [LIMITS_GIVEN, LOOK_GIVEN] = [own("leafpeek.limits", { ...LIMITS }), ownWithin("leafpeek.look", LOOK)];

const isPromise = (given: unknown): given is Promise<unknown> => typeof (given as { then?: unknown } | null | undefined)?.then === "function";

/** One run of a plugin. */
export class Running {
  readonly #given: Given = {};
  readonly #events = new Map<string, { from: string; does: (event: Event) => void }[]>();
  readonly #errors: Errors;
  readonly #around: Around;
  readonly #settings: HeldSettings;
  /** Whether a report of development mode may be asked for. */
  readonly #development: boolean;
  readonly #clocks: Clocks;
  /** What stands behind the values of each state. */
  readonly #behindValues: object;
  /** Whether the plugin's function is over. */
  #begun = false;
  /** Of a plugin whose function is async: kept once that is over. Whoever runs the plugin hands it no message before that. */
  readonly starting: Promise<void> | undefined;
  readonly #files: FilesInTurn;
  readonly #databases: Databases;
  #state: State | undefined;
  #uses: Uses = new Map();
  #over: Promise<null> | undefined;

  /** Starts the plugin with the host's first message. An error of the plugin's while it starts is thrown: it cannot run then. */
  constructor(plugin: Plugin, hello: Hello, around: Around) {
    if (typeof plugin !== "function") throw new TypeError("the plugin's file gives no function as its default");
    this.#around = around;
    this.#files = filesIn(around.files, (name) => this.#databases.isOpen(name));
    this.#databases = (around.manifest?.database !== false && around.databases?.({ files: this.#files, now: () => around.clock.seconds() * 1000, log: around.log })) || NO_DATABASES;
    this.#errors = new Errors(around.log, around.clock.seconds);
    this.#clocks = new Clocks(around.clock);
    this.#behindValues = this.#missingValues();
    this.#settings = new HeldSettings(hello.settings, around.manifest?.localSettings);
    this.#development = hello.development === true;
    const given: unknown = plugin(this.#leafpeek(hello.leafpeek ?? null));
    if (isPromise(given)) this.starting = given.then(() => { this.#begun = true; });
    else this.#begun = true;
  }

  #leafpeek(version: string | null): LeafPeek {
    const { where, clock, manifest } = this.#around;
    const clocks = this.#clocks;
    const tables = tablesOf(this.#around.tables);
    const once = Object.fromEntries(ONCE.map((name) => [name, (does: never) => {
      this.#onlyAtTheStart(name);
      if (typeof does !== "function") throw new TypeError(`leafpeek.${name} takes a function`);
      if (this.#given[name]) throw new Error(`leafpeek.${name} was given a function already`);
      this.#given[name] = does;
    }])) as Pick<LeafPeek, (typeof ONCE)[number]>;
    return own<LeafPeek>("leafpeek", {
      ...once,
      on: <Kind extends EventKind>(kind: Kind, does: (event: Event<Kind>) => void) => {
        this.#onlyAtTheStart("on");
        if (typeof kind !== "string" || kind.length === 0 || typeof does !== "function") throw new TypeError(`leafpeek.on takes the kind of an event and a function: leafpeek.on("died", () => { … })`);
        const strange = noKind(kind);
        if (strange !== undefined) throw new TypeError(`leafpeek.on: ${strange}`);
        if (manifest && !isTold(manifest.events, kind)) {
          throw new Error(`leafpeek.on asks for "${kind}", which the manifest does not name under "events". It names ${manifest.events.join(", ") || "none"}`);
        }
        const its = this.#events.get(kind) ?? [];
        this.#events.set(kind, [...its, { from: `on("${kind}")${its.length > 0 ? `, function ${its.length + 1}` : ""}`, does: does as (event: Event) => void }]);
      },
      settings: this.#settings.settings,
      files: own("leafpeek.files", this.#files.files),
      database: this.#databases.databases,
      where,
      clock: own("leafpeek.clock", {
        seconds: () => clock.seconds(),
        date: () => clock.date(),
        secondsOf: (time: number) => clocks.secondsOf(time),
      }),
      version,
      // Each is read when the plugin first uses it, and one that the manifest does not name says so
      get items() { return tables.items; },
      get equipment() { return tables.equipment; },
      get maps() { return tables.maps; },
      helpers: ownWithin("leafpeek.helpers", {
        ...HELPERS,
        covered: {
          ...HELPERS.covered,
          remember: ((memory, key, picture, readAt, rule) => {
            clocks.refuseDate(readAt, "the time that covered.remember takes");
            return HELPERS.covered.remember(memory, key, picture, readAt, rule);
          }) satisfies typeof HELPERS.covered.remember,
        },
      }),
      format: clocks.formats(),
      look: LOOK_GIVEN,
      room,
      limits: LIMITS_GIVEN,
      log: (text: string) => cut(String(text)).split("\n").forEach((line) => this.#around.log(line)),
    });
  }

  #onlyAtTheStart(name: string): void {
    if (this.#begun) throw new Error(`leafpeek.${name} is called after the plugin has started. Call it once, in the plugin's own function and not in one that is called later`);
  }

  /** Whether something that is drawn now takes this use of its id. */
  takes(use: Use, id: string): boolean {
    return this.#uses.get(id)?.use === use;
  }

  /**
   * Passes a message on, and gives the drawing that follows from it, or null. One of a kind that the kit does not know is passed over, since a newer LeafPeek may send it.
   *
   * After the goodbye it gives a promise, which is kept once the plugin's `end` is over. Whoever runs the plugin decides how long to wait for it.
   */
  receive(message: Goodbye): Promise<null>;
  receive(message: Exclude<ToPlugin, Goodbye>): Draw | null;
  receive(message: ToPlugin): Draw | null | Promise<null>;
  receive(message: ToPlugin): Draw | null | Promise<null> {
    if (message.type === "goodbye") return (this.#over ??= this.#end());
    if (this.#over) return null;
    switch (message.type) {
      case "event": {
        this.#clocks.event(message.event.time);
        const event = eventFor(message.event);
        for (const kind of [event.kind, ...changes(event)]) for (const { from, does } of this.#events.get(kind) ?? []) this.#call(from, () => does(event));
        return null;
      }
      case "settings":
        this.#settings.become(message.settings);
        this.#call("settingsChanged", () => this.#given.settingsChanged?.(this.#settings.settings));
        return null;
      case "click":
      case "input":
      case "page": {
        // What was used may not be drawn any more, or do something else by now
        const { use, does, ofChoice } = this.#uses.get(message.id) ?? {};
        if (use !== message.type) break;
        if (does) this.#call(`"${message.type === "page" ? "page" : "action"}"`, () => does(message.type === "input" ? message.text : message.type === "page" ? message.offset : ofChoice ? message.id : undefined));
        else if (message.type === "click") this.#call("clicked", () => this.#given.clicked?.(message.id));
        break;
      }
      case "handed":
        this.#call("handed", () => this.#given.handed?.(message.data));
        break;
      case "state":
      case "now": {
        this.#clocks.state(message.time);
        this.#state = stateFor(message, this.#behindValues);
        break;
      }
      default:
        return null;
    }
    return this.#state ? this.#drawing(this.#state) : null;
  }

  async #end(): Promise<null> {
    const waits = this.#call("end", () => this.#given.end?.());
    if (!waits) this.#errors.flush();
    await waits;
    await this.#files.done(); // also what the plugin itself did not wait for
    await this.#databases.end();
    await this.#files.done(); // what came while the database was closed
    this.#errors.flush();
    return null;
  }

  /** What comes of reading a value that the state does not have: nothing for one that was not read yet, and an error for one that never comes. */
  #missingValues(): object {
    const { manifest, log } = this.#around;
    /** The panels that the manifest lacks for this value. */
    const lacking = (name: string): string[] => (manifest ? notNamed(PANELS_OF_VALUES[name as keyof Values], manifest) : []);
    const told = new Set<string>();
    return behind((name) => {
      if (!Object.hasOwn(PANELS_OF_VALUES, name)) throw new TypeError(`state.values: ${noSuch("value", name, Object.keys(PANELS_OF_VALUES))}`);
      const panels = lacking(name);
      if (panels.length > 0) throw new Error(`the plugin never gets state.values.${name}: the manifest does not name ${panels.join(" and ")} under "reads"`);
      return undefined;
    }, {
      answers: { [FOR_A_HELPER]: (name: string, helper: string) => {
        const panels = lacking(name);
        if (panels.length === 0 || told.has(name)) return;
        told.add(name);
        log(`the helper ${helper} looks at state.values.${name}, which the plugin never gets: the manifest does not name ${panels.join(" and ")} under "reads". Without it the helper knows less`);
      } },
    });
  }

  /** Calls the plugin. An error of its goes into its log, also one that comes later, of a function that is async: what it gives then is over when that function is. */
  #call(from: string, work: () => unknown): Promise<void> | undefined {
    try {
      const given = work();
      if (isPromise(given)) return given.then(() => undefined, (error: unknown) => this.#errors.met(from, error));
    } catch (error) {
      this.#errors.met(from, error);
    }
    return undefined;
  }

  #drawing(state: State): Draw {
    const { data, draw, webPanel, overview, report } = this.#given;
    const message: Draw = { type: "draw", shapes: [], panel: [], data: null };
    // Before `draw`, as in Rust: one that counts how often it is asked must count the same there
    if (data) this.#call("data", () => { message.data = plain(data(state) ?? null, "data"); });
    let failed: unknown[] = [];
    const drawer: Drawer = { clicked: this.#given.clicked !== undefined, noDate: (time) => this.#clocks.noDate(time) };
    this.#uses = new Map();
    try {
      const { shapes, parts, explains, uses } = collected(draw ? draw(state) : [], "draw", drawer);
      Object.assign(message, { shapes, panel: parts }, explains.length > 0 ? { explains } : {});
      this.#uses = uses;
    } catch (error) {
      this.#errors.met("draw", error);
      failed = [errorRow(error)];
      message.panel = failed as Draw["panel"];
    }
    /** A list for web pages. An error in it stands in its place, and leaves the rest of the drawing as it is. */
    const list = (name: "web_panel" | "overview", from: string, gives: () => unknown): void => {
      try {
        const given = gives();
        if (given === null || given === undefined) return;
        const { parts, uses } = partsOf(given, from, drawer);
        this.#uses = joined(this.#uses, uses, name === "overview");
        message[name] = parts;
      } catch (error) {
        this.#errors.met(from, error);
        message[name] = [errorRow(error)];
      }
    };
    if (webPanel) list("web_panel", "webPanel", () => webPanel(state));
    // After an error in `draw` the card would show old figures as if they were current
    if (overview && failed.length > 0) message.overview = failed as Draw["overview"];
    else if (overview) list("overview", "overview", () => overview(state));
    if (report && this.#development) {
      // Also where there is none: without the field LeafPeek looks for one in the data
      message.report = null;
      this.#call("report", () => { message.report = plain(report() ?? null, "report"); });
    }
    return message;
  }
}

/** The single values that this event tells of, as `on` takes them. `old` and `new` also hold those that were read with them and stayed the same. */
function changes({ kind, data }: Event): string[] {
  if (kind !== "value_changed") return [];
  const { old, new: now } = data as Events["value_changed"];
  const value = (of: object | null | undefined, name: string): unknown => (of as Record<string, unknown> | null | undefined)?.[name] ?? null;
  return Object.keys({ ...old, ...now }).filter((name) => !equal(value(old, name), value(now, name))).map((name) => `value_changed:${name}`);
}
