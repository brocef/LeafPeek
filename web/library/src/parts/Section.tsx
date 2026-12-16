"use client";
// A titled group of parts. One sent folded starts folded; its title is a button that unfolds and folds it, and what the player
// chose is kept across views.
import { useId, useState } from "react";
import type { ReadSection } from "../read/types.js";
import { PartList } from "./Parts.js";

export function Section({ part }: { part: ReadSection }) {
  const [folded, setFolded] = useState(part.folded);
  const body = useId();
  return (
    <section className={`lp-section${folded ? " lp-folded" : ""}`}>
      <h3 className="lp-section-title">
        <button type="button" aria-expanded={!folded} aria-controls={body} onClick={() => setFolded(!folded)}>
          <span className="lp-chevron" aria-hidden="true">{folded ? "▸" : "▾"}</span>
          {part.title}
        </button>
      </h3>
      <div id={body} className="lp-section-body" hidden={folded}>
        <PartList parts={part.parts} />
      </div>
    </section>
  );
}
