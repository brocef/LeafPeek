"use client";
import { useEffect, useState } from "react";
import { codes } from "./overlay-code.ts";
import { Good } from "./Problem.tsx";

/** The tabs of one browser share the sign-in. So whoever sees this most likely shares the game in another one, and it stands first. */
const ANOTHER_BROWSER = "LeafPeek's overlay wants to join this site. Do you share the game in another browser? Paste the address there that the overlay printed, under Overlay on the game.";
const SAYS = {
  "signed out": `${ANOTHER_BROWSER} Otherwise sign in here, then paste it here, under Overlay on the game.`,
  "to agree": `${ANOTHER_BROWSER} Otherwise answer here first, then paste it here, under Overlay on the game.`,
  away: `${ANOTHER_BROWSER} Otherwise wait until this site works again, then paste it here, under Overlay on the game. After more than 10 minutes, close the overlay and start it again instead.`,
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
