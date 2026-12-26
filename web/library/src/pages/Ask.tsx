"use client";
// Asking LeafPeek itself for something: a button that sends one `control` message, and beside it why it was refused, if it was.
// When it is taken nothing is said here: what came of it is the window that opens, or in the next view.
import { useState } from "react";
import type { Sender } from "./send.js";

/** Sends `control` messages, keeping the reason of the last one that was refused. */
export function useAsk(send: Sender | null) {
  const [refused, setRefused] = useState<string | null>(null);
  const ask = async (message: Record<string, unknown>): Promise<boolean> => {
    if (!send) return false;
    setRefused(null);
    const answer = await send({ type: "control", ...message });
    if (!answer.taken) setRefused(answer.reason);
    return answer.taken;
  };
  return { ask, refused };
}

export function Refused({ reason }: { reason: string | null }) {
  return <span className="lp-refused" role="status">{reason}</span>;
}

/** What opens a place on this computer. The message names the place and never a path. */
export function openMessage(what: "logs" | "configure" | "screenshots", owner = "core"): Record<string, unknown> {
  return { do: "open", what, owner };
}

export function AskButton({ label, message, send }: { label: string; message: Record<string, unknown>; send: Sender | null }) {
  const { ask, refused } = useAsk(send);
  return (
    <>
      <button type="button" className="lp-button" disabled={!send} onClick={() => void ask(message)}>{label}</button>
      <Refused reason={refused} />
    </>
  );
}
