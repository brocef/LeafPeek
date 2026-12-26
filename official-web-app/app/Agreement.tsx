import type { ReactNode } from "react";

/** The text of the terms or of the privacy notice, as it stands in a file of its own (terms/official.tsx, privacy/official.tsx): what comes before the first part, and the parts in order.
 * A title carries its own number, if the text numbers its parts. */
export type Text = { above: ReactNode; parts: { title: string; body: ReactNode }[] };

/** Such a text as a page shows it, with a list of its parts on top. The part that stands third is at `#section-3`. */
export const Agreement = ({ text: { above, parts } }: { text: Text }) => (
  <>
    {above}
    <nav aria-label="Contents"><ul>{parts.map(({ title }, index) => <li key={title}><a href={`#section-${index + 1}`}>{title}</a></li>)}</ul></nav>
    {parts.map(({ title, body }, index) => <section key={title} className="site-text-part" id={`section-${index + 1}`}><h2>{title}</h2>{body}</section>)}
  </>
);

/** A table in such a text. In a narrow window each row becomes a block, in which every cell says which column it is of (site.css). A table that is drawn so is none to a screen reader any more, hence the
 * roles. */
export const Table = ({ heads, rows }: { heads: string[]; rows: ReactNode[][] }) => (
  <div className="lp-table site-table">
    <table role="table">
      <thead role="rowgroup"><tr role="row">{heads.map((head) => <th key={head} role="columnheader">{head}</th>)}</tr></thead>
      <tbody role="rowgroup">{rows.map((cells, row) => <tr key={row} role="row">{cells.map((cell, column) => <td key={column} role="cell" data-head={heads[column]}>{cell}</td>)}</tr>)}</tbody>
    </table>
  </div>
);
