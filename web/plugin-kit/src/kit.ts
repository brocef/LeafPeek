// What runs a plugin: the host's messages in, its drawings out. The rules are those of rust/plugin/src/runner.rs.
import { type Uses, collected, joined, partsOf, plain } from "./actions.js";
import type { ComputersClock } from "./clock.js";
import { Errors, errorRow } from "./errors.js";
import { FORMATS } from "./format.js";
import { HELPERS } from "./helpers/index.js";
import type { LeafPeek, Plugin } from "./leafpeek.js";
import { LIMITS } from "./limits.js";
import { LOOK } from "./look.js";
import { type Manifest, isTold, notNamed } from "./manifest.js";
import type { Draw, Event, Hello, State, ToPlugin } from "./messages.js";
import { PANELS_OF_VALUES } from "./panels.js";
import { room } from "./room.js";
import { HeldSettings } from "./settings.js";
import { type TableTexts, tablesOf } from "./tables.js";

/** What the plugin runs in. */
export interface Around {
  where: LeafPeek["where"];
  clock: ComputersClock;
  /** What the plugin's manifest names. With it the kit tells of an event or a panel that the plugin uses and did not name. Without it LeafPeek is silent there, and nothing comes. */
  manifest?: Manifest;
  /** The tables that the manifest names (`tableTexts`). */
  tables?: TableTexts;
  /** Takes one line for the plugin's log. */
  log(line: string): void;
}

type Goodbye = Extract<ToPlugin, { type: "goodbye" }>;

