// A figure tile: the label, the figure, and the value's unit and note. The figure is in the stat's tone, with its mark, when
// the value has no tone of its own.
import type { ReadStat } from "../read/types.js";
import { inPartTone } from "./tone.js";
import { Value } from "./Value.js";

export function Stat({ part }: { part: ReadStat }) {
  return (
    <div className="lp-stat">
      <div className="lp-stat-label">{part.label}</div>
      <div className="lp-stat-figure"><Value value={inPartTone(part.value, part.tone)} /></div>
    </div>
  );
}
