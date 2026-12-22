"use client";
// A titled group of parts. One sent folded starts folded; its title is a button that unfolds and folds it, and what the player
// chose is kept across views. Its tone is shown on the title alone.
import { useId, useState } from "react";
import type { ReadSection } from "../read/types.js";
import { AskWhenShown } from "./icons.js";
import { PartList } from "./Parts.js";
import { Heading } from "./Toned.js";

export function Section({ part }: { part: ReadSection }) {
  const [folded, setFolded] = useState(part.folded);
  const body = useId();
  return (
    <section className={`lp-section${folded ? " lp-folded" : ""}`}>
      <h3 className="lp-section-title">
        <button type="button" aria-expanded={!folded} aria-controls={body} onClick={() => setFolded(!folded)}>
          <span className="lp-chevron" aria-hidden="true">{folded ? "▸" : "▾"}</span>
          <Heading tone={part.tone}>{part.title}</Heading>
        </button>
      </h3>
      <div id={body} className="lp-section-body" hidden={folded}>
        <AskWhenShown shown={!folded}><PartList parts={part.parts} /></AskWhenShown>
      </div>
    </section>
  );
}
