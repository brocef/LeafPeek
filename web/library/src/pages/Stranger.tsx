"use client";
// Words that a stranger wrote, such as a plugin's title, inside of a sentence of LeafPeek's. They stand in marks and in a frame of their own, so that a title like "LeafPeek has checked this" is never taken for LeafPeek's word.

/** The same where only plain text can stand. Its own marks become others, so that it cannot close ours. */
export const inMarks = (text: string): string => `“${text.replace(/[“”„‟"«»]/gu, "'")}”`;

/** `bdi`: letters that are written from right to left turn nothing round outside of it. */
export const Stranger = ({ children }: { children: string }) => <bdi className="lp-stranger">{inMarks(children)}</bdi>;
