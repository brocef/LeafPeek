// Every map of the game. The rules are those of rust/reader/src/tables/maps.rs.
import { RECORDS } from "./fields.js";
import { straight } from "./items.js";
import { aWhole } from "./words.js";

export interface MapRecord {
  readonly id: number;
  readonly name: string;
  /** The minimap shows the street above the name. */
  readonly street: string;
  /** "Victoria Island", "Maple Island", "Other", "Event" or "Dev". */
  readonly region: string;
  readonly town: boolean;
}

export interface MapsTable {
  byId(id: number): MapRecord | null;
  /** Every map with this street and name, as the minimap shows them. Some have the same, such as those of Hidden Street. */
  titled(street: string, name: string): readonly MapRecord[];
}

/** @internal */
export function mapsTable(text: string): MapsTable {
  const byId = new Map<number, MapRecord>(), byTitle = new Map<string, MapRecord[]>();
  const titleOf = (street: string, name: string): string => `${straight(street)}\n${straight(name)}`;
  for (const { id, name, street, region, town } of (JSON.parse(text) as { maps: MapRecord[] }).maps) {
    const map: MapRecord = Object.freeze(RECORDS.map.alone({ id, name, street, region, town }));
    byId.set(id, map);
    byTitle.set(titleOf(street, name), [...(byTitle.get(titleOf(street, name)) ?? []), map]);
  }
  return Object.freeze<MapsTable>({ byId: (id) => byId.get(aWhole(id, "the ID that maps.byId takes")) ?? null, titled: (street, name) => [...(byTitle.get(titleOf(street, name)) ?? [])] });
}
