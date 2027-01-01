// The manifest: the comment with which a plugin's file begins (docs/plugins.md, "With the kit").

/** The number of the kit's contract, as `kit` in a manifest names it. It grows only when something is taken away or changes its meaning, and not when something is added. */
export const KIT = 1;

/** The names that Windows takes for devices, also with an ending. @internal */
export const OF_WINDOWS = /^(con|prn|aux|nul|(com|lpt)[1-9])$/;

/** How many bytes a plugin's file may have. */
export const LONGEST_FILE = 2_000_000;

/** What the kit has to know of a manifest, as LeafPeek's core read it. */
export interface Manifest {
  /** The kinds of events that the plugin gets. */
  events: readonly string[];
  /** The panels that it reads. */
  reads: readonly string[] | "all";
  /** The settings with `local: true`, which a plugin has only in local development. With them the kit can say why one is missing in a page. */
  localSettings?: readonly string[];
  /** Whether it says that the plugin keeps a database. Missing where whoever runs the plugin does not hand it on: there are no databases there yet. */
  database?: boolean;
}

/** The text of the manifest, or null where the file does not begin with one. LeafPeek alone checks what it says, before any of the plugin's code runs. */
export function manifestOf(file: string): string | null {
  // An editor may have put an invisible sign first, or empty lines
  return /^\uFEFF?\s*\/\*[ \t]*leafpeek-plugin[ \t]*\r?\n([\s\S]*?)\*\//.exec(file)?.[1] ?? null;
}

/** Whether a plugin with these events is told of this kind. "value_changed:map" is a part of "value_changed", and somebody who named only the part is told of that part. @internal */
export function isTold(events: readonly string[], kind: string): boolean {
  const [of] = kind.split(":");
  return events.some((named) => named === kind || (of === "value_changed" && (named === of || (kind === of && named.startsWith(`${of}:`)))));
}

/** The panels among these that the manifest does not name. @internal */
export const notNamed = (panels: readonly string[], { reads }: Manifest): string[] => (reads === "all" ? [] : panels.filter((panel) => !reads.includes(panel)));
