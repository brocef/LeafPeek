"use client";
import { useEffect, useState } from "react";
import { codes } from "./overlay-code.ts";
import { Good } from "./Problem.tsx";

const SAYS = {
  "signed out": "LeafPeek's overlay wants to join this site. Sign in first. Then open once more the address that the overlay printed.",
  "to agree": "LeafPeek's overlay wants to join this site. Answer here first. Then open once more the address that the overlay printed.",
  away: "LeafPeek's overlay wants to join this site. When the site works again, open once more the address that the overlay printed. After more than 10 minutes, close the overlay and start it again instead.",
};

/** For whom the overlay has opened the site while the two cannot be joined. The code is dropped, since the player leaves this page. The overlay's own is not used up by that.
 * @param when nobody is signed in, or the player is still to agree to the terms, or nobody can say who is there */
export function OverlayWaits({ when }: { when: keyof typeof SAYS }) {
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
  return came && <Good text={SAYS[when]} />;
}
