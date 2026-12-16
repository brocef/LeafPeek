"use client";
// A banner with its tone's mark. A part the reader could not read arrives as one ("Needs a newer LeafPeek", unknown).
import { useContext } from "react";
import { LookContext } from "../look/LookContext.js";
import type { ReadNotice } from "../read/types.js";
import { markOf, toneClasses } from "./tone.js";

export function Notice({ part }: { part: ReadNotice }) {
  const mark = markOf(useContext(LookContext), part.tone, "auto");
  return (
    <div className={`lp-notice ${toneClasses(part.tone)}`} role="status">
      <span className="lp-mark" aria-hidden={mark ? undefined : true}>{mark}</span>
      <span className="lp-notice-text">{part.text}</span>
    </div>
  );
}
