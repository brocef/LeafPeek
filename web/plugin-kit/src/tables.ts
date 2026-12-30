// The game's tables: the files of leafpeek/tables/ that belong to each. What runs a plugin hands them over as text, and only those that the manifest names under `tables`.
import { type EquipmentTable, equipmentTable } from "./equipment.js";
import { type ItemsTable, type Named, itemsTable, namedItems } from "./items.js";
import { type MapsTable, mapsTable } from "./maps.js";
import { noSuch } from "./words.js";

const FILES = {
  items: ["items.json", "shared-icons.json", "pictures.json"],
  equipment: ["equipment.json", "items.json"], // what is known of a name that several items have
  maps: ["maps.json"],
} as const;

/** What a manifest can name under `tables`. */
export type TableName = keyof typeof FILES;

/** @internal */
export const TABLES: readonly string[] = Object.keys(FILES);

/** The texts of the tables' files, by their names in `leafpeek/tables/`. `tableTexts` makes them. */
export type TableTexts = Readonly<Record<string, string>>;

/** The texts of the files for these tables, for what runs a plugin and for tests. `read` gives the text of one file, such as "items.json". */
export function tableTexts(names: readonly string[], read: (file: string) => string): TableTexts {
  const wrong = names.find((name) => !Object.hasOwn(FILES, name));
  if (wrong !== undefined) throw new Error(noSuch("table", wrong, TABLES, true));
  const files = new Set(names.flatMap((name) => FILES[name as TableName]));
  return Object.fromEntries([...files].map((file) => [file, read(file)]));
}

/** Of these texts those that a manifest with these tables gets, as LeafPeek hands them over. The same object where that is all of them. @internal */
export function textsFor(names: readonly string[], texts: TableTexts = {}): TableTexts {
  const its = tableTexts(names, (file) => {
    if (texts[file] === undefined) throw new Error(`the manifest names tables: [${names.join(", ")}], and a test hands them over itself: play(plugin, messages, { tables: tableTexts([…], …) }) lacks ${file}`);
    return texts[file];
  });
  return Object.keys(its).length === Object.keys(texts).length ? texts : its;
}

/** The tables of these texts. Each is read when it is first used. @internal */
export class Tables {
  readonly #texts: TableTexts;
  #named: Named | undefined;
  #items: ItemsTable | undefined;
  #equipment: EquipmentTable | undefined;
  #maps: MapsTable | undefined;

  constructor(texts: TableTexts) {
    this.#texts = texts;
  }

  get items(): ItemsTable {
    return (this.#items ??= itemsTable(this.#itemsAlone("items"), this.#text("items", "shared-icons.json"), this.#text("items", "pictures.json")));
  }

  get equipment(): EquipmentTable {
    return (this.#equipment ??= equipmentTable(this.#text("equipment", "equipment.json"), this.#itemsAlone("equipment")));
  }

  get maps(): MapsTable {
    return (this.#maps ??= mapsTable(this.#text("maps", "maps.json")));
  }

  #itemsAlone(table: TableName): Named {
    return (this.#named ??= namedItems(this.#text(table, "items.json")));
  }

  #text(table: TableName, file: string): string {
    const text = this.#texts[file];
    if (text === undefined) throw new Error(`leafpeek.${table} needs the table: name it in the manifest, as in "tables: [${table}]"`);
    return text;
  }
}

const made = new WeakMap<TableTexts, Tables>();

/** The same tables for the same texts, since a test starts a plugin many times. @internal */
export function tablesOf(texts: TableTexts = {}): Tables {
  const tables = made.get(texts) ?? new Tables(texts);
  made.set(texts, tables);
  return tables;
}
