import type { Clock } from "./clock.js";
import type { Drawn, DrawnPart, ListOf, Room } from "./drawn.js";
import type { Limits } from "./elements.js";
import type { EquipmentTable } from "./equipment.js";
import type { PluginDatabases } from "./own-database.js";
import type { PluginFiles } from "./own-files.js";
import type { Formats } from "./format.js";
import type { Helpers } from "./helpers/index.js";
import type { ItemsTable } from "./items.js";
import type { LOOK } from "./look.js";
import type { MapsTable } from "./maps.js";
import type { EventKind } from "./events.js";
import type { Event, Settings, State } from "./messages.js";

/** What a plugin uses of LeafPeek. Give it your functions while the plugin's own function runs, or until the promise that it gives is kept, and not later; each of `draw`, `webPanel` and the like takes one. */
export interface LeafPeek {
  /**
   * Calls the function at each event of this kind, such as "exp_received". `Events` says what the `data` of each hold. The manifest has to name the kind under `events`.
   *
   * "value_changed:map" is for the change of one value: it is called only when that value is another one than before.
   */
  on<Kind extends EventKind>(kind: Kind, does: (event: Event<Kind>) => void): void;
  /** What the plugin shows: parts of its panel, and shapes on the game. Asked several times a second, and after each click. */
  draw(gives: (state: State) => ListOf<Drawn>): void;
  /** What web pages show in place of the panel. null while they shall show the panel. */
  webPanel(gives: (state: State) => ListOf<DrawnPart> | null | undefined): void;
  /** What the plugin's card on the Overview shows. null for the first parts of the panel. */
  overview(gives: (state: State) => ListOf<DrawnPart> | null | undefined): void;
  /** Whatever JSON can hold, for pages and programs that want more than the panel. Asked at each drawing, before `draw`, and with the same state. */
  data(gives: (state: State) => unknown): void;
  /** What a report of LeafPeek's development mode keeps of the plugin: fixed words, numbers and yes or no, never a name read from the game. null for nothing. Asked in that mode alone, after `draw`. */
  report(gives: () => unknown): void;

  /** The plugin's own settings. It stays the same object, and always holds them as they are now. A name that the manifest does not declare is an error. */
  readonly settings: Settings;
  /** Called after the player changed a setting. Who reads `settings` where it is used does not need it. */
  settingsChanged(does: (settings: Settings) => void): void;
  /** Called with what the page hands the plugin to show. It may come from strangers: look at everything in it before you use it. */
  handed(does: (data: unknown) => void): void;
  /** Called for a click on something that is drawn now, and has an `id` and no `action`. */
  clicked(does: (id: string) => void): void;
  /** The plugin's own few files, which are still there the next time. */
  readonly files: PluginFiles;
  /** A database of the plugin's own, for many records. The manifest has to say `database: true`. */
  readonly database: PluginDatabases;
  /** Called when the plugin ends. A promise that it gives is waited for, and so are files that are still being written and changes of a database, 2 seconds at most. It is a last chance and no promise: when the tab closes, the browser may stop everything at once. So save as you go. */
  end(does: () => void | Promise<void>): void;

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
  /** Answers to questions that many plugins have, such as how much EXP an hour brings, or which rows of a shop the mouse covers. */
  readonly helpers: Helpers;
  /** Writes numbers, prices and times as LeafPeek does, for a text that holds one. */
  readonly format: Formats;
  /** The colours of LeafPeek's look, for a shape with a colour of its own. A part takes a `tone`, and needs none of these. */
  readonly look: typeof LOOK;

  /** How much of the limits these parts and shapes take. */
  room(drawn: ListOf<Drawn>): Room;
  /** The limits of what a plugin can draw, by the names of the guide's table, which `room` has too. */
  readonly limits: Readonly<Limits>;
  /** Writes a line into the plugin's log. Never write a name or a text of another player there. */
  log(text: string): void;
}

/**
 * What a plugin's file gives as its `default`. It is called once, when the plugin starts.
 *
 * It may be `async`, such as to read its files first. LeafPeek waits for it, 10 seconds at most (60 with `database: true`), and meanwhile tells the plugin of no event and asks it for no drawing. What happened meanwhile comes afterwards.
 */
export type Plugin = (leafpeek: LeafPeek) => void | Promise<void>;
