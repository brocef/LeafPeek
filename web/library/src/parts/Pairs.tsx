// Labels on the left, their values right-aligned.
import type { ReadPairs } from "../read/types.js";
import { Value } from "./Value.js";

export function Pairs({ part }: { part: ReadPairs }) {
  return (
    <dl className="lp-pairs">
      {part.pairs.map((pair, place) => (
        <div key={place} className="lp-pair">
          <dt>{pair.label}</dt>
          <dd><Value value={pair.value} /></dd>
        </div>
      ))}
    </dl>
  );
}
