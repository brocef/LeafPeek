// A table's order and pager, kept apart from drawing so they are tested alone. Sorting: numbers, prices (a range by its low
// end) and times by their figure, before every other value, which sorts by the text shown; empty cells last; equal values
// keep the order sent.
import { numberText } from "../read/formats.js";
import type { ReadTableRow, ReadValue } from "../read/types.js";

export interface Sort {
  column: number;
  descending: boolean;
}

const FIGURE = 0;
const TEXT = 1;
const EMPTY = 2;

/** What a cell sorts by: its group (a figure, text, or empty) and its figure or text. */
export function sortKey(value: ReadValue): { group: number; figure: number; text: string } {
  const figure = value.number ?? value.price ?? value.price_range?.[0] ?? value.time;
  if (figure !== null) return { group: FIGURE, figure, text: "" };
  const text = value.button?.text ?? value.text ?? "";
  return text === "" ? { group: EMPTY, figure: 0, text } : { group: TEXT, figure: 0, text };
}

/** Compares two cells: groups in their order whichever way the sort goes; within a group, smallest first unless descending. */
export function compareCells(a: ReadValue, b: ReadValue, descending = false): number {
  const left = sortKey(a);
  const right = sortKey(b);
  if (left.group !== right.group) return left.group - right.group;
  const found = left.group === FIGURE ? Math.sign(left.figure - right.figure) : left.group === TEXT ? left.text.localeCompare(right.text) : 0;
  return descending ? -found : found;
}

/** The rows in the order a sort gives; equal values keep the order sent. A copy: the rows given are not changed. */
export function sortRows(rows: ReadTableRow[], sort: Sort | null): ReadTableRow[] {
  if (sort === null) return rows;
  return rows.map((row, place) => ({ row, place }))
    .sort((a, b) => compareCells(a.row.cells[sort.column], b.row.cells[sort.column], sort.descending) || a.place - b.place)
    .map(({ row }) => row);
}

/** The sort after a click on a header: that column smallest first, or the other way on a second click. */
export function clickedSort(sort: Sort | null, column: number): Sort {
  return sort !== null && sort.column === column ? { column, descending: !sort.descending } : { column, descending: false };
}

/** "51–100 of 1,240": the first row shown, the last, and the total, with separators. */
export function pagerText(offset: number, shown: number, total: number): string {
  if (shown === 0) return `0 of ${numberText(total)}`;
  return `${numberText(offset + 1)}–${numberText(offset + shown)} of ${numberText(total)}`;
}

/** The offset Earlier sends: back one page, never below 0. */
export function earlierOffset(offset: number, pageSize: number): number {
  return Math.max(0, offset - pageSize);
}

/** The offset Later sends: just after the last row shown. On a full page that is one page on; after a page shorter than the
 * largest seen (the plugin's total or page shrank), it is the first row not yet shown, never one past the total. */
export function laterOffset(offset: number, shown: number): number {
  return offset + shown;
}

/** Whether Later can ask for more: rows were sent, and the last shown is before the total. */
export function hasLater(offset: number, shown: number, total: number): boolean {
  return shown > 0 && offset + shown < total;
}

/** The sort the player chose, while the table still has its column; else the sort the plugin sent. */
export function usableSort(chosen: Sort | null, sent: Sort | null, columns: number): Sort | null {
  return chosen !== null && chosen.column < columns ? chosen : sent;
}

/** The page size: the most rows the table has been sent with since it was first drawn, so a short last page does not
 * shorten Earlier's step. */
export function pageSize(mostSeen: number, shown: number): number {
  return Math.max(mostSeen, shown);
}
