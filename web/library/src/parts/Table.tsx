"use client";
// A table. An unpaged one sorts by a click on a header; a paged one (id, total, offset) is never re-sorted here and has a pager
// that sends `page`. A row with an id sends `click`; a row with detail unfolds it under itself and folds it on a second click.
// Open rows, the sort and the largest page seen are kept across views. A toned row draws its tone's mark once, before its first
// cell, and each cell with no tone of its own in the row's tone. The table's own tone is shown on its title, or, where it has none,
// on the column titles. While the page has items' icons, every row of a column with an item keeps a place for one before the name
// and its marks.
import { useContext, useRef, useState, type KeyboardEvent } from "react";
import { LookContext } from "../look/LookContext.js";
import type { ReadTable, ReadTableRow } from "../read/types.js";
import { useSender } from "./context.js";
import { useAskFor, useItemIcons } from "./icons.js";
import { ItemIcon } from "./ItemIcon.js";
import { PartList } from "./Parts.js";
import { clickedSort, earlierOffset, hasLater, laterOffset, pageSize, pagerText, sortRows, usableSort, type Sort } from "./table-order.js";
import { inPartTone, markOf, toneClasses } from "./tone.js";
import { Heading } from "./Toned.js";
import { Value } from "./Value.js";

function rowKey(row: ReadTableRow, place: number): string {
  return row.id !== null ? `id:${row.id}` : `place:${place}`;
}

/** The items a table's rows name, and the columns they are in. */
function itemsOf(rows: ReadTableRow[]): { items: Set<number>; columns: Set<number> } {
  const items = new Set<number>();
  const columns = new Set<number>();
  for (const { cells } of rows) {
    cells.forEach(({ item }, column) => {
      if (item === undefined) return;
      items.add(item);
      columns.add(column);
    });
  }
  return { items, columns };
}

export function Table({ part }: { part: ReadTable }) {
  const send = useSender();
  const look = useContext(LookContext);
  const paged = part.id !== null && part.total !== null && part.offset !== null;
  const [chosen, setChosen] = useState<Sort | null>(null);
  const [open, setOpen] = useState<ReadonlySet<string>>(() => new Set());
  const mostSeen = useRef(0);
  mostSeen.current = pageSize(mostSeen.current, part.rows.length);
  const sort = usableSort(chosen, part.sort, part.columns.length);
  const keyed = part.rows.map((row, place) => ({ row, key: rowKey(row, place) }));
  const shown = paged || sort === null ? keyed
    : sortRows(part.rows, sort).map((row) => keyed.find((entry) => entry.row === row)!);

  const { items, columns: withItems } = itemsOf(part.rows);
  const pictured = useItemIcons().versions !== null && withItems.size > 0;
  useAskFor(items);

  const toggle = (key: string) => setOpen((now) => {
    const next = new Set(now);
    if (next.has(key)) next.delete(key);
    else next.add(key);
    return next;
  });

  const act = (row: ReadTableRow, key: string) => {
    if (row.detail.length > 0) toggle(key);
    if (row.id !== null) send?.({ type: "click", id: row.id });
  };

  const header = (title: string, index: number) => {
    const column = <Heading tone={part.title === null ? part.tone : "neutral"} sign={index === 0}>{title}</Heading>;
    const sorted = sort !== null && sort.column === index;
    const ariaSort = sorted ? (sort.descending ? "descending" : "ascending") : undefined;
    const arrow = sorted ? (sort.descending ? " ▼" : " ▲") : "";
    if (paged) return <th key={index} scope="col" aria-sort={ariaSort}>{column}{arrow}</th>;
    return (
      <th key={index} scope="col" aria-sort={ariaSort}>
        <button type="button" className="lp-sort" onClick={() => setChosen(clickedSort(sort, index))}>{column}{arrow}</button>
      </th>
    );
  };

  const body = shown.flatMap(({ row, key }) => {
    const unfolds = row.detail.length > 0;
    const sends = row.id !== null;
    const usable = unfolds || (sends && send !== null);
    const isOpen = unfolds && open.has(key);
    const mark = markOf(look, row.tone, "auto");
    const classes = ["lp-table-row", toneClasses(row.tone), sends || unfolds ? "lp-clickable" : "", isOpen ? "lp-open" : "",
      pictured ? "lp-pictured" : ""];
    const keys = (event: KeyboardEvent) => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        act(row, key);
      }
    };
    const drawn = [
      <tr key={key} className={classes.filter(Boolean).join(" ")} tabIndex={usable ? 0 : undefined}
        aria-expanded={unfolds ? isOpen : undefined} aria-disabled={(sends || unfolds) && !usable ? true : undefined}
        onClick={usable ? () => act(row, key) : undefined} onKeyDown={usable ? keys : undefined}>
        {row.cells.map((cell, index) => {
          const value = (
            <>
              {index === 0 && mark && <span className="lp-mark lp-row-mark">{mark}</span>}
              <Value value={inPartTone(cell, row.tone, false)} />
            </>
          );
          if (!pictured || !withItems.has(index)) return <td key={index}>{value}</td>;
          return (
            <td key={index}>
              <div className="lp-item" title={cell.hint ?? undefined}><ItemIcon item={cell.item} /><div>{value}</div></div>
            </td>
          );
        })}
      </tr>,
    ];
    if (isOpen) {
      drawn.push(
        <tr key={`${key}:detail`} className="lp-detail">
          <td colSpan={part.columns.length}><PartList parts={row.detail} /></td>
        </tr>,
      );
    }
    return drawn;
  });

  let pager = null;
  if (paged) {
    const size = mostSeen.current;
    const offset = part.offset as number;
    const total = part.total as number;
    pager = (
      <div className="lp-pager">
        <span className="lp-pager-text">{pagerText(offset, part.rows.length, total)}</span>
        <button type="button" className="lp-button" disabled={!send || offset === 0}
          onClick={() => send?.({ type: "page", id: part.id, offset: earlierOffset(offset, size) })}>Earlier</button>
        <button type="button" className="lp-button" disabled={!send || !hasLater(offset, part.rows.length, total)}
          onClick={() => send?.({ type: "page", id: part.id, offset: laterOffset(offset, part.rows.length) })}>Later</button>
      </div>
    );
  }

  return (
    <div className="lp-table">
      {part.title !== null && <div className="lp-table-title"><Heading tone={part.tone}>{part.title}</Heading></div>}
      <table>
        <thead><tr>{part.columns.map(header)}</tr></thead>
        <tbody>{body}</tbody>
      </table>
      {part.rows.length === 0 && part.empty !== null && <div className="lp-empty">{part.empty}</div>}
      {pager}
    </div>
  );
}
