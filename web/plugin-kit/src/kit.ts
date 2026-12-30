// What a plugin is given, and what runs it: the host's messages in, its drawings out. The rules are those of rust/plugin/src/runner.rs.
import { type Uses, collected, joined, partsOf, plain } from "./actions.js";
import type { Clock } from "./clock.js";
import type { Drawn, DrawnPart, ListOf, Room } from "./drawn.js";
import type { EquipmentTable } from "./equipment.js";
import { Errors, errorRow } from "./errors.js";
import { HELPERS, type Helpers } from "./helpers/index.js";
import { FORMATS, type Formats } from "./format.js";
import type { ItemsTable } from "./items.js";
import { LIMITS } from "./limits.js";
import { LOOK } from "./look.js";
import type { MapsTable } from "./maps.js";
import type { Draw, Event, Settings, State, ToPlugin } from "./messages.js";
import { room } from "./room.js";
import { type TableTexts, tablesOf } from "./tables.js";

/** What a plugin uses of LeafPeek. Give it your functions once, when the plugin starts; each of `draw`, `webPanel` and the like takes one. */
export interface LeafPeek {
  /** Calls the function at each event of this kind, such as "exp_received" or "value_changed:map". The manifest has to name the kind under `events`. */
  on(kind: string, does: (event: Event) => void): void;
  /** What the plugin shows: parts of its panel, and shapes on the game. Asked several times a second, and after each click. */
  draw(gives: (state: State) => ListOf<Drawn>): void;
  /** What web pages show in place of the panel. null for the panel itself. */
  webPanel(gives: (state: State) => ListOf<DrawnPart> | null | undefined): void;
  /** What the plugin's card on the Overview shows. null for the first parts of the panel. */
  overview(gives: (state: State) => ListOf<DrawnPart> | null | undefined): void;
  /** Whatever JSON can hold, for pages and programs that want more than the panel. Asked last at each drawing. */
  data(gives: () => unknown): void;
  /** What a report of LeafPeek's development mode keeps of the plugin: fixed words, numbers and yes or no, never a name read from the game. */
  report(gives: () => unknown): void;

  /** The plugin's own settings, always as they are now. */
  readonly settings: Settings;
  /** Called after the player changed a setting. Who reads `settings` where it is used does not need it. */
  settingsChanged(does: (settings: Settings) => void): void;
  /** Called with what the page hands the plugin to show. It may come from strangers: look at everything in it before you use it. */
  handed(does: (data: unknown) => void): void;
  /** Called for a click on what has an `id` and no `action`. */
  clicked(does: (id: string) => void): void;
  /** Called when the plugin ends. There are 2 seconds to save something. */
  end(does: () => void): void;

  /** Whether the plugin runs in a web page or, for development, in a program on the computer. */
  readonly where: "page" | "program";
  readonly clock: Clock;
  /** LeafPeek's version, such as "0.5.0". */
  readonly version: string | null;
  /** The game's items: which have a name, what an NPC pays, which look alike. The manifest has to say `tables: [items]`. */
  readonly items: ItemsTable;
  /** The game's equipment and its scrolls. The manifest has to say `tables: [equipment]`. */
  readonly equipment: EquipmentTable;
  /** The game's maps. The manifest has to say `tables: [maps]`. */
  readonly maps: MapsTable;
  /** Writes numbers, prices and times as LeafPeek does, for a text that holds one. */
  readonly format: Formats;
  /** The colours of LeafPeek's look, for a shape with a colour of its own. A part takes a `tone`, and needs none of these. */
  readonly look: typeof LOOK;

  /** How much of the limits these parts and shapes take. */
  room(drawn: ListOf<Drawn>): Room;
  /** The limits of what a plugin can draw. */
  readonly limits: typeof LIMITS;
  /** Answers to questions that many plugins have, such as how much EXP an hour brings, or which rows of a shop the mouse covers. */
  readonly helpers: Helpers;
  /** Writes a line into the plugin's log. Never write a name or a text of another player there. */
  log(text: string): void;
}

/** What a plugin's file gives as its `default`. It is called once, when the plugin starts. */
export type Plugin = (leafpeek: LeafPeek) => void;

/** What the plugin runs in. */
export interface Around {
  where: LeafPeek["where"];
  clock: Clock;
  /** The tables that the manifest names (`tableTexts`). */
  tables?: TableTexts;
  /** Takes one line for the plugin's log. */
  log(line: string): void;
}

/** The functions that a plugin can give once. */
const ONCE = ["draw", "webPanel", "overview", "data", "report", "settingsChanged", "handed", "clicked", "end"] as const;
type Given = { [Name in (typeof ONCE)[number]]?: Parameters<LeafPeek[Name]>[0] };

/** One run of a plugin. */
export class Running {
  readonly #given: Given = {};
  readonly #events = new Map<string, ((event: Event) => void)[]>();
  readonly #errors: Errors;
  /** Of their own, so that two functions that both fail are each written once, and not in turn at every drawing. */
  readonly #pageErrors: Errors;
  readonly #cardErrors: Errors;
  readonly #around: Around;
  #settings: Settings;
  #state: State | undefined;
  #uses: Uses = new Map();
  #ended = false;

