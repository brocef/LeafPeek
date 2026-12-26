// Which versions of the two agreements there are. A number stands for exact words: what an account agreed to is kept as a number (agreement-store.ts), so the words of a number that was
// online with the agreement on never change. Other words get the next number (docs/design.md, "Agreeing to the terms").

/** The title of each, wherever it is named. */
export const TITLES = { terms: "Terms of Service", privacy: "Privacy Policy" } as const;
export type Which = keyof typeof TITLES;

/** One version. `box`: the exact sentence beside its box, which holds the title. `checksum`: that of the box and the text (test/checksum.ts); `npm test` names the right one. */
export type Entry = { number: number; box: string; checksum?: string };
/** Oldest first: the last one counts now. */
export type Entries = Record<Which, readonly [Entry, ...Entry[]]>;

/** Number 0 is the makers' own wording, before a lawyer's. It has no checksum, since it may change freely, and nobody can be asked to agree to it at the official site (scripts/site/deploy.ts). */
export const ENTRIES: Entries = {
  terms: [{ number: 0, box: "I am at least 16 years old, and I agree to the Terms of Service." }],
  privacy: [{ number: 0, box: "I have read the Privacy Policy." }],
};

/** The version that counts now. */
export const currentOf = (entries: Entries, which: Which): Entry => entries[which].at(-1)!;
