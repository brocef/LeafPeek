"use client";
// One value: a number, a price, a price range, a clock or an age, a button, a spark or text, with its tone's colour and mark,
// its unit and note, and what hover shows.
import { useContext, useEffect, useState } from "react";
import { LookContext } from "../look/LookContext.js";
import { ageText, clockText, exactPrice, numberText, priceRangeText, priceText } from "../read/formats.js";
import type { ReadValue } from "../read/types.js";
import { useSender } from "./context.js";
import { Spark } from "./Spark.js";
import { markOf, toneClasses, toneOf } from "./tone.js";

function useNow(ticking: boolean): number {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    if (!ticking) return undefined;
    setNow(Date.now());
    const timer = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(timer);
  }, [ticking]);
  return now;
}

/** The figure written as text, and what hover shows when the value gives no hint. */
export function valueText(value: ReadValue, now: number): { text: string; hover: string | null } {
  if (value.number !== null) return { text: numberText(value.number, value.decimals), hover: null };
  if (value.price !== null) return { text: priceText(value.price, value.approx), hover: exactPrice(value.price) };
  if (value.price_range !== null) {
    const [low, high] = value.price_range;
    return { text: priceRangeText(low, high, value.approx), hover: `${exactPrice(low)} – ${exactPrice(high)}` };
  }
  if (value.time !== null) {
    const age = ageText(now / 1000 - value.time);
    const clock = clockText(value.time);
    return value.time_form === "age" ? { text: age, hover: clock } : { text: clock, hover: age };
  }
  return { text: value.text ?? "", hover: null };
}

export function Value({ value }: { value: ReadValue }) {
  const look = useContext(LookContext);
  const send = useSender();
  const now = useNow(value.time !== null);
  const { text, hover } = valueText(value, now);
  const tone = toneOf(value.tone, value.strength);
  const mark = markOf(look, tone, value.mark);
  const title = value.hint ?? hover ?? undefined;
  let figure;
  if (value.button) {
    const { id, text: label } = value.button;
    figure = (
      <button type="button" className="lp-button" disabled={!send} onClick={() => send?.({ type: "click", id })}>{label}</button>
    );
  } else if (value.spark) {
    figure = <Spark numbers={value.spark} label={value.text ?? ""} />;
  } else {
    figure = <span className="lp-figure">{text}</span>;
  }
  return (
    <span className={`lp-value ${toneClasses(value.tone, value.strength, value.chip)}`} title={title}>
      <span className="lp-value-main">
        {mark && <span className="lp-mark">{mark}</span>}
        {figure}
        {value.unit !== null && <span className="lp-unit">{value.unit}</span>}
      </span>
      {value.note !== null && <span className="lp-note">{value.note}</span>}
    </span>
  );
}
