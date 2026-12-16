// Each part with every field filled in (leafpeek/host/ui_parts.py, `read_part` to `_read_input`). A part it cannot read becomes
// the "Needs a newer LeafPeek" notice; nothing here throws out of `readPart`.
import { b, choice, colour, dicts, isDict, n, s, whole, type Dict, type Json } from "./basics.js";
import { readPieces, readValue } from "./values.js";
import { MARKS, TONES, type PartType, type ReadChart, type ReadPart, type ReadTableRow } from "./types.js";

export const PARTS: readonly PartType[] = ["row", "pairs", "stat", "progress", "notice", "table", "section", "chart", "chips", "input"];
/** Levels of parts: a section's parts are the second, their sections' parts the third. */
export const DEEPEST = 3;
const SERIES_STYLES = ["line", "dots"] as const;
const CHART_KINDS = ["price", "number"] as const;

/** What a part the reader cannot read becomes. */
export function unknownPart(): ReadPart {
  return { type: "notice", tone: "unknown", text: "Needs a newer LeafPeek" };
}

class Unreadable extends Error {}

function need(value: Json): string {
  if (typeof value !== "string") throw new Unreadable("a text it needs");
  return value;
}

function readParts(value: Json, depth: number): ReadPart[] {
  return Array.isArray(value) ? value.map((part) => readPart(part, depth)) : [];
}

type Found = Record<string, unknown>;

function readRow(part: Dict): Found {
  if (!Array.isArray(part.pieces)) throw new Unreadable("no pieces");
  const found: Found = { pieces: readPieces(part.pieces), mono: b(part.mono), mark: choice(part.mark, MARKS, "auto"), colour: colour(part.colour) };
  if (part.wrap === true) found.wrap = true; // given only when asked for, so a reader that does not know `wrap` reads the same view
  return found;
}

function readPairs(part: Dict): Found {
  if (!Array.isArray(part.pairs)) throw new Unreadable("no pairs");
  return {
    pairs: dicts(part.pairs).filter((pair) => typeof pair.label === "string")
      .map((pair) => ({ label: pair.label as string, value: readValue(pair.value) })),
  };
}

function readStat(part: Dict): Found {
  return { label: need(part.label), value: readValue(part.value) };
}

function readProgress(part: Dict): Found {
  const fraction = n(part.fraction);
  return { label: need(part.label), fraction: fraction !== null && 0 <= fraction && fraction <= 1 ? fraction : null, text: s(part.text) };
}

function readNotice(part: Dict): Found {
  return { text: need(part.text) };
}

function readTable(part: Dict, depth: number): Found {
  const given = part.columns;
  if (!Array.isArray(given) || !Array.isArray(part.rows) || given.length === 0) throw new Unreadable("no columns or rows");
  const columns = given.map((column) => (typeof column === "string" ? column : ""));
  const rows: ReadTableRow[] = [];
  for (const row of dicts(part.rows)) {
    if (!Array.isArray(row.cells)) continue;
    const cells = row.cells.slice(0, columns.length).map(readValue);
    while (cells.length < columns.length) cells.push(readValue(""));
    rows.push({ cells, id: s(row.id), detail: readParts(row.detail, depth + 1), tone: choice(row.tone, TONES, "neutral") });
  }
  const sortGiven = part.sort;
  const column = isDict(sortGiven) ? sortGiven.column : null;
  const sort = isDict(sortGiven) && whole(column) && 0 <= column && column < columns.length
    ? { column, descending: b(sortGiven.descending) } : null;
  const tableId = s(part.id);
  const total = n(part.total);
  const offset = n(part.offset);
  const paged = tableId !== null && whole(total) && whole(offset) && 0 <= offset && rows.length <= total
    && offset + rows.length <= total;
  return {
    title: s(part.title), columns, rows, sort, empty: s(part.empty),
    id: paged ? tableId : null, total: paged ? total : null, offset: paged ? offset : null,
  };
}

