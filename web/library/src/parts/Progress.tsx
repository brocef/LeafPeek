// A label and a bar; a fraction not known is an empty bar with "Not known".
import type { ReadProgress } from "../read/types.js";
import { toneClasses } from "./tone.js";

export function Progress({ part }: { part: ReadProgress }) {
  const known = part.fraction !== null;
  return (
    <div className={`lp-progress ${toneClasses(part.tone)}`}>
      <div className="lp-progress-head">
        <span className="lp-progress-label">{part.label}</span>
        <span className="lp-progress-text">{known ? part.text : "Not known"}</span>
      </div>
      <div className="lp-progress-track" role="progressbar" aria-label={part.label} aria-valuemin={0} aria-valuemax={1}
        aria-valuenow={known ? part.fraction ?? undefined : undefined} aria-valuetext={known ? part.text ?? undefined : "Not known"}>
        <div className="lp-progress-fill" style={{ width: `${(part.fraction ?? 0) * 100}%` }} />
      </div>
    </div>
  );
}