  /** Starts the plugin with the host's first message. An error of the plugin's while it starts is thrown: it cannot run then. */
  constructor(plugin: Plugin, hello: Extract<ToPlugin, { type: "hello" }>, around: Around) {
    if (typeof plugin !== "function") throw new TypeError("the plugin's file gives no function as its default");
    this.#around = around;
    const errors = (): Errors => new Errors(around.log, around.clock.seconds);
    [this.#errors, this.#pageErrors, this.#cardErrors] = [errors(), errors(), errors()];
    this.#settings = Object.freeze({ ...hello.settings });
    const given: unknown = plugin(this.#leafpeek(hello.leafpeek ?? null));
    if (given instanceof Promise) {
      given.catch(() => undefined); // it is told below
      throw new TypeError("the plugin's function is async: it has to give LeafPeek its functions at once");
    }
  }

  #leafpeek(version: string | null): LeafPeek {
    const running = this;
    const tables = tablesOf(this.#around.tables);
    const once = Object.fromEntries(ONCE.map((name) => [name, (does: never) => {
      if (typeof does !== "function") throw new TypeError(`leafpeek.${name} takes a function`);
      if (this.#given[name]) throw new Error(`leafpeek.${name} was given a function already`);
      this.#given[name] = does;
    }])) as Pick<LeafPeek, (typeof ONCE)[number]>;
    return Object.freeze({
      ...once,
      on: (kind: string, does: (event: Event) => void) => {
        if (typeof does !== "function") throw new TypeError("leafpeek.on takes the kind of an event and a function");
        this.#events.set(kind, [...(this.#events.get(kind) ?? []), does]);
      },
      get settings() { return running.#settings; },
      where: this.#around.where,
      clock: this.#around.clock,
      version,
      // Each is read when the plugin first uses it, and one that the manifest does not name says so
      get items() { return tables.items; },
      get equipment() { return tables.equipment; },
      get maps() { return tables.maps; },
      format: FORMATS,
      look: LOOK,
      room,
      limits: LIMITS,
      helpers: HELPERS,
      log: (text: string) => String(text).split("\n").forEach((line) => this.#around.log(line)),
    });
  }

  /** Passes a message on, and gives the drawing that follows from it, or null. One of a kind that the kit does not know is passed over, since a newer LeafPeek may send it. */
  receive(message: ToPlugin): Draw | null {
    if (this.#ended) return null;
    switch (message.type) {
      case "event": {
        const { event } = message;
        const names = event.kind === "value_changed" ? Object.keys(event.data.new ?? {}).map((name) => `value_changed:${name}`) : [];
        for (const kind of [event.kind, ...names]) for (const does of this.#events.get(kind) ?? []) this.#call(() => does(event));
        return null;
      }
      case "settings":
        this.#settings = Object.freeze({ ...message.settings });
        this.#call(() => this.#given.settingsChanged?.(this.#settings));
        return null;
      case "goodbye":
        this.#ended = true;
        this.#call(() => this.#given.end?.());
        for (const errors of [this.#errors, this.#pageErrors, this.#cardErrors]) errors.flush();
        return null;
      case "click":
      case "input":
      case "page": {
        // It may be gone by now
        const known = this.#uses.get(message.id);
        const does = known?.use === message.type ? known.does : undefined;
        if (does) this.#call(() => does(message.type === "input" ? message.text : message.type === "page" ? message.offset : known?.ofChoice ? message.id : undefined));
        else if (message.type === "click") this.#call(() => this.#given.clicked?.(message.id));
        break;
      }
      case "handed":
        this.#call(() => this.#given.handed?.(message.data));
        break;
      case "state":
      case "now":
        this.#state = message;
        break;
      default:
        return null;
    }
    return this.#state ? this.#drawing(this.#state) : null;
  }

  /** Calls the plugin. An error of its goes into its log, also one that comes later, of a function that is async. */
  #call(work: () => unknown): void {
    try {
      const given = work();
      if (given instanceof Promise) given.catch((error: unknown) => this.#errors.met(error));
    } catch (error) {
      this.#errors.met(error);
    }
  }

  #drawing(state: State): Draw {
    const { draw, webPanel, overview } = this.#given;
    const message: Draw = { type: "draw", shapes: [], panel: [], data: null };
    let failed: unknown[] = [];
    this.#uses = new Map();
    try {
      const { shapes, parts, explains, uses } = collected(draw ? draw(state) : [], "draw");
      Object.assign(message, { shapes, panel: parts }, explains.length > 0 ? { explains } : {});
      this.#uses = uses;
    } catch (error) {
      this.#errors.met(error);
      failed = [errorRow(error)];
      message.panel = failed as Draw["panel"];
    }
    /** A list for web pages. An error in it stands in its place, and leaves the rest of the drawing as it is. */
    const list = (name: "web_panel" | "overview", from: string, gives: () => unknown, errors: Errors): void => {
      try {
        const given = gives();
        if (given === null || given === undefined) return;
        const { parts, uses } = partsOf(given, from);
        this.#uses = joined(this.#uses, uses, name === "overview");
        message[name] = parts;
      } catch (error) {
        errors.met(error);
        message[name] = [errorRow(error)];
      }
    };
    if (webPanel) list("web_panel", "webPanel", () => webPanel(state), this.#pageErrors);
    // After an error in `draw` the card would show old figures as if they were current
    if (overview && failed.length > 0) message.overview = failed as Draw["overview"];
    else if (overview) list("overview", "overview", () => overview(state), this.#cardErrors);
    this.#call(() => { message.data = this.#data(); });
    return message;
  }

  #data(): unknown {
    const { data, report } = this.#given;
    const given = plain(data?.() ?? null, "data");
    const reported = plain(report?.() ?? null, "report");
    if (reported === null) return given;
    if (given !== null && (typeof given !== "object" || Array.isArray(given))) throw new TypeError("a plugin with a report needs an object as its data");
    return { ...given, report: reported };
  }
}
