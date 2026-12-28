"use client";
// How many pictures a second LeafPeek reads, as the sidebar says it under the version. A number stands for a second before another one takes its place, so
// that it can be read; that reading began or stopped is shown at once.
import { useEffect, useRef, useState } from "react";
import { numberText } from "../read/formats.js";
import type { Reading } from "../read/view.js";

const STANDS = 1000; // milliseconds

/** "4 FPS", or null while nothing is read or nobody knows how fast. */
export function paceText({ state, per_second }: Reading): string | null {
  if (state !== "reading" || per_second === null) return null;
  return per_second === 0 ? "<1 FPS" : `${numberText(per_second, 0)} FPS`;
}

export function usePace(newest: string | null): string | null {
  const [shown, setShown] = useState(newest);
  const since = useRef(0); // when the number that is shown came
  const atOnce = newest === null || shown === null;
  useEffect(() => { since.current = performance.now(); }, []); // for a number that is there from the beginning
  useEffect(() => {
    if (newest === shown) return;
    const show = () => {
      since.current = performance.now();
      setShown(newest);
    };
    const left = atOnce ? 0 : since.current + STANDS - performance.now();
    if (left <= 0) {
      show();
      return;
    }
    const timer = setTimeout(show, left);
    return () => clearTimeout(timer);
  }, [newest, shown, atOnce]);
  return atOnce ? newest : shown;
}
