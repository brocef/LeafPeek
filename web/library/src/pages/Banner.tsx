"use client";
// A line across the page with its tone's mark from the look: the view's notices, a plugin's problem, and the connection.
import { useContext, type ReactNode } from "react";
import { LookContext } from "../look/LookContext.js";
import { markOf, toneClasses } from "../parts/tone.js";
import type { Tone } from "../read/types.js";

export function Banner({ text, tone }: { text: ReactNode; tone: Tone }) {
  const mark = markOf(useContext(LookContext), tone, "auto");
  return (
    <div className={`lp-banner ${toneClasses(tone)}`} role="status">
      <span className="lp-mark" aria-hidden={mark ? undefined : true}>{mark}</span>
      <span className="lp-banner-text">{text}</span>
    </div>
  );
}
