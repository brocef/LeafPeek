// The files of leafpeek/tables/ that belong to each table that a plugin can ask for. The plugin kit takes them from here.
export const TABLE_FILES = {
  items: ["items.json", "shared-icons.json", "pictures.json"],
  equipment: ["equipment.json", "items.json"], // what is known of a name that several items have
  maps: ["maps.json"],
} as const;

/** What a manifest can name under `tables`. */
export type TableName = keyof typeof TABLE_FILES;

/** Each file once. */
export const filesOf = (names: readonly TableName[]): string[] => [...new Set(names.flatMap((name) => TABLE_FILES[name]))];
