"use client";

import { useEffect } from "react";
import { stayConnected } from "./stay-connected.ts";

/** Draws nothing. While it is on a page, the page goes to `/sign-in` as soon as its session has ended. */
export function Live({ address }: { address: string | undefined }) {
  useEffect(() => stayConnected(address, () => location.replace("/sign-in")), [address]);
  return null;
}
