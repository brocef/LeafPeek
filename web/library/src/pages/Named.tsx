"use client";
// A plugin's name wherever a page says it. A plugin chooses its title freely, so the small word "file" stands before the title of each that was loaded from a file and did not come with LeafPeek, as on the overlay
// (rust/overlay/src/sign.rs). No other file of the pages reads a plugin's title; test/pages/named.test.tsx looks at every page.
import type { ReactNode } from "react";
import type { ViewPlugin } from "../read/view.js";
import { saidAtStart, Stranger } from "./Stranger.js";

type Whose = Pick<ViewPlugin, "title" | "from">;

/** On the page of such a plugin. */
export const LOADED = "Loaded from a file";

/** A picture to a screen reader, so that it says these words and not the short one. The space keeps them apart from the title. */
export const Sign = () => <><span className="lp-from-file" role="img" aria-label="from a file">file</span>{" "}</>;

export const Named = ({ plugin }: { plugin: Whose }) => <>{plugin.from === "file" && <Sign />}{plugin.title}</>;

/** The same where only plain text can stand: in a label that is heard, and in a sentence. */
export const namedInWords = ({ title, from }: Whose): string => (from === "file" ? `from a file: ${title}` : title);

/** A plugin's problem. LeafPeek's own words for one mostly begin with the title, which is then not said twice. What a plugin from a file said itself stands in marks. */
export function problemOf({ title, from, problem }: Whose & Pick<ViewPlugin, "problem">): ReactNode {
  if (from !== "file") return problem;
  const start = saidAtStart(problem);
  if (start) return <><Sign />{start.title} could not start. It said: <Stranger>{start.said}</Stranger></>;
  return problem.startsWith(title) ? <><Sign />{problem}</> : <><Named plugin={{ title, from }} />{`: ${problem}`}</>;
}

/** Whether LeafPeek's own runs again, or the player had turned it off. */
const ENDINGS = [". LeafPeek's own runs again in its place.", ". LeafPeek's own has its place again, and stays off."];

/** A notice of LeafPeek's. One tells why a plugin from a file gave its place back (`put_back_failed` in rust/host/src/core/mod.rs), and holds what that one said. */
export function noticeOf(text: string): ReactNode {
  const ending = ENDINGS.find((one) => text.endsWith(one));
  const start = ending ? saidAtStart(text.slice(0, -ending.length)) : null;
  return start ? <><Sign />{start.title} could not start. It said: <Stranger>{start.said}</Stranger>{ending}</> : text;
}
