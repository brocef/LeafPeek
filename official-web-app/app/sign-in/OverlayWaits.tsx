"use client";
import { useEffect, useState } from "react";
import { codes } from "../overlay-code.ts";
import { Good } from "../Problem.tsx";

export const SIGN_IN_FIRST = "LeafPeek's overlay wants to join this site. Sign in first. Then open the address that the overlay printed once more.";

/** For whom the overlay has opened the site while nobody was signed in. The code is dropped: the way over Discord leaves this page. The overlay's own is not used up by that. */
export function OverlayWaits() {
  const [came, setCame] = useState(false);
  useEffect(() => {
    const look = () => {
      if (codes.current() === null) return;
      codes.drop();
      setCame(true);
    };
    look();
    return codes.subscribe(look);
  }, []);
  return came && <Good text={SIGN_IN_FIRST} />;
}