/** The functions that a plugin can give once. */
const ONCE = ["draw", "webPanel", "overview", "data", "report", "settingsChanged", "handed", "clicked", "end"] as const;
type Given = { [Name in (typeof ONCE)[number]]?: Parameters<LeafPeek[Name]>[0] };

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
  /** Values of panels that the manifest does not name, of which the log was told. */
  readonly #unnamed = new Set<string>();
  /** The computer's clock less LeafPeek's. */
  #ahead: number | undefined;
  #state: State | undefined;
  #uses: Uses = new Map();
  #over: Promise<null> | undefined;

  /** Starts the plugin with the host's first message. An error of the plugin's while it starts is thrown: it cannot run then. */
  constructor(plugin: Plugin, hello: Hello, around: Around) {
    if (typeof plugin !== "function") throw new TypeError("the plugin's file gives no function as its default");
    this.#around = around;
    this.#errors = new Errors(around.log, around.clock.seconds);
    this.#settings = new HeldSettings(hello.settings);
    this.#development = hello.development === true;
    const given: unknown = plugin(this.#leafpeek(hello.leafpeek ?? null));
    if (isPromise(given)) {
      given.then(undefined, () => undefined); // it is told below
      throw new TypeError("the plugin's function is async: it has to give LeafPeek its functions at once");
    }
  }

  #leafpeek(version: string | null): LeafPeek {
    const { where, clock, manifest } = this.#around;
    const tables = tablesOf(this.#around.tables);
    const once = Object.fromEntries(ONCE.map((name) => [name, (does: never) => {
      if (typeof does !== "function") throw new TypeError(`leafpeek.${name} takes a function`);
      if (this.#given[name]) throw new Error(`leafpeek.${name} was given a function already`);
      this.#given[name] = does;
    }])) as Pick<LeafPeek, (typeof ONCE)[number]>;
    return Object.freeze({
      ...once,
      on: (kind: string, does: (event: Event) => void) => {
        if (typeof kind !== "string" || kind === "" || typeof does !== "function") throw new TypeError(`leafpeek.on takes the kind of an event and a function: leafpeek.on("died", () => { … })`);
        if (manifest && !isTold(manifest.events, kind)) {
          throw new Error(`leafpeek.on asks for "${kind}", which the manifest does not name under "events". It names ${manifest.events.join(", ") || "none"}`);
        }
        const its = this.#events.get(kind) ?? [];
        this.#events.set(kind, [...its, { from: `on("${kind}")${its.length > 0 ? `, function ${its.length + 1}` : ""}`, does }]);
      },
      settings: this.#settings.settings,
      where,
      clock: Object.freeze({
        seconds: () => clock.seconds(),
        date: () => clock.date(),
        secondsOf: (time: number) => {
          if (this.#ahead === undefined) throw new Error("clock.secondsOf is of a time that LeafPeek told, and nothing has come from it yet");
          return time + this.#ahead;
        },
      }),
      version,
      // Each is read when the plugin first uses it, and one that the manifest does not name says so
      get items() { return tables.items; },
      get equipment() { return tables.equipment; },
      get maps() { return tables.maps; },
      helpers: HELPERS,
      format: FORMATS,
      look: LOOK,
      room,
      limits: LIMITS,
      log: (text: string) => String(text).split("\n").forEach((line) => this.#around.log(line)),
    });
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
        const { event } = message;
        this.#ahead ??= this.#around.clock.seconds() - event.time;
        const names = event.kind === "value_changed" ? Object.keys(event.data.new ?? {}).map((name) => `value_changed:${name}`) : [];
        for (const kind of [event.kind, ...names]) for (const { from, does } of this.#events.get(kind) ?? []) this.#call(from, () => does(event));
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
        const known = this.#uses.get(message.id);
        if (known?.use !== message.type) break;
        const { does, ofChoice } = known;
        if (does) this.#call(`"${message.type === "page" ? "page" : "action"}"`, () => does(message.type === "input" ? message.text : message.type === "page" ? message.offset : ofChoice ? message.id : undefined));
        else if (message.type === "click") this.#call("clicked", () => this.#given.clicked?.(message.id));
        break;
      }
      case "handed":
        this.#call("handed", () => this.#given.handed?.(message.data));
        break;
      case "state":
      case "now": {
        const ahead = this.#around.clock.seconds() - message.time;
        // The same moment has to stay the same from one drawing to the next, though a message takes now longer, now shorter. A second is no such thing: the computer slept, or its clock was set
        if (this.#ahead === undefined || Math.abs(ahead - this.#ahead) >= 1) this.#ahead = ahead;
        this.#state = this.#watched(message);
        break;
      }
      default:
        return null;
    }
    return this.#state ? this.#drawing(this.#state) : null;
  }

  #end(): Promise<null> {
    const waits = this.#call("end", () => this.#given.end?.());
    if (waits) return waits.then(() => { this.#errors.flush(); return null; });
    this.#errors.flush();
    return Promise.resolve(null);
  }

  /** The state, which tells the log once when the plugin takes a value of a panel that its manifest does not name. LeafPeek never sends such a one. */
  #watched(state: State): State {
    const { manifest } = this.#around;
    if (!manifest || manifest.reads === "all") return state;
    const get = (values: State["values"], name: string | symbol): unknown => {
      if (typeof name === "string" && Object.hasOwn(PANELS_OF_VALUES, name) && !this.#unnamed.has(name)) {
        const missing = notNamed(PANELS_OF_VALUES[name as keyof State["values"]], manifest);
        if (missing.length > 0) {
          this.#unnamed.add(name);
          this.#around.log(`the plugin uses state.values.${name}, which it never gets: the manifest does not name ${missing.join(" and ")} under "reads"`);
        }
      }
      return Reflect.get(values, name);
    };
    return { ...state, values: new Proxy(state.values, { get }) };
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
    if (data) this.#call("data", () => { message.data = plain(data() ?? null, "data"); });
    let failed: unknown[] = [];
    this.#uses = new Map();
    try {
      const { shapes, parts, explains, uses } = collected(draw ? draw(state) : [], "draw");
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
        const { parts, uses } = partsOf(given, from);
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
    if (report && this.#development) this.#call("report", () => { message.data = withReport(message.data, plain(report() ?? null, "report")); });
    return message;
  }
}

function withReport(data: unknown, report: unknown): unknown {
  if (report === null) return data;
  if (data !== null && (typeof data !== "object" || Array.isArray(data))) throw new TypeError("a plugin with a report needs an object as its data");
  return { ...data, report };
}
