// Labels on the left, their values right-aligned. Toned pairs show the tone's sign once, before the first label, and each value
// with no tone of its own in the pairs' tone.
import type { ReadPairs } from "../read/types.js";
import { inPartTone } from "./tone.js";
import { Sign } from "./Toned.js";
import { Value } from "./Value.js";

export function Pairs({ part }: { part: ReadPairs }) {
  return (
    <dl className="lp-pairs">
      {part.pairs.map((pair, place) => (
        <div key={place} className="lp-pair">
          <dt>{place === 0 && <Sign tone={part.tone} />}{pair.label}</dt>
          <dd><Value value={inPartTone(pair.value, part.tone, false)} /></dd>
        </div>
      ))}
    </dl>
  );
}
