"use client";
// Draws one plugin's read parts. keys.ts finds each part of the last view again in the next one, so what it keeps (open rows, a
// sort, a chosen range, typed text) survives the 5 views a second, and a button drawn again is the same element.
import type { ReactNode } from "react";
import type { ReadPart } from "../read/types.js";
import { Chart } from "./Chart.js";
import { Chips } from "./Chips.js";
import { PartsContext, type Send } from "./context.js";
import { Input } from "./Input.js";
import { keyParts, useKept } from "./keys.js";
import { Notice } from "./Notice.js";
import { Pairs } from "./Pairs.js";
import { Progress } from "./Progress.js";
import { Row } from "./Row.js";
import { Section } from "./Section.js";
import { Stat } from "./Stat.js";
import { Table } from "./Table.js";

/** How each type of part is drawn. */
const DRAWN: Record<ReadPart["type"], (part: any) => ReactNode> = {
  row: (part) => <Row part={part} />,
  pairs: (part) => <Pairs part={part} />,
  stat: (part) => <Stat part={part} />,
  progress: (part) => <Progress part={part} />,
  notice: (part) => <Notice part={part} />,
  section: (part) => <Section part={part} />,
  chips: (part) => <Chips part={part} />,
  input: (part) => <Input part={part} />,
  table: (part) => <Table part={part} />,
  chart: (part) => <Chart part={part} />,
};

/** One part in its place. */
export function Part({ part }: { part: ReadPart }) {
  return <div className={`lp-part lp-part-${part.type}`}>{DRAWN[part.type](part)}</div>;
}

/** Parts in order, inside a plugin's PartsContext (a section's parts, a table row's detail). */
export function PartList({ parts }: { parts: ReadPart[] }) {
  const { keys } = useKept(parts, keyParts);
  return <>{parts.map((part, place) => <Part key={keys[place]} part={part} />)}</>;
}

export interface PartsProps {
  /** The plugin whose parts these are; every message it sends names it. */
  plugin: string;
  /** Its read parts: from `read(view.plugins[plugin])`, on a page of its own `web_panel ?? panel`, on an overview of many plugins `overview` where it is given, and elsewhere `panel`. */
  parts: ReadPart[];
  /** How to send, or null (or left out) while nothing can be sent: every control that sends is then disabled. */
  send?: Send | null;
}

export function Parts({ plugin, parts, send = null }: PartsProps) {
  return (
    <PartsContext.Provider value={{ plugin, send }}>
      <div className="lp-parts">
        <PartList parts={parts} />
      </div>
    </PartsContext.Provider>
  );
}
