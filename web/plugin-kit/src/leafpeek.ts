import type { Clock } from "./clock.js";
import type { Drawn, DrawnPart, ListOf, Room } from "./drawn.js";
import type { Limits } from "./elements.js";
import type { Event, Settings, State } from "./messages.js";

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
  /** Whatever JSON can hold, for pages and programs that want more than the panel. Asked at each drawing, before `draw`. */
  data(gives: () => unknown): void;
  /** What a report of LeafPeek's development mode keeps of the plugin: fixed words, numbers and yes or no, never a name read from the game. Asked in that mode alone, after `draw`. */
  report(gives: () => unknown): void;

  /** The plugin's own settings. It stays the same object, and always holds them as they are now. */
  readonly settings: Settings;
  /** Called after the player changed a setting. Who reads `settings` where it is used does not need it. */
  settingsChanged(does: (settings: Settings) => void): void;
  /** Called with what the page hands the plugin to show. It may come from strangers: look at everything in it before you use it. */
  handed(does: (data: unknown) => void): void;
  /** Called for a click on something that is drawn now, and has an `id` and no `action`. */
  clicked(does: (id: string) => void): void;
  /** Called when the plugin ends. There are 2 seconds to save something; a promise that it gives is waited for. */
  end(does: () => void | Promise<void>): void;

  /** Whether the plugin runs in a web page or, for development, in a program on the computer. */
  readonly where: "page" | "program";
  readonly clock: Clock;
  /** LeafPeek's version, such as "0.5.0". */
  readonly version: string | null;
  /** How much of the limits these parts and shapes take. */
  room(drawn: ListOf<Drawn>): Room;
  /** The limits of what a plugin can draw, by the names of the guide's table, which `room` has too. */
  readonly limits: Readonly<Limits>;
  /** Writes a line into the plugin's log. Never write a name or a text of another player there. */
  log(text: string): void;
}

/** What a plugin's file gives as its `default`. It is called once, when the plugin starts. */
export type Plugin = (leafpeek: LeafPeek) => void;
