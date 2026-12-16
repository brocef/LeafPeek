// A figure tile: the label, the figure, and the value's unit and note.
import type { ReadStat } from "../read/types.js";
import { Value } from "./Value.js";

export function Stat({ part }: { part: ReadStat }) {
  return (
    <div className="lp-stat">
      <div className="lp-stat-label">{part.label}</div>
      <div className="lp-stat-figure"><Value value={part.value} /></div>
    </div>
  );
}