function readSection(part: Dict, depth: number): Found {
  if (!Array.isArray(part.parts)) throw new Unreadable("no parts");
  return { title: need(part.title), parts: readParts(part.parts, depth + 1), folded: b(part.folded) };
}

function points<T extends number[]>(value: Json, size: number): T[] {
  if (!Array.isArray(value)) return [];
  return value.filter((point): point is T => Array.isArray(point) && point.length === size && point.every((x) => n(x) !== null)
    && (size < 3 || point[1] <= point[2])).map((point) => [...point] as T);
}

function readChart(part: Dict): Found {
  if (!Array.isArray(part.series)) throw new Unreadable("no series");
  const series: ReadChart["series"] = dicts(part.series).filter((one) => typeof one.name === "string").map((one) => ({
    name: one.name as string, points: points<[number, number]>(one.points, 2), style: choice(one.style, SERIES_STYLES, "line"),
    tone: choice(one.tone, TONES, "neutral"), mark: choice(one.mark, MARKS, "auto"),
  }));
  const bandGiven = part.band;
  const band = isDict(bandGiven) && typeof bandGiven.name === "string"
    ? { name: bandGiven.name, points: points<[number, number, number]>(bandGiven.points, 3) } : null;
  const references = dicts(part.references).filter((r) => typeof r.name === "string" && n(r.value) !== null)
    .map((r) => ({ name: r.name as string, value: r.value as number, tone: choice(r.tone, TONES, "neutral") }));
  const ranges = dicts(part.ranges)
    .filter((r) => typeof r.text === "string" && (r.seconds === undefined || r.seconds === null || (n(r.seconds) ?? 0) > 0))
    .map((r) => ({ text: r.text as string, seconds: n(r.seconds) }));
  const chosen = part.range;
  const clipGiven = part.clip;
  let clip: ReadChart["clip"] = null;
  if (isDict(clipGiven)) {
    const low = n(clipGiven.low);
    const high = n(clipGiven.high);
    clip = (low === null && high === null) || (low !== null && high !== null && low > high) ? null : { low, high };
  }
  return {
    title: s(part.title), kind: choice(part.kind, CHART_KINDS, "number"), unit: s(part.unit), series, band, references, ranges,
    range: whole(chosen) && 0 <= chosen && chosen < Math.max(ranges.length, 1) ? chosen : 0,
    end: n(part.end), empty: s(part.empty), clip,
  };
}

function readChips(part: Dict): Found {
  if (!Array.isArray(part.choices)) throw new Unreadable("no choices");
  const choices = dicts(part.choices).filter((c) => typeof c.id === "string" && typeof c.text === "string")
    .map((c) => ({ id: c.id as string, text: c.text as string, count: n(c.count) }));
  const chosen = part.chosen;
  return { choices, chosen: typeof chosen === "string" && choices.some((c) => c.id === chosen) ? chosen : null };
}

function readInput(part: Dict): Found {
  return { id: need(part.id), button: need(part.button), placeholder: s(part.placeholder), value: s(part.value) };
}

const READERS: Record<PartType, (part: Dict, depth: number) => Found> = {
  row: readRow, pairs: readPairs, stat: readStat, progress: readProgress, notice: readNotice, table: readTable,
  section: readSection, chart: readChart, chips: readChips, input: readInput,
};

/** A part with every field filled in; the "Needs a newer LeafPeek" notice for one it cannot read. Never throws. */
export function readPart(part: Json, depth = 1): ReadPart {
  if (!isDict(part) || typeof part.type !== "string" || !(PARTS as readonly string[]).includes(part.type) || depth > DEEPEST) {
    return unknownPart();
  }
  const type = part.type as PartType;
  let found: Found;
  try {
    found = READERS[type](part, depth);
  } catch {
    return unknownPart(); // a field it needs is missing or cannot be read
  }
  // A missing tone is the part's default (info for a notice); one it does not know is neutral.
  const tone = Object.hasOwn(part, "tone") ? choice(part.tone, TONES, "neutral") : type === "notice" ? "info" : "neutral";
  return { type, tone, ...found } as ReadPart;
}
