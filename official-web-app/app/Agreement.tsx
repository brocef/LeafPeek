import type { ReactNode } from "react";

/** The text of the terms or of the Privacy Policy, as it stands in a file of its own (terms/official.tsx, privacy/official.tsx): what comes before the first part, and the parts in order.
 * A title carries its own number, if the text numbers its parts. */
export type Text = { above: ReactNode; parts: { title: string; body: ReactNode }[] };

/** What such a text gets from outside, since it is not a part of its words: whom to write to, and what looks into the browser and deletes there (privacy/DataHere.tsx). */
export type Given = { contact: ReactNode; dataHere: ReactNode };

/** A text for each number that shared/agreement.ts has. */
export type Texts = Record<number, (given: Given) => Text>;

/** Such a text as a page shows it, with a list of its parts on top. The part that stands third is at `#section-3`. The number in the HTML tells `npm run site -- deploy` that it is the right text
 * (scripts/site/ask.ts). */
export const Agreement = ({ text: { above, parts }, number }: { text: Text; number: number }) => (
  <>
    {above}
    <nav aria-label="Contents" data-version={number}><ul>{parts.map(({ title }, index) => <li key={title}><a href={`#section-${index + 1}`}>{title}</a></li>)}</ul></nav>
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
