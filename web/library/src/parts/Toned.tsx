"use client";
// What shows the tone of a whole part (pairs, a section, a table, a chart, an input): its sign, and a heading in its colour.
import { useContext, type ReactNode } from "react";
import { LookContext } from "../look/LookContext.js";
import type { Tone } from "../read/types.js";
import { markOf, toneClasses, wordOf } from "./tone.js";

/** The tone's mark, with its word for a screen reader; or the word itself, small, where the tone has no mark. Nothing for
 * neutral. `id` names the word, for a control that it describes. The space after the
 * sign keeps the word apart from the text that follows, in a button's name too. */
export function Sign({ tone, id }: { tone: Tone; id?: string }) {
  const mark = markOf(useContext(LookContext), tone, "auto");
  if (tone === "neutral") return null;
  return (
    <>
      <span className={`lp-sign ${toneClasses(tone)}`}>
        {mark && <span className="lp-mark" aria-hidden="true">{mark}</span>}
        <span id={id} className={mark ? "lp-unseen" : "lp-sign-word"}>{wordOf(tone)}</span>
      </span>{" "}
    </>
  );
}

/** A part's heading: in the part's tone after its sign, or as it is for neutral. `sign={false}` leaves the sign out, for the
 * headings after the first. */
export function Heading({ tone, sign = true, children }: { tone: Tone; sign?: boolean; children?: ReactNode }) {
  if (tone === "neutral") return <>{children}</>;
  return <span className={toneClasses(tone)}>{sign && <Sign tone={tone} />}{children}</span>;
}
