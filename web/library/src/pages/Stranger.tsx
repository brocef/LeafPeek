"use client";
// Words that a stranger wrote, such as a plugin's title, inside of a sentence of LeafPeek's. They stand in marks and in a frame of their own, so that a title like "LeafPeek has checked this" is never taken for LeafPeek's word.

/** The same where only plain text can stand. Its own marks become others, so that it cannot close ours. */
export const inMarks = (text: string): string => `“${text.replace(/[“”„‟"«»]/gu, "'")}”`;

/** `bdi`: letters that are written from right to left turn nothing round outside of it. */
export const Stranger = ({ children }: { children: string }) => <bdi className="lp-stranger">{inMarks(children)}</bdi>;

const COULD_NOT_START = " could not start: ";

/** LeafPeek's words for why a plugin does not run can end with what its code said. The title before it, and that; null where nothing of it is the plugin's. */
export function saidAtStart(why: string): { title: string; said: string } | null {
  const at = why.indexOf(COULD_NOT_START);
  return at < 0 ? null : { title: why.slice(0, at), said: why.slice(at + COULD_NOT_START.length) };
}
