"use client";
// What LeafPeek keeps in this very browser, for whoever sits at it, signed in or not: how much it is, and the button that deletes all of it. Whose it is nobody can say here, since the parts' names are checksums.
import { keptParts } from "@leafpeek/web/reader";
import { useCallback, useEffect, useState } from "react";
import { deletePart } from "../(player)/delete-part.ts";
import { ALL_DELETED, allRefused, CANNOT_SAY, DELETE_ALL, DELETE_ALL_ASKS, DELETES_ALL, ELSEWHERE_ALL, hereWords, KEEP_ALL, KEY_HERE, NOTHING_HERE } from "../(player)/deleting-words.ts";
import { marks } from "../(player)/mark-of-data.ts";
import { forgetKey, keptKey } from "../(player)/overlay-key.ts";
import { partsWithWishes } from "../(player)/picture-wishes.ts";
import { Alert } from "../Problem.tsx";

type Here = { parts: string[]; bytes: number | null; key: boolean };
const isNothing = ({ parts, key }: Here) => parts.length === 0 && !key;
type State = { step: "looks" | "cannot say" | "deletes" | "waits" | "deleted" } | { step: "says" | "asks"; here: Here; refused?: string };

/** By the databases, and by the marks too: one of which the data are gone names a part as well. */
async function whatIsHere(): Promise<Here> {
  const kept = await keptParts();
  const sizes = kept.map(({ bytes }) => bytes);
  return { parts: [...new Set([...kept.map(({ part }) => part), ...marks(), ...partsWithWishes()])], bytes: sizes.includes(null) ? null : sizes.reduce<number>((all, one) => all + one!, 0), key: keptKey() !== null };
}

export function DataHere() {
  const [state, setState] = useState<State>({ step: "looks" });
  const look = useCallback((refused?: string) => whatIsHere().then((here) => setState({ step: "says", here, refused }), () => setState({ step: "cannot say" })), []);
  useEffect(() => void look(), [look]);

  async function deleteAll(parts: string[]): Promise<void> {
    setState({ step: "deletes" });
    const all = await Promise.allSettled(parts.map((part) => deletePart(part, () => setState({ step: "waits" }))));
    const refused = all.find((one) => one.status === "rejected")?.reason as unknown;
    if (refused !== undefined) return look(refused instanceof Error && refused.message ? refused.message : String(refused));
    forgetKey(); // also where there is no player's part
    // Another tab can have begun to keep something for one more player meanwhile.
    const left = await whatIsHere().catch(() => null);
    if (left && isNothing(left)) setState({ step: "deleted" });
    else await look();
  }

  switch (state.step) {
    case "looks": return null;
    case "cannot say": return <p>{CANNOT_SAY}</p>;
    case "deletes": return <p role="status">{DELETES_ALL}</p>;
    case "waits": return <p role="status">{ELSEWHERE_ALL}</p>;
    case "deleted": return <p role="status">{ALL_DELETED}</p>;
  }
  const { parts, bytes, key } = state.here;
  if (isNothing(state.here)) return <p>{NOTHING_HERE}</p>;
  return (
    <>
      {parts.length > 0 && <p>{hereWords(parts.length, bytes)}</p>}
      {key && <p>{KEY_HERE}</p>}
      {state.refused !== undefined && <Alert text={allRefused(state.refused)} />}
      {state.step === "says" ? (
        <div className="site-buttons"><button type="button" className="lp-button" onClick={() => setState({ step: "asks", here: state.here })}>{DELETE_ALL}</button></div>
      ) : (
        <div className="site-text-part" role="group" aria-label={DELETE_ALL} onKeyDown={({ key }) => { if (key === "Escape") setState({ step: "says", here: state.here }); }}>
          <p>{DELETE_ALL_ASKS}</p>
          <div className="site-buttons">
            <button type="button" className="lp-button" autoFocus onClick={() => setState({ step: "says", here: state.here })}>{KEEP_ALL}</button>
            <button type="button" className="lp-button" onClick={() => void deleteAll(parts)}>{DELETE_ALL}</button>
          </div>
        </div>
      )}
    </>
  );
}
